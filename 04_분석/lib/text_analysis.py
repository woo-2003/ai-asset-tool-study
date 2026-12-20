"""자유 의견과 채용 공고의 단어 분석. 기사 문장은 결과에 넣지 않는다."""
import json
import re
import textwrap
from collections import Counter

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

import config
import figures
from common import out_dir, processed_dir, table_dir, write_table
from text_clean import (
    _make_kiwi,
    clean_surface,
    load_article_stopwords,
    load_dictionaries,
    make_article_kiwi,
    split_article_lines,
    tokenize,
)

BANK_NOTE = (
    "자유 의견은 Claude가 초안을 쓰고 작성자(정우영)가 검토한 문장 은행에서 뽑았으므로, "
    "단어 빈도는 문장 은행의 영향을 받는다."
)
ARTICLE_MARK = "실제 공개 자료 · 기사 20건 · 목록 확인 2026-11-24 · 본문 수집 2026-12-18"
ARTICLE_DATA_NOTE = "실제 공개 자료 · 목록 확인 2026-11-24 · 본문 수집 2026-12-18"
ARTICLE_PERIOD_NOTE = (
    "같은 시기의 기사 2건 이상에 나온 단어만 순위에 넣었다. "
    "정렬은 천 단어당 빈도, 그다음 언급 기사 수, 그다음 단어이다. "
    "③ 시기는 기사 5건 중 3건(C03~C05)이 같은 수상 소식이라 그 단어가 앞설 수 있다."
)


def _tokens(text):
    return [token for token in str(text).split() if token and token != "nan"]


def _examples(frame, token, limit=2):
    pool = frame[frame["tokens"].map(lambda text, word=token: word in _tokens(text))].copy()
    if pool.empty:
        return ["", ""]
    pool["글자수"] = pool["text_raw"].astype(str).str.len()
    pool = pool.sort_values(["글자수", "respondent_id"], kind="mergesort")
    picked = []
    for text in pool["text_raw"].astype(str):
        if text not in picked:
            picked.append(text)
        if len(picked) == limit:
            break
    while len(picked) < limit:
        picked.append("")
    return picked


def step_free_text(text):
    frames = []
    role_rows = []
    cloud_counts = []
    for question in ("T1", "T2", "T3"):
        part = text[text["question"] == question]
        valid = part[part["status"] == "valid"].copy()
        counts = Counter()
        mentioners = Counter()
        for _respondent, tokens in zip(valid["respondent_id"], valid["tokens"].map(_tokens)):
            bag = Counter(tokens)
            counts.update(bag)
            for token in bag:
                mentioners[token] += 1
        top = [token for token, _count in counts.most_common(15)]
        rows = []
        n_valid = len(valid)
        blank = int((part["status"] == "blank").sum())
        none = int((part["status"] == "none").sum())
        for rank, token in enumerate(top, start=1):
            example_a, example_b = _examples(valid, token)
            rows.append({
                "문항": question,
                "순위": rank,
                "단어": token,
                "TF": counts[token],
                "언급자_수": mentioners[token],
                "언급률": mentioners[token] / n_valid if n_valid else 0,
                "valid": n_valid,
                "blank": blank,
                "none": none,
                "가상 응답 예시 1": example_a,
                "가상 응답 예시 2": example_b,
                "해석메모": BANK_NOTE,
            })
        question_table = pd.DataFrame(rows)
        frames.append(question_table)
        write_table(question_table, f"10_tf_{question}.csv")
        _bar(question_table, f"10_tf_{question}")
        cloud_source = pd.DataFrame({
            "문항": question,
            "단어": list(counts.keys()),
            "TF": [counts[token] for token in counts],
        })
        kept = cloud_source[cloud_source["TF"] >= 2].sort_values(
            ["TF", "단어"], ascending=[False, True]
        ).head(50)
        cloud_counts.append((question, int(len(kept))))
        _wordcloud(cloud_source, question)

        for role, role_frame in valid.groupby("role", sort=False):
            role_counts = Counter()
            role_people = Counter()
            total_tokens = 0
            for tokens in role_frame["tokens"].map(_tokens):
                bag = Counter(tokens)
                role_counts.update(bag)
                total_tokens += sum(bag.values())
                for token in bag:
                    role_people[token] += 1
            n_role = len(role_frame)
            for token in top:
                role_rows.append({
                    "문항": question,
                    "역할": role,
                    "단어": token,
                    "TF": role_counts[token],
                    "토큰수": total_tokens,
                    "천개당_빈도": (1000 * role_counts[token] / total_tokens) if total_tokens else 0,
                    "언급자_수": role_people[token],
                    "valid": n_role,
                    "언급률": role_people[token] / n_role if n_role else 0,
                })
    by_role = pd.DataFrame(role_rows)
    write_table(by_role, "10_tf_role.csv")
    count_text = ", ".join(f"{question} {count}개" for question, count in cloud_counts)
    sentence = f"{BANK_NOTE} 워드클라우드에 들어간 단어 수는 {count_text}이다."
    return {"questions": frames, "sentence": sentence, "cloud_counts": cloud_counts}


