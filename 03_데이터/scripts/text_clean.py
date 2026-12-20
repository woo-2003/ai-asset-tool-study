"""자유 의견, 채용 공고, 기사에 같은 단어 처리 순서를 적용한다.

기사 본문과 토큰 순서는 저장하지 않는다. 기사는 단어 집계만 남긴다.
"""
import re
import unicodedata
from collections import Counter

import pandas as pd
import kiwipiepy

import config

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
NONE_VALUES = {"없음", "없습니다", "없다", "딱히 없음", "특별히 없음", "x", "-", "."}
NOUN_TAGS = {"NNG", "NNP"}
ARTICLE_LINE_MARKS = ("무단 전재", "무단전재", "재배포 금지", "저작권자")


def _blank(value):
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    try:
        return bool(pd.isna(value))
    except TypeError:
        return False


def _read_dict(name):
    frame = pd.read_csv(config.dict_dir() / name, encoding="utf-8")
    frame.columns = [str(column).strip() for column in frame.columns]
    return frame


def load_dictionaries():
    synonyms = _read_dict("synonyms.csv")
    compounds = _read_dict("compounds.csv")
    user_words = _read_dict("user_words.csv")
    stopwords = _read_dict("stopwords.csv")
    synonym_pairs = list(zip(synonyms["from"].astype(str), synonyms["to"].astype(str)))
    compound_pairs = list(zip(compounds["원문 표기"].astype(str), compounds["붙인 표기"].astype(str)))
    words = [
        (str(word).strip(), str(tag).strip())
        for word, tag in zip(user_words["단어"], user_words["품사"])
        if str(word).strip()
    ]
    stops = {str(word).strip() for word in stopwords["단어"] if str(word).strip()}
    return synonym_pairs, compound_pairs, words, stops


def normalize_ws(value):
    if _blank(value):
        return ""
    text = unicodedata.normalize("NFC", str(value)).strip()
    return re.sub(r"\s+", " ", text)


def _replace_pairs(text, pairs):
    for source, target in sorted(pairs, key=lambda pair: len(pair[0]), reverse=True):
        text = text.replace(source, target)
    return re.sub(r"\s+", " ", text).strip()


def clean_surface(value, synonym_pairs, compound_pairs):
    """형태소 분석 직전까지. 원문은 바꾸지 않고 정리된 글을 돌려준다."""
    text = normalize_ws(value)
    if text == "":
        return ""
    text = URL_RE.sub(" ", text)
    text = EMAIL_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = _replace_pairs(text, synonym_pairs)
    text = _replace_pairs(text, compound_pairs)
    return text


def _make_kiwi(user_words):
    kiwi = kiwipiepy.Kiwi()
    for word, tag in user_words:
        kiwi.add_user_word(word, tag)
    return kiwi


def make_article_kiwi(user_words):
    """기사 토큰에만 인공지능을 한 명사로 둔다. 설문·공고 Kiwi에는 넣지 않는다."""
    kiwi = _make_kiwi(user_words)
    kiwi.add_user_word("인공지능", "NNG")
    return kiwi


def tokenize(text, kiwi, stopwords):
    if text == "":
        return "", "", 0
    nouns = []
    english = []
    for token in kiwi.tokenize(text):
        if token.tag in NOUN_TAGS and token.form not in stopwords:
            nouns.append(token.form)
        elif token.tag == "SL":
            english.append(token.form.lower())
    return " ".join(nouns), " ".join(english), len(nouns)


def _cell(value):
    if _blank(value):
        return ""
    return str(value)


def build_free_text(survey, kiwi, stopwords, synonym_pairs, compound_pairs):
    rows = []
    for record in survey.itertuples(index=False):
        for question, column in (("T1", "T1_text"), ("T2", "T2_text"), ("T3", "T3_text")):
            raw = _cell(getattr(record, column))
            surface = clean_surface(raw, synonym_pairs, compound_pairs)
            if normalize_ws(raw) == "":
                status = "blank"
                tokens, tokens_sl, n_tokens = "", "", 0
            elif surface in NONE_VALUES:
                status = "none"
                tokens, tokens_sl, n_tokens = "", "", 0
            else:
                status = "valid"
                tokens, tokens_sl, n_tokens = tokenize(surface, kiwi, stopwords)
            rows.append({
                "respondent_id": record.respondent_id,
                "role": _cell(record.role),
                "role_code": _cell(record.role_code),
                "career": _cell(record.career),
                "team_size": _cell(record.team_size),
                "question": question,
                "status": status,
                "text_raw": raw,
                "text_clean": surface,
                "tokens": tokens,
                "n_tokens": n_tokens,
                "tokens_sl": tokens_sl,
            })
    return pd.DataFrame(rows)