def _bar(table, name):
    figures.font_name()
    shown = table.sort_values("TF", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=150)
    ax.barh(shown["단어"], shown["TF"], color=figures.IMP)
    ax.set_xlabel("TF")
    ax.set_title(f"{table['문항'].iloc[0]} 자유 의견에서 자주 나온 단어")
    figures.save_fig(fig, name, "survey")


def _wordcloud(table, question):
    from wordcloud import WordCloud

    order = {"T1": 1, "T2": 2, "T3": 3}[question]
    kept = table[table["TF"] >= 2].sort_values(["TF", "단어"], ascending=[False, True]).head(50)
    frequencies = {row["단어"]: int(row["TF"]) for _, row in kept.iterrows()}
    cloud = WordCloud(
        font_path=figures.korean_font_path(),
        width=1200,
        height=700,
        background_color="white",
        random_state=20261124 + order,
        prefer_horizontal=1.0,
        max_words=50,
    ).generate_from_frequencies(frequencies)
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    ax.imshow(cloud, interpolation="bilinear")
    ax.axis("off")
    ax.set_title(f"{question} 보조 자료: 크기는 출현 횟수")
    figures.save_fig(fig, f"10_wordcloud_{question}", "survey")


def _load_postings():
    path = processed_dir() / "corpus_postings_tokens.csv"
    frame = pd.read_csv(path, encoding="utf-8-sig")
    return frame.sort_values("doc_id", kind="mergesort").reset_index(drop=True)


def step_postings(postings):
    vector = TfidfVectorizer(analyzer=str.split, smooth_idf=True, norm="l2")
    matrix = vector.fit_transform(postings["tokens"].fillna(""))
    words = list(vector.get_feature_names_out())
    dense = matrix.toarray()
    rows = []
    for label, index in (("P01", 0), ("P02", 1)):
        order = dense[index].argsort()[::-1][:15]
        for rank, position in enumerate(order, start=1):
            rows.append({
                "비교": label,
                "순위": rank,
                "단어": words[position],
                "tfidf": float(dense[index, position]),
            })
    nexon = postings["is_nexon"] == 1
    diff = dense[nexon.to_numpy()].mean(axis=0) - dense[~nexon.to_numpy()].mean(axis=0)
    company = _company_names()
    for position, word in enumerate(words):
        if word in company:
            diff[position] = -np.inf
    order = [int(position) for position in diff.argsort()[::-1] if np.isfinite(diff[position])][:15]
    for rank, position in enumerate(order, start=1):
        rows.append({
            "비교": "넥슨평균-나머지평균",
            "순위": rank,
            "단어": words[position],
            "tfidf": float(diff[position]),
        })
    tfidf = pd.DataFrame(rows)
    write_table(tfidf, "11_posting_tfidf.csv", public=True)
    _tfidf_bar(tfidf, "P01", "11_tfidf_P01")
    _tfidf_bar(tfidf, "넥슨평균-나머지평균", "11_nexon_vs_others")

    counters = [(doc_id, Counter(_tokens(tokens))) for doc_id, tokens in zip(postings["doc_id"], postings["tokens"])]
    total = Counter()
    for _doc_id, counter in counters:
        total.update(counter)
    presence_rows = []
    for token, count in total.most_common(20):
        row = {"단어": token, "TF": count}
        docs = 0
        for doc_id, counter in counters:
            flag = int(counter[token] > 0)
            row[doc_id] = flag
            docs += flag
        row["등장_공고수"] = docs
        presence_rows.append(row)
    tf_table = pd.DataFrame(presence_rows)
    write_table(tf_table, "11_posting_tf.csv", public=True)

    english = Counter()
    english_docs = []
    for doc_id, raw in zip(postings["doc_id"], postings["tokens_sl"]):
        bag = set(_tokens(raw))
        english.update(bag)
        english_docs.append((doc_id, bag))
    tech_rows = []
    for token, _count in sorted(english.items(), key=lambda item: (-len([1 for _doc, bag in english_docs if item[0] in bag]), item[0])):
        row = {"단어": token}
        docs = 0
        for doc_id, bag in english_docs:
            flag = int(token in bag)
            row[doc_id] = flag
            docs += flag
        row["등장_공고수"] = docs
        tech_rows.append(row)
    tech = pd.DataFrame(tech_rows)
    write_table(tech, "11_tech_terms.csv", public=True)

    line_bags = _posting_lines()
    line_total = Counter()
    for bag in line_bags:
        line_total.update(bag)
    top = [token for token, _count in line_total.most_common(25)]
    line_sets = [set(bag) for bag in line_bags]
    edges = []
    for i, left in enumerate(top):
        for right in top[i + 1:]:
            shared = sum(1 for bag in line_sets if left in bag and right in bag)
            if shared >= 3:
                edges.append({"단어_a": left, "단어_b": right, "동시등장_횟수": shared})
    edge_frame = pd.DataFrame(edges, columns=["단어_a", "단어_b", "동시등장_횟수"])
    write_table(edge_frame, "11_cooccur_edges.csv", public=True)
    _network(top, line_total, edge_frame)

    article_sentence = step_articles()
    return {
        "tfidf": tfidf,
        "sentence": article_sentence,
        "top_p01": tfidf.loc[tfidf["비교"] == "P01", "단어"].tolist(),
    }


def _company_names():
    frame = pd.read_csv(config.dict_dir() / "posting_stopwords.csv", encoding="utf-8-sig")
    return {str(word).strip() for word in frame["단어"] if str(word).strip() and str(word) != "nan"}


def _posting_lines():
    synonym_pairs, compound_pairs, words, stops = load_dictionaries()
    kiwi = _make_kiwi(words)
    company = _company_names()
    bags = []
    for path in sorted((config.corpus_dir() / "postings").glob("*.txt")):
        raw = path.read_text(encoding="utf-8-sig")
        for line in raw.splitlines():
            if line.strip() == "":
                continue
            surface = clean_surface(line, synonym_pairs, compound_pairs)
            tokens, _english, _count = tokenize(surface, kiwi, stops)
            bag = [token for token in tokens.split() if token and token not in company]
            if bag:
                bags.append(bag)
    return bags


def _tfidf_bar(table, label, name):
    figures.font_name()
    part = table[table["비교"] == label].sort_values("tfidf", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=150)
    ax.barh(part["단어"], part["tfidf"], color=figures.IMP)
    if label == "넥슨평균-나머지평균":
        ax.set_xlabel("넥슨 평균 - 나머지 평균")
        ax.set_title("넥슨 공고가 나머지 공고보다 더 자주 쓰는 단어")
    else:
        ax.set_xlabel("TF-IDF")
        ax.set_title(f"지원 공고 {label}에서 비중이 큰 단어")
    figures.save_fig(fig, name, "public")


def _separate(layout, left, right, gap=0.42):
    if left not in layout or right not in layout:
        return
    x1, y1 = layout[left]
    x2, y2 = layout[right]
    dx, dy = x1 - x2, y1 - y2
    dist = (dx * dx + dy * dy) ** 0.5
    if dist >= gap:
        return
    if dist == 0:
        dx, dy, dist = gap, 0.0, gap
    push = (gap - dist) / 2
    layout[left] = (x1 + dx / dist * push, y1 + dy / dist * push)
    layout[right] = (x2 - dx / dist * push, y2 - dy / dist * push)


def _labels_outside(ax, layout, font_size):
    if not layout:
        return
    xs = [pos[0] for pos in layout.values()]
    ys = [pos[1] for pos in layout.values()]
    center_x = sum(xs) / len(xs)
    center_y = sum(ys) / len(ys)
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    shift = span * 0.06
    for node, (x_pos, y_pos) in layout.items():
        dx, dy = x_pos - center_x, y_pos - center_y
        norm = (dx * dx + dy * dy) ** 0.5 or 1.0
        ax.text(
            x_pos + dx / norm * shift,
            y_pos + dy / norm * shift,
            node,
            fontsize=font_size,
            fontfamily=figures.font_name(),
            color="#1C2833",
            ha="left" if dx >= 0 else "right",
            va="center",
            clip_on=False,
        )