BYLINE_FULL_RE = re.compile(r"^\[?[가-힣]{2,4}\s?(기자|특파원)\]?$")
BYLINE_BRACKET_RE = re.compile(r"^\[[^\]]{2,20}\s?(기자|=)")


def is_removed_article_line(line):
    """기자 이름만 있는 줄·저작권 줄·영문 번역 줄이면 True. 빈 줄은 지우지 않은 것으로 본다.

    대괄호로 시작하는 기자 표기는 여기서 줄 전체를 지우지 않는다.
    split_article_lines가 대괄호까지만 지우고 뒤 문장을 남긴다.
    """
    text = line.strip()
    if text == "":
        return False
    if BYLINE_FULL_RE.match(text):
        return True
    if "[email protected]" in text:
        return True
    if any(mark in text for mark in ("Copyright", "ⓒ", "©")):
        return True
    if "구독" in text and len(text) <= 40:
        return True
    if text in {"관련기사", "AI Summary"}:
        return True
    if text.startswith("This news was translated"):
        return True
    latin = len(re.findall(r"[A-Za-z]", text))
    hangul = len(re.findall(r"[가-힣]", text))
    if latin > hangul:
        return True
    if EMAIL_RE.search(text):
        return True
    if any(mark in text for mark in ARTICLE_LINE_MARKS):
        return True
    if "[사진=" in text or "(사진=" in text:
        return True
    return False


def split_article_lines(text):
    kept = []
    removed = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == "":
            continue
        body = stripped
        if BYLINE_BRACKET_RE.match(stripped):
            end = stripped.find("]")
            if end >= 0:
                body = stripped[end + 1 :].strip()
                if body == "":
                    removed.append(stripped)
                    continue
        if is_removed_article_line(body):
            removed.append(stripped)
        else:
            kept.append(body)
    return "\n".join(kept), removed


def load_article_stopwords():
    """기사 토큰에만 쓰는 불용어. 설문·공고 사전에는 넣지 않는다."""
    frame = _read_dict("article_stopwords.csv")
    return {str(word).strip() for word in frame["단어"] if str(word).strip() and str(word) != "nan"}


def build_postings(kiwi, stopwords, synonym_pairs, compound_pairs):
    tracking_path = config.corpus_dir() / "tracking.tsv"
    tracking = pd.read_csv(tracking_path, sep="\t", dtype=str, encoding="utf-8-sig")
    tracking.columns = [str(column).strip() for column in tracking.columns]
    posts = tracking[tracking["구분"].astype(str).str.strip() == "공고"].copy()
    folder = config.corpus_dir() / "postings"
    files = {}
    for path in folder.glob("*.txt"):
        doc_id = path.name.split("_", 1)[0]
        if doc_id in files:
            print(f"공고 파일 아이디가 겹칩니다: {doc_id}")
            raise SystemExit(1)
        files[doc_id] = path
    ids = [str(value).strip() for value in posts["id"]]
    missing = [doc_id for doc_id in ids if doc_id not in files]
    extra = [doc_id for doc_id in files if doc_id not in set(ids)]
    if missing or extra:
        print("공고 추적표와 파일이 맞지 않습니다.", "없는 파일:", missing, "추적표에 없음:", extra)
        raise SystemExit(1)
    rows = []
    for doc_id_raw, company_raw in zip(posts["id"], posts["회사"]):
        doc_id = str(doc_id_raw).strip()
        raw = files[doc_id].read_text(encoding="utf-8-sig")
        surface = clean_surface(raw, synonym_pairs, compound_pairs)
        tokens, tokens_sl, n_tokens = tokenize(surface, kiwi, stopwords)
        company = str(company_raw).strip()
        rows.append({
            "doc_id": doc_id,
            "company": company,
            "is_nexon": 1 if company == "넥슨코리아" else 0,
            "tokens": tokens,
            "n_tokens": n_tokens,
            "tokens_sl": tokens_sl,
            "_surface": surface,
        })
    out = pd.DataFrame(rows).sort_values("doc_id", kind="mergesort").reset_index(drop=True)
    surfaces = out[["tokens", "_surface"]].copy()
    return out.drop(columns="_surface"), surfaces