def _layout(graph):
    if graph.number_of_nodes() == 0:
        return {}
    if nx.is_connected(graph):
        return nx.kamada_kawai_layout(graph)
    layout = {}
    offset = 0.0
    for component in sorted(nx.connected_components(graph), key=len, reverse=True):
        part = nx.kamada_kawai_layout(graph.subgraph(component))
        for node, (x_pos, y_pos) in part.items():
            layout[node] = (x_pos + offset, y_pos)
        offset += 3.0
    return layout


def _network(top, total, edges):
    figures.font_name()
    linked = set()
    if not edges.empty:
        linked.update(edges["단어_a"])
        linked.update(edges["단어_b"])
    isolated = [token for token in top if token not in linked]
    graph = nx.Graph()
    for token in top:
        if token in linked:
            graph.add_node(token)
    if not edges.empty:
        for row in edges.itertuples(index=False):
            graph.add_edge(row.단어_a, row.단어_b, weight=int(row.동시등장_횟수))
    layout = _layout(graph)
    _separate(layout, "프로젝트", "맥락")
    fig, ax = plt.subplots(figsize=(12, 9), dpi=150)
    if graph.number_of_nodes():
        frequencies = [total[node] for node in graph.nodes]
        peak = max(frequencies) if frequencies else 1
        sizes = [280 + 1400 * (total[node] / peak) for node in graph.nodes]
        widths = [graph[left][right]["weight"] * 0.35 for left, right in graph.edges]
        nx.draw_networkx_edges(graph, layout, ax=ax, width=widths, alpha=0.45, edge_color="#7F8C8D")
        nx.draw_networkx_nodes(graph, layout, ax=ax, node_size=sizes, node_color=figures.IMP)
        _labels_outside(ax, layout, 11)
    ax.set_axis_off()
    ax.set_title("같은 문장에 함께 나온 공고 단어")
    dropped = "없음" if not isolated else ", ".join(isolated)
    fig.text(0.5, 0.062, f"선이 없어 뺀 단어: {dropped}", ha="center", va="bottom", fontsize=8, color="#555555")
    fig.text(
        0.5, 0.038, "채용 공고 공통 표현 16개는 뺌 (목록: dict/posting_stopwords.csv)",
        ha="center", va="bottom", fontsize=8, color="#555555",
    )
    figures.save_fig(
        fig, "11_network", "public",
        watermark="실제 공개 자료 · 공고 8건 · 같은 문장에 함께 나온 횟수",
        rect=(0, 0.10, 1, 1), mark_x=0.5, mark_ha="center",
    )