def build_articles(kiwi, stopwords, synonym_pairs, compound_pairs):
    folder = config.corpus_dir() / "articles"
    files = sorted(folder.glob("*.txt")) if folder.exists() else []
    if not files:
        print("경고: 기사 본문 폴더가 없거나 txt가 없어 기사 단어 집계를 건너뜁니다. (기사 미수집)")
        return None, "기사 미수집. 지운 줄 0.", [], None, 0
    catalog_path = config.corpus_dir() / "articles.csv"
    catalog = pd.read_csv(catalog_path, dtype=str, encoding="utf-8-sig")
    period_of = {
        str(doc_id).strip(): "" if _blank(period) else str(period).strip()
        for doc_id, period in zip(catalog["id"], catalog["시기"])
    }
    rows = []
    short = []
    removed_rows = []
    removed_notes = []
    article_stops = load_article_stopwords()
    bracket_left = 0
    for path in files:
        doc_id = path.stem
        raw = path.read_text(encoding="utf-8-sig")
        n_chars = len(raw)
        period = period_of.get(doc_id, "")
        if doc_id not in period_of:
            print(f"확인 필요: 기사 {doc_id}가 articles.csv에 없습니다.")
        if n_chars < 300:
            short.append(f"{doc_id} {period} {n_chars}자")
            print(f"300자 미만 기사: {doc_id} {period} {n_chars}자")
        body, removed = split_article_lines(raw)
        for kept_line in body.splitlines():
            if BYLINE_BRACKET_RE.match(kept_line.strip()):
                bracket_left += 1
        removed_notes.append(f"{doc_id} 지운줄 {len(removed)} 남긴글자 {len(body)}")
        for line in removed:
            removed_rows.append({"doc_id": doc_id, "줄": line})
        surface = clean_surface(body, synonym_pairs, compound_pairs)
        tokens, _tokens_sl, _n = tokenize(surface, kiwi, stopwords)
        tokens = " ".join(token for token in tokens.split() if token and token not in article_stops)
        counts = Counter(token for token in tokens.split() if token)
        for token, count in sorted(counts.items()):
            rows.append({"doc_id": doc_id, "period": period, "token": token, "count": count})
    articles = pd.DataFrame(rows, columns=["doc_id", "period", "token", "count"])
    removed_frame = pd.DataFrame(removed_rows, columns=["doc_id", "줄"])
    status = f"수집됨 {len(files)}건. " + ", ".join(removed_notes)
    if short:
        status += ". 300자 미만: " + "; ".join(short)
    if bracket_left:
        status += f". 확인 필요: 대괄호 기자 표기가 남은 줄 {bracket_left}"
    return articles, status, short, removed_frame, len(files)


def _example_sentence(text, token):
    """토큰이 들어 있는 가장 짧은 문장·항목 하나를 고른다."""
    compact = re.sub(r"\s+", " ", str(text)).strip()
    parts = re.split(
        r"(?<=[\.?!。])\s+"
        r"|(?<=해요)\s+|(?<=세요)\s+|(?<=예요)\s+|(?<=에요)\s+|(?<=아요)\s+|(?<=어요)\s+"
        r"|(?<=지요)\s+|(?<=나요)\s+|(?<=까요)\s+|(?<=죠)\s+"
        r"|(?<=습니다)\s+|(?<=입니다)\s+"
        r"|(?<=분)\s+(?=[가-힣])|\s+-\s+",
        compact,
    )
    standalone = re.compile(rf"(?<![가-힣]){re.escape(token)}")
    hits = []
    alone = []
    for part in parts:
        sentence = part.strip(" -")
        if not sentence or token not in sentence:
            continue
        hits.append(sentence)
        if standalone.search(sentence):
            alone.append(sentence)
    chosen = alone or hits
    if not chosen:
        return compact
    chosen.sort(key=len)
    return chosen[0]