def _append_note(filename, memo, replace=False):
    path = table_dir() / "_notes.csv"
    columns = ["파일", "메모"]
    if path.exists():
        frame = pd.read_csv(path, encoding="utf-8-sig")
    else:
        frame = pd.DataFrame(columns=columns)
    if replace:
        frame = frame[frame["파일"] != filename]
    same = (frame["파일"] == filename) & (frame["메모"] == memo) if len(frame) else pd.Series(dtype=bool)
    if not bool(same.any()):
        frame = pd.concat([frame, pd.DataFrame([{"파일": filename, "메모": memo}])], ignore_index=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")


def _article_catalog():
    catalog = pd.read_csv(
        config.corpus_dir() / "articles.csv",
        dtype=str,
        encoding="utf-8-sig",
        usecols=["id", "시기"],
    )
    catalog["id"] = catalog["id"].str.strip()
    catalog["시기"] = catalog["시기"].str.strip()
    order = []
    for period in catalog["시기"]:
        if period not in order:
            order.append(period)
    return catalog, order


def _article_sentence(period_table, threshold, n_edges):
    bits = []
    seen = []
    for period in period_table["시기"]:
        if period in seen:
            continue
        seen.append(period)
        part = period_table[period_table["시기"] == period].iloc[0]
        bits.append(f"{period} {int(part['기사수'])}건 {int(part['전체단어수'])}단어")
    return (
        "기사 시기별 빈도를 11_article_period.csv에 남겼다. "
        + ", ".join(bits)
        + f". 같은 문장 기준 {threshold}문장, 선 {n_edges}개. "
        "기사 문장은 넣지 않았다."
    )


def _period_table(frame, catalog, order):
    rows = []
    for period in order:
        part = frame[frame["period"] == period]
        n_docs = int((catalog["시기"] == period).sum())
        total = int(part["count"].sum()) if len(part) else 0
        if len(part) == 0 or total == 0:
            continue
        grouped = part.groupby("token", as_index=False).agg(출현횟수=("count", "sum"), 언급기사수=("doc_id", "nunique"))
        grouped = grouped[grouped["언급기사수"] >= 2].copy()
        grouped["천단어당"] = 1000 * grouped["출현횟수"] / total
        grouped["언급기사비율"] = grouped["언급기사수"] / n_docs
        grouped = grouped.sort_values(
            ["천단어당", "언급기사수", "token"],
            ascending=[False, False, True],
            kind="mergesort",
        ).head(15)
        for rank, (_, row) in enumerate(grouped.iterrows(), start=1):
            rows.append({
                "시기": period,
                "기사수": n_docs,
                "전체단어수": total,
                "순위": rank,
                "단어": row["token"],
                "출현횟수": int(row["출현횟수"]),
                "천단어당": float(row["천단어당"]),
                "언급기사수": int(row["언급기사수"]),
                "언급기사비율": float(row["언급기사비율"]),
            })
    return pd.DataFrame(rows)


def _period_figure(table, order):
    figures.font_name()
    fig, axes = plt.subplots(1, len(order), figsize=(16, 8.2), dpi=150, sharey=False)
    if len(order) == 1:
        axes = [axes]
    for ax, period in zip(axes, order):
        part = table[table["시기"] == period].sort_values("순위", ascending=False, kind="mergesort")
        n_docs = int(part["기사수"].iloc[0]) if len(part) else 0
        labels = [f"언급 기사 {int(n)}/{n_docs}" for n in part["언급기사수"]]
        bars = ax.barh(part["단어"], part["천단어당"], color=figures.IMP)
        ax.bar_label(bars, labels=labels, padding=3, fontsize=7, color="#1C2833")
        peak = float(part["천단어당"].max()) if len(part) else 1
        ax.set_xlim(0, peak * 1.55)
        ax.set_xlabel("천 단어당")
        ax.set_title(f"{period} · {n_docs}건")
    wrapped = "\n".join(textwrap.wrap(ARTICLE_PERIOD_NOTE, width=78))
    fig.text(0.5, 0.055, wrapped, ha="center", va="bottom", fontsize=8, color="#555555")
    figures.save_fig(
        fig, "11_article_period", "public", watermark=ARTICLE_MARK,
        rect=(0, 0.12, 1, 1), mark_x=0.5, mark_ha="center",
    )


def _keyterm_table(frame, order):
    tfidf = pd.read_csv(table_dir() / "11_posting_tfidf.csv", encoding="utf-8-sig")
    picked = tfidf[tfidf["비교"] == "P01"].sort_values("순위", kind="mergesort").head(10)
    words = [str(word) for word in picked["단어"]]
    totals = {period: int(frame.loc[frame["period"] == period, "count"].sum()) for period in order}
    rows = []
    for word in words:
        for period in order:
            part = frame[(frame["period"] == period) & (frame["token"] == word)]
            count = int(part["count"].sum()) if len(part) else 0
            mentions = int(part["doc_id"].nunique()) if len(part) else 0
            total = totals[period]
            rows.append({
                "단어": word,
                "시기": period,
                "천단어당": (1000 * count / total) if total else 0.0,
                "언급기사수": mentions,
            })
    return pd.DataFrame(rows), words


def _keyterm_figure(table, words, order):
    figures.font_name()
    matrix = []
    mentions = []
    for word in words:
        rate_row = []
        mention_row = []
        for period in order:
            cell = table[(table["단어"] == word) & (table["시기"] == period)].iloc[0]
            rate_row.append(float(cell["천단어당"]))
            mention_row.append(int(cell["언급기사수"]))
        matrix.append(rate_row)
        mentions.append(mention_row)
    values = np.array(matrix, dtype=float)
    fig, ax = plt.subplots(figsize=(8.4, 6.8), dpi=150)
    peak = float(values.max()) if values.size else 1
    ax.imshow(values, cmap="Blues", aspect="auto", vmin=0, vmax=peak if peak else 1)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order, rotation=15, ha="right")
    ax.set_yticks(range(len(words)))
    ax.set_yticklabels(words)
    for row_i, word_rates in enumerate(values):
        for col_i, rate in enumerate(word_rates):
            color = "white" if peak and rate >= peak * 0.62 else "#1C2833"
            ax.text(
                col_i, row_i, f"{rate:.1f}\n({mentions[row_i][col_i]})",
                ha="center", va="center", fontsize=8, color=color,
            )
    ax.set_title("지원 공고 P01 상위 단어의 시기별 천 단어당 빈도 (괄호는 언급 기사 수)")
    figures.save_fig(
        fig, "11_article_keyterms", "public", watermark=ARTICLE_MARK,
        rect=(0, 0.08, 1, 1), mark_x=0.5, mark_ha="center",
    )