def single_char_table(tf, posting_surfaces):
    """한 글자 명사는 지우지 않고 검토 목록만 만든다. 불용어로 뺀 글자는 여기 없다."""
    found = {}

    def add(source, tokens, example_text):
        for token in str(tokens).split():
            if len(token) != 1:
                continue
            key = (source, token)
            if key not in found:
                found[key] = {"n": 0, "example": _example_sentence(example_text, token)}
            found[key]["n"] += 1

    for tokens, text in zip(tf["tokens"].fillna(""), tf["text_clean"].fillna("")):
        add("survey", tokens, text)
    for tokens, text in zip(posting_surfaces["tokens"].fillna(""), posting_surfaces["_surface"].fillna("")):
        add("posting", tokens, text)
    rows = [
        {
            "token": token,
            "출처(survey/posting)": source,
            "빈도": info["n"],
            "예시 문장 1개": info["example"],
        }
        for (source, token), info in found.items()
    ]
    columns = ["token", "출처(survey/posting)", "빈도", "예시 문장 1개"]
    frame = pd.DataFrame(rows, columns=columns)
    if len(frame):
        frame = frame.sort_values(
            ["출처(survey/posting)", "빈도", "token"],
            ascending=[True, False, True],
            kind="mergesort",
        ).reset_index(drop=True)
    return frame


def build_texts(survey):
    synonym_pairs, compound_pairs, user_words, stopwords = load_dictionaries()
    kiwi = _make_kiwi(user_words)
    version = kiwipiepy.__version__
    tf = build_free_text(survey, kiwi, stopwords, synonym_pairs, compound_pairs)
    postings, posting_surfaces = build_postings(kiwi, stopwords, synonym_pairs, compound_pairs)
    articles, articles_status, short_articles, removed_lines, article_docs = build_articles(
        make_article_kiwi(user_words), stopwords, synonym_pairs, compound_pairs
    )
    singles = single_char_table(tf, posting_surfaces)
    removed_n = 0 if removed_lines is None else len(removed_lines)
    status_text = ", ".join(f"{name} {int(count)}건" for name, count in tf["status"].value_counts().items())
    logs = [
        {
            "단계": "단어 처리",
            "처리 전 행 수": len(tf),
            "처리 후 행 수": len(tf),
            "뺀 수": 0,
            "사유": "",
            "비고": (
                f"Kiwi {version}. 품사 NNG·NNP만 사용하고 불용어를 제거. "
                "영문 SL은 분석에 넣지 않고 tokens_sl에 소문자로만 저장. "
                "없음·빈칸 행은 남기고 토큰만 비움. 한 글자 명사는 자동으로 지우지 않고 "
                "review_single_char_tokens.csv에 남김(설문 예시는 교육용 합성데이터). "
                f"자유 의견 상태: {status_text}. 공고 {len(postings)}건. "
                f"한 글자 명사 {len(singles)}종."
            ),
        },
        {
            "단계": "기사",
            "처리 전 행 수": article_docs,
            "처리 후 행 수": article_docs,
            "뺀 수": removed_n,
            "사유": "",
            "비고": articles_status
            + " 대괄호로 시작하는 기자 표기는 대괄호까지만 지우고 뒤 문장은 남긴다. "
            + "이름만 있는 기자 줄, 이메일, [email protected], "
            + "무단 전재·무단전재·재배포 금지·저작권자, Copyright·ⓒ·©, "
            + "40자 이하 구독 줄, 관련기사, AI Summary, "
            + "This news was translated로 시작하는 줄, "
            + "라틴 문자가 한글보다 많은 줄, 사진 설명 줄을 뺀다. "
            + "기사 불용어는 dict/article_stopwords.csv를 기사 토큰에만 적용. "
            + "기사 불용어는 1차 실행 결과를 본 뒤 말·세션·강 3단어를 추가함(2026-12-18).",
        },
    ]
    return {
        "tf": tf,
        "postings": postings,
        "articles": articles,
        "removed_lines": removed_lines,
        "single_chars": singles,
        "log_rows": logs,
        "kiwi_version": version,
        "short_articles": short_articles,
        "articles_status": articles_status,
    }