def _sentence_bags():
    """정리된 본문을 문장으로 나누고 토큰 집합만 남긴다. 문장 글은 저장하지 않는다."""
    synonym_pairs, compound_pairs, user_words, stopwords = load_dictionaries()
    kiwi = make_article_kiwi(user_words)
    article_stops = load_article_stopwords()
    split_re = re.compile(r"[.?!。？！\n]+")
    bags = []
    folder = config.corpus_dir() / "articles"
    for path in sorted(folder.glob("*.txt")):
        raw = path.read_text(encoding="utf-8-sig")
        body, _removed = split_article_lines(raw)
        for piece in split_re.split(body):
            surface = clean_surface(piece, synonym_pairs, compound_pairs)
            tokens, _english, _count = tokenize(surface, kiwi, stopwords)
            bag = {token for token in tokens.split() if token and token not in article_stops}
            if bag:
                bags.append(bag)
    return bags


def _cooccur(frame):
    totals = frame.groupby("token", as_index=False)["count"].sum()
    totals = totals.sort_values(["count", "token"], ascending=[False, True], kind="mergesort")
    top = [str(token) for token in totals["token"].head(30)]
    bags = _sentence_bags()

    def pairs(min_sentences):
        found = []
        for left_i, left in enumerate(top):
            for right in top[left_i + 1:]:
                shared = sum(1 for bag in bags if left in bag and right in bag)
                if shared >= min_sentences:
                    found.append({
                        "단어_a": left,
                        "단어_b": right,
                        "동시등장_문장수": shared,
                        "기준_문장수": min_sentences,
                    })
        found.sort(key=lambda row: (-row["동시등장_문장수"], row["단어_a"], row["단어_b"]))
        return found

    threshold = 3
    found = pairs(threshold)
    while len(found) > 60:
        threshold += 1
        found = pairs(threshold)
        print(f"문장 {threshold} 기준 선 {len(found)}개")
    print(f"문장 최종 기준 {threshold}, 선 {len(found)}개")
    columns = ["단어_a", "단어_b", "동시등장_문장수", "기준_문장수"]
    return top, pd.DataFrame(found, columns=columns), threshold


def _article_network(top, edges, threshold):
    figures.font_name()
    linked = set()
    if not edges.empty:
        linked.update(edges["단어_a"])
        linked.update(edges["단어_b"])
    isolated = [token for token in top if token not in linked]
    graph = nx.Graph()
    for token in top:
        if token in linked:
            graph.add_node(token)
    if not edges.empty:
        for row in edges.itertuples(index=False):
            graph.add_edge(row.단어_a, row.단어_b, weight=int(row.동시등장_문장수))
    layout = nx.spring_layout(graph, seed=20261218, k=1.35, iterations=80) if graph.number_of_nodes() else {}
    _separate(layout, "프로젝트", "맥락")
    fig, ax = plt.subplots(figsize=(12, 9), dpi=150)
    if graph.number_of_nodes():
        weights = [graph[left][right]["weight"] for left, right in graph.edges]
        peak = max(weights) if weights else 1
        widths = [0.6 + 2.4 * (graph[left][right]["weight"] / peak) for left, right in graph.edges]
        nx.draw_networkx_edges(graph, layout, ax=ax, width=widths, alpha=0.45, edge_color="#7F8C8D")
        nx.draw_networkx_nodes(graph, layout, ax=ax, node_color=figures.IMP, node_size=900)
        _labels_outside(ax, layout, 9)
    ax.set_axis_off()
    ax.set_title(f"같은 문장에 함께 나온 단어 · 상위 30 · {threshold}문장 이상")
    dropped = "없음" if not isolated else ", ".join(isolated)
    print(f"그림에서 뺀 단어 {len(isolated)}개: {dropped}")
    note = f"문장 단위. 기준 {threshold}문장, 선 {0 if edges.empty else len(edges)}개. 선이 없어 뺀 단어: {dropped}"
    wrapped = "\n".join(textwrap.wrap(note, width=90))
    fig.text(0.5, 0.055, wrapped, ha="center", va="bottom", fontsize=8, color="#555555")
    figures.save_fig(
        fig, "11_article_network", "public", watermark=ARTICLE_MARK,
        rect=(0, 0.12, 1, 1), mark_x=0.5, mark_ha="center",
    )


def _removed_line_counts(catalog):
    counts = {doc_id: 0 for doc_id in catalog["id"]}
    path = processed_dir() / "review_removed_lines.csv"
    if path.exists():
        removed = pd.read_csv(path, encoding="utf-8-sig", usecols=["doc_id"])
        for doc_id, n in removed["doc_id"].astype(str).value_counts().items():
            counts[doc_id] = int(n)
    return counts


def _write_articles_json(period_table, keyterms, removed_counts, threshold, n_edges):
    """표가 저장된 뒤 results.json의 articles만 다시 맞춘다. 본문은 build_results와 같다."""
    del period_table, keyterms, removed_counts, threshold, n_edges
    from results_json import _articles_payload

    path = out_dir() / "results.json"
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    data["articles"] = _articles_payload()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def step_articles():
    path = processed_dir() / "corpus_articles_counts.csv"
    if not path.exists():
        return "기사 집계 파일이 없다"
    frame = pd.read_csv(path, encoding="utf-8-sig")
    catalog, order = _article_catalog()
    n_docs = int(catalog["id"].nunique())
    counted = int(frame["doc_id"].nunique())
    if n_docs != 20 or counted != 20:
        print(f"확인 필요: 목록 {n_docs}건, 집계에 나온 문서 {counted}건")
        raise SystemExit(1)
    period_n = {period: int((catalog["시기"] == period).sum()) for period in order}
    print("시기별 기사 수", {period: period_n[period] for period in order})
    third = order[2] if len(order) > 2 else ""
    third_ids = set(catalog.loc[catalog["시기"] == third, "id"])
    if period_n.get(order[0]) != 6 or period_n.get(order[1]) != 9 or period_n.get(third) != 5:
        print("확인 필요: 시기별 기사 수가 6, 9, 5가 아닙니다", period_n)
        raise SystemExit(1)
    if not {"C03", "C04", "C05"} <= third_ids:
        print("확인 필요: C03 C04 C05가 세 번째 시기에 없습니다", sorted(third_ids))
        raise SystemExit(1)
    table = _period_table(frame, catalog, order)
    write_table(table, "11_article_period.csv", public=True, data_note=ARTICLE_DATA_NOTE)
    _append_note("11_article_period.csv", ARTICLE_PERIOD_NOTE)
    _period_figure(table, order)
    keyterms, words = _keyterm_table(frame, order)
    write_table(keyterms, "11_article_keyterms.csv", public=True, data_note=ARTICLE_DATA_NOTE)
    _keyterm_figure(keyterms, words, order)
    top, edges, threshold = _cooccur(frame)
    write_table(edges, "11_article_cooccur_edges.csv", public=True)
    _append_note(
        "11_article_cooccur_edges.csv",
        (
            f"기사 전체 TF 상위 30단어. 두 단어가 같은 문장에 {threshold}번 이상 나오면 선으로 잇는다. "
            f"선 {len(edges)}개. 기준은 3문장에서 시작해 선이 60개 이하가 될 때까지 1씩 올렸다."
        ),
        replace=True,
    )
    _article_network(top, edges, threshold)
    removed_counts = _removed_line_counts(catalog)
    _write_articles_json(table, keyterms, removed_counts, threshold, len(edges))
    figures.flush_log()
    sentence = _article_sentence(table, threshold, len(edges))
    print(sentence)
    return sentence


def run_text():
    text = pd.read_excel(processed_dir() / "04_전처리결과.xlsx", sheet_name="TF분석용_토큰")
    free = step_free_text(text)
    postings = step_postings(_load_postings())
    print(free["sentence"])
    print(postings["sentence"])
    figures.flush_log()
    return {"free": free, "postings": postings}


if __name__ == "__main__":
    run_text()
