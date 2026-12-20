"""설문 응답 전처리.

기획서 6장 순서를 따른다. 정답 파일(문제행 목록, 심어 둔 정답 시트)은 읽지 않는다.
빈칸은 평균으로 채우지 않고, 크게 튀는 숫자 행도 지우지 않는다.
"""
import re
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

import config

CODE_RE = re.compile(r"(?<![A-Z0-9])([GEPT][1-4])\.")
TIME_RE = re.compile(
    r"^(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\s+(오전|오후)\s+(\d{1,2}):(\d{2}):(\d{2})$"
)
POST_EDIT_SCORE = {
    "거의 고치지 않는다": 1,
    "가끔 고친다": 2,
    "절반 정도 고친다": 3,
    "거의 항상 고친다": 4,
}
ROLE_CODES = ["art", "plan", "prog"]
CAREER_CODES = ["student", "le3", "gt3"]
TEAM_CODES = ["solo", "2to5", "6plus"]
TOOL_CODES = ["web", "local", "builtin"]
ASSET_CODES = ["2d", "ui", "3d", "etc"]
KANO_SYMBOL = {
    "마음에 든다": "L",
    "당연히 있어야 한다": "M",
    "상관없다": "N",
    "참을 수 있다": "W",
    "마음에 들지 않는다": "D",
}
# 행 = 있을 때, 열 = 없을 때
KANO_TABLE = {
    ("L", "L"): "Q", ("L", "M"): "A", ("L", "N"): "A", ("L", "W"): "A", ("L", "D"): "O",
    ("M", "L"): "R", ("M", "M"): "I", ("M", "N"): "I", ("M", "W"): "I", ("M", "D"): "M",
    ("N", "L"): "R", ("N", "M"): "I", ("N", "N"): "I", ("N", "W"): "I", ("N", "D"): "M",
    ("W", "L"): "R", ("W", "M"): "I", ("W", "N"): "I", ("W", "W"): "I", ("W", "D"): "M",
    ("D", "L"): "R", ("D", "M"): "R", ("D", "N"): "R", ("D", "W"): "R", ("D", "D"): "Q",
}
HELPER_COLUMNS = {"_timestamp_raw", "_source_row", "_early", "_key"}


def load_spec():
    config.survey_spec_dir()
    import spec as spec_module
    return spec_module


def is_blank(value):
    if value is None:
        return True
    try:
        missing = pd.isna(value)
    except TypeError:
        return False
    if isinstance(missing, bool):
        if missing:
            return True
    elif bool(np.all(missing)):
        return True
    return isinstance(value, str) and value.strip() == ""


def parse_kr_timestamp(value):
    """'2026. 11. 27 오후 10:10:00'. 오후 12시는 12시, 오전 12시는 0시. 로케일에 기대지 않는다."""
    text = "" if is_blank(value) else str(value).strip()
    match = TIME_RE.match(text)
    if not match:
        raise ValueError(f"시각 형식을 읽을 수 없습니다: {value!r}")
    year, month, day, ampm, hour, minute, second = match.groups()
    hour = int(hour)
    if ampm == "오전":
        hour = 0 if hour == 12 else hour
    else:
        hour = hour if hour == 12 else hour + 12
    return datetime(int(year), int(month), int(day), hour, int(minute), int(second))


def canon(value):
    if is_blank(value):
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (bool, np.bool_)):
        return str(bool(value))
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if number.is_integer():
            return str(int(number))
        return repr(number)
    return str(value).strip()


def column_map(spec):
    mapping = {
        "타임스탬프": "timestamp",
        spec.Q_CONSENT: "consent",
        spec.Q_ELIG: "eligible",
        spec.Q_O1: "O1",
        spec.Q_O2: "O2",
        spec.Q_O3: "O3",
        spec.Q_PRIORITY: "priority_items",
        spec.Q_OPT_CONSENT: "opt_consent",
        spec.Q_GENDER: "gender",
        spec.Q_T1: "T1_text",
        spec.Q_T2: "T2_text",
        spec.Q_T3: "T3_text",
    }
    for code, question, _kind, _opts in spec.BASIC:
        mapping[question] = code
    for _title, name, items in spec.AREAS:
        for code, text in items:
            label = spec.row_label(code, text)
            mapping[f"{spec.imp_title(name)} [{label}]"] = f"{code}_I"
            mapping[f"{spec.sat_title(name)} [{label}]"] = f"{code}_S"
    for code, text in spec.KANO_FEATURES:
        label = spec.row_label(code, text)
        mapping[f"{spec.Q_KANO_F} [{label}]"] = f"{code}_F"
        mapping[f"{spec.Q_KANO_D} [{label}]"] = f"{code}_D"
    return mapping


def load_renamed_survey(frame=None):
    """설문지 응답 시트1만 읽고 열 이름을 바꾼다. 정답 시트는 열지 않는다.

    frame을 넘기면 파일을 읽지 않고 그 표를 쓴다. 시뮬레이션이 같은 변환을 다시 쓰기 위한 입구다.
    """
    spec = load_spec()
    if frame is None:
        frame = pd.read_excel(config.survey_xlsx(), sheet_name="설문지 응답 시트1", engine="openpyxl")
    else:
        frame = frame.copy()
    mapping = column_map(spec)
    unknown = [name for name in frame.columns if name not in mapping]
    missing = [name for name in mapping if name not in frame.columns]
    if unknown or missing or len(frame.columns) != len(mapping) or len(set(mapping.values())) != len(mapping):
        print(f"열 개수 {len(frame.columns)}. 이름을 못 붙인 열 {len(unknown)}개, 데이터에 없는 제목 {len(missing)}개.")
        for name in unknown:
            print("  데이터 열:", repr(name))
        for name in missing:
            print("  사전에만 있음:", repr(name))
        raise SystemExit(1)
    renamed = frame.rename(columns=mapping)
    if renamed.columns.duplicated().any():
        print("이름이 겹친 열:", list(renamed.columns[renamed.columns.duplicated()]))
        raise SystemExit(1)
    renamed["_timestamp_raw"] = renamed["timestamp"].map(lambda value: "" if is_blank(value) else str(value).strip())
    parsed = []
    for raw_text in renamed["_timestamp_raw"]:
        try:
            parsed.append(parse_kr_timestamp(raw_text))
        except ValueError as exc:
            print(exc)
            raise SystemExit(1) from exc
    renamed["timestamp"] = parsed
    renamed["_source_row"] = np.arange(len(renamed)) + 2
    return renamed


def early_reason(consent, eligible, timestamp, t1_text):
    """처음 걸린 사유 하나만. 해당 없으면 None."""
    spec = load_spec()
    if consent == spec.CONSENT_NO:
        return "동의 안 함"
    eligible_text = "" if is_blank(eligible) else str(eligible).strip()
    if eligible_text.startswith("아니요"):
        return "조건 미충족"
    t1 = "" if is_blank(t1_text) else str(t1_text)
    if timestamp < config.SURVEY_OPEN or t1 == "테스트":
        return "테스트 응답"
    return None


def add_content_key(frame):
    columns = [name for name in frame.columns if name not in HELPER_COLUMNS and name != "timestamp"]
    keyed = frame.copy()
    keyed["_key"] = [
        tuple(canon(row[name]) for name in columns)
        for row in keyed[columns].to_dict("records")
    ]
    return keyed


def find_duplicate_groups(frame):
    """timestamp를 뺀 값이 같고, 시간순으로 이웃한 차이가 5분 이하인 묶음(2행 이상)."""
    keyed = add_content_key(frame)
    found = []
    limit = timedelta(minutes=5)
    for _key, sub in keyed.groupby("_key", sort=False):
        sub = sub.sort_values(["timestamp", "_source_row"], kind="mergesort")
        indexes = list(sub.index)
        times = list(sub["timestamp"])
        start = 0
        for pos in range(1, len(sub) + 1):
            end_of_group = pos == len(sub) or (times[pos] - times[pos - 1]) > limit
            if not end_of_group:
                continue
            chunk = indexes[start:pos]
            if len(chunk) >= 2:
                found.append(keyed.loc[chunk].sort_values(["timestamp", "_source_row"], kind="mergesort"))
            start = pos
    return found


def _basic_options(spec, code):
    for name, _question, _kind, options in spec.BASIC:
        if name == code:
            return options
    raise SystemExit(f"BASIC에 {code}가 없습니다.")


def _require_same_length(label, options, codes):
    if len(options) != len(codes):
        raise SystemExit(f"{label} 보기 수({len(options)})와 코드 수({len(codes)})가 다릅니다.")


def _series_int(values, index):
    return pd.Series(values, index=index, dtype="Int64")


def _to_scale(value):
    if is_blank(value):
        return pd.NA, "blank"
    if isinstance(value, str) and value.strip() == "판단 어려움":
        return pd.NA, "dk"
    try:
        number = float(str(value).strip()) if isinstance(value, str) else float(value)
    except (TypeError, ValueError):
        return pd.NA, "bad"
    if not number.is_integer():
        return pd.NA, "bad"
    number = int(number)
    if number < 1 or number > 5:
        return pd.NA, "bad"
    return number, None


def _to_bounded_int(value, low, high):
    if is_blank(value):
        return pd.NA, "blank"
    try:
        number = float(str(value).strip()) if isinstance(value, str) else float(value)
    except (TypeError, ValueError):
        return pd.NA, "bad"
    if not number.is_integer():
        return pd.NA, "bad"
    number = int(number)
    if number < low or number > high:
        return pd.NA, "out"
    return number, None


def _leading_int(value):
    text = "" if is_blank(value) else str(value).strip()
    match = re.match(r"(\d+)", text)
    if not match:
        return pd.NA
    return int(match.group(1))


def _natural_log(series):
    logged = []
    for value in series:
        if is_blank(value):
            logged.append(np.nan)
        else:
            logged.append(float(np.log(float(value))))
    return pd.Series(logged, index=series.index, dtype="float64")


def _outlier_flag(logged):
    known = logged.dropna()
    q1 = float(known.quantile(0.25))
    q3 = float(known.quantile(0.75))
    iqr = q3 - q1
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    flags = []
    for value in logged:
        if pd.isna(value):
            flags.append(pd.NA)
        elif value < low or value > high:
            flags.append(1)
        else:
            flags.append(0)
    return _series_int(flags, logged.index), low, high


def _as_category(series, categories, ordered):
    present = []
    for value in series:
        if is_blank(value):
            present.append(pd.NA)
        else:
            present.append(str(value).strip())
    unknown = sorted({value for value in present if not is_blank(value) and value not in categories})
    if unknown:
        raise SystemExit(f"범주에 없는 값: {unknown}")
    return pd.Categorical(present, categories=categories, ordered=ordered)


def item_codes(spec):
    return [code for code, _text in spec.ALL_ITEMS]


def kano_codes(spec):
    return [code for code, _text in spec.KANO_FEATURES]


def stats_columns(spec):
    codes = item_codes(spec)
    kanos = kano_codes(spec)
    columns = [
        "respondent_id", "data_type", "timestamp",
        "age_band", "role", "role_code", "career", "career_code",
        "team_size", "team_code", "tool_type", "tool_code",
        "asset_type", "asset_code", "is_3d",
        "use_count_band", "gen_attempts_band", "adopt_min_band", "post_edit", "post_edit_label",
        "recruit_channel",
    ]
    columns += [f"{code}_I" for code in codes]
    columns += [f"{code}_S" for code in codes]
    columns += [f"{code}_G" for code in codes]
    for code in kanos:
        columns += [f"{code}_F", f"{code}_D", f"{code}_cat"]
    columns += ["O1", "O2", "O3"]
    columns += [f"priority_{code}" for code in codes]
    columns += ["priority_n", "priority_none", "opt_consent", "gender"]
    return columns


def _codebook_row(name, question, kind, value_range, blank_rule, link):
    return {
        "변수명": name,
        "원래 문항(전체 제목)": question,
        "유형": kind,
        "값/범위": value_range,
        "빈칸 기준": blank_rule,
        "분석 연결": link,
    }


def build_codebook(spec):
    """변수사전. 문항 제목은 spec.py에서 만든다. 분석 연결 문장은 지시서의 변수 역할이다."""
    rows = [
        _codebook_row(
            "respondent_id", "전처리에서 부여", "관리", "R001부터 timestamp 순",
            "빈칸 없음", "행 구분, 합성데이터 표시",
        ),
        _codebook_row(
            "data_type", "전처리에서 부여", "관리", "synthetic",
            "빈칸 없음", "행 구분, 합성데이터 표시",
        ),
        _codebook_row(
            "survey_version", "안내 시트", "관리", spec.SURVEY_VERSION,
            "응답자별 열이 아님", "설문 버전 기록",
        ),
        _codebook_row(
            "timestamp", "타임스탬프", "관리", "응답 시각",
            "빈칸 없음", "정렬, 공개 전 테스트 제외, 중복 제출 판정",
        ),
        _codebook_row(
            "consent", spec.Q_CONSENT, "동의", f"{spec.CONSENT_YES} / {spec.CONSENT_NO}",
            "해당 없음", "분석 대상 거르기",
        ),
        _codebook_row(
            "eligible", spec.Q_ELIG, "동의", f"{spec.ELIG_YES} / {spec.ELIG_NO}",
            "동의 안 함 행은 빈칸", "분석 대상 거르기",
        ),
    ]
    link_note = {
        "age_band": "응답자 구성",
        "role": "H3 (G2_I), 우선 선택률 비교, 자유 의견 집단 비교",
        "career": "H4 (T2_G), H6 (P4)",
        "team_size": "H2 (T4_I), Kano K4",
        "tool_type": "H5 (E1_S)",
        "asset_type": "3D 제작자 구분 (P2)",
        "use_count": "응답자 구성. 구간별 인원·비율과 중앙 구간. 가설 검정에는 쓰지 않음",
        "gen_attempts": "H7 보조 (gen_attempts_band)",
        "adopt_min": "H7 (adopt_min_band)",
        "post_edit": "H7 보조",
    }
    for code, question, kind, options in spec.BASIC:
        if code in spec.NUMBER_BANDS:
            phrases = " / ".join(
                f"{index} {label}" for index, label in enumerate(spec.band_options(code), start=1)
            )
            rows.append(_codebook_row(
                f"{code}_band", question, "순서형(구간 1~5)", phrases,
                "필수. 보기에 없으면 처리를 멈춤. 평균으로 채우지 않음",
                link_note[code],
            ))
            continue
        if code == "recruit_channel":
            rows.append(_codebook_row(
                code, question, "범주",
                " / ".join(options),
                "동의 안 함·조건 미충족은 빈칸. 평균으로 채우지 않음",
                "응답자 구성·경력별 교차표, 가설 검정에는 쓰지 않음",
            ))
            continue
        if kind == "choice" and code != "post_edit":
            ordered = code in {"age_band", "career", "team_size"}
            rows.append(_codebook_row(
                code, question, "순서형" if ordered else "범주형",
                " / ".join(options), "필수. 평균·최빈값으로 채우지 않음", link_note[code],
            ))
        elif code == "post_edit":
            rows.append(_codebook_row(
                code, question, "순서형",
                "1 거의 고치지 않는다, 2 가끔 고친다, 3 절반 정도 고친다, 4 거의 항상 고친다",
                "필수. 원래 글은 post_edit_label", link_note[code],
            ))
            rows.append(_codebook_row(
                "post_edit_label", question, "범주형", " / ".join(options),
                "필수", "post_edit의 원래 보기",
            ))
        else:
            raise SystemExit(f"변수사전에 없는 기본 문항 유형: {code} {kind}")
    rows.extend([
        _codebook_row("role_code", "role에서 파생", "파생", "art / plan / prog", "role이 있으면 빈칸 없음", "그래프 라벨"),
        _codebook_row("career_code", "career에서 파생", "파생", "student / le3 / gt3", "career가 있으면 빈칸 없음", "그래프 라벨"),
        _codebook_row("team_code", "team_size에서 파생", "파생", "solo / 2to5 / 6plus", "team_size가 있으면 빈칸 없음", "그래프 라벨"),
        _codebook_row("tool_code", "tool_type에서 파생", "파생", "web / local / builtin", "tool_type이 있으면 빈칸 없음", "그래프 라벨"),
        _codebook_row("asset_code", "asset_type에서 파생", "파생", "2d / ui / 3d / etc", "asset_type이 있으면 빈칸 없음", "그래프 라벨"),
        _codebook_row("is_3d", "asset_type에서 파생", "파생", "3D 모델·텍스처면 1, 아니면 0", "asset이 있으면 빈칸 없음", "3D 제작 여부"),
    ])
    for _title, area, items in spec.AREAS:
        for code, text in items:
            label = spec.row_label(code, text)
            rows.append(_codebook_row(
                f"{code}_I", f"{spec.imp_title(area)} [{label}]", "리커트(중요도)",
                "1~5 정수", "필수. 빈칸·범위 밖이면 처리를 멈춤. 평균으로 채우지 않음",
                "H1, IPA. 차이 _G = _I − _S",
            ))
            rows.append(_codebook_row(
                f"{code}_S", f"{spec.sat_title(area)} [{label}]", "리커트(만족도)",
                "1~5 정수. 판단 어려움은 결측", "판단 어려움과 빈칸은 결측. 평균으로 채우지 않음",
                "H1, IPA. 차이 _G = _I − _S",
            ))
            rows.append(_codebook_row(
                f"{code}_G", f"{label} 중요도−만족도", "파생(격차)",
                "정수. 만족도가 결측이면 결측", "만족도 결측이면 결측",
                "IPA 격차",
            ))
    for code, text in spec.KANO_FEATURES:
        label = spec.row_label(code, text)
        rows.append(_codebook_row(
            f"{code}_F", f"{spec.Q_KANO_F} [{label}]", "Kano응답",
            " / ".join(spec.KANO_COLS), "둘 중 하나라도 빈칸이면 Kano 분류는 결측",
            "Kano 범주, 만족·불만 계수",
        ))
        rows.append(_codebook_row(
            f"{code}_D", f"{spec.Q_KANO_D} [{label}]", "Kano응답",
            " / ".join(spec.KANO_COLS), "둘 중 하나라도 빈칸이면 Kano 분류는 결측",
            "Kano 범주, 만족·불만 계수",
        ))
        rows.append(_codebook_row(
            f"{code}_cat", f"{label} Kano 분류", "Kano분류",
            "A 매력적 / O 일원적 / M 당연적 / I 무관심 / R 역방향 / Q 모순",
            "F 또는 D가 빈칸이면 결측", "Kano 품질 유형",
        ))
    rows.extend([
        _codebook_row("O1", spec.Q_O1, "리커트", "1~5. 보기 맨 앞 숫자", "필수", "응답 분포, 항목 만족도와의 관계"),
        _codebook_row("O2", spec.Q_O2, "리커트", "1~5. 보기 맨 앞 숫자", "필수", "응답 분포"),
        _codebook_row("O3", spec.Q_O3, "리커트", "1~5. 보기 맨 앞 숫자", "필수. 결측 0을 검증", "H8"),
        _codebook_row(
            "priority_items", spec.Q_PRIORITY, "복수선택",
            "항목 코드 1~3개 또는 특별히 없음. 원문은 통계분석용에 넣지 않고 priority_*로 펼침",
            "필수", "우선 개선 항목의 원문",
        ),
    ])
    for code, text in spec.ALL_ITEMS:
        rows.append(_codebook_row(
            f"priority_{code}", f"{spec.Q_PRIORITY} 중 {spec.row_label(code, text)}",
            "이진", "선택 1, 미선택 0", "빈칸 없음", "선택률, 우선순위 규칙",
        ))
    rows.extend([
        _codebook_row("priority_n", "priority_*의 합", "파생", "0~3", "빈칸 없음. 3을 넘으면 처리를 멈춤", "고른 개수"),
        _codebook_row(
            "priority_none", "특별히 없음", "이진",
            "특별히 없음만 고르면 1, 아니면 0",
            "다른 항목과 함께 고르면 0으로 보고 건수를 기록", "우선 개선 없음",
        ),
        _codebook_row(
            "opt_consent", spec.Q_OPT_CONSENT, "동의",
            f"{spec.OPT_YES} / {spec.OPT_NO}", "필수", "응답자 구성",
        ),
        _codebook_row(
            "gender", spec.Q_GENDER, "범주형", " / ".join(spec.GENDER_OPTS),
            "선택. 미동의 행은 빈칸이어야 함. 평균으로 채우지 않음", "응답자 구성",
        ),
        _codebook_row("T1_text", spec.Q_T1, "텍스트", "자유 기술", "선택. 미동의 행은 빈칸. 통계분석용에는 넣지 않음", "만족도가 낮은 항목과 불편 상황 연결, 역할별 표현 비교"),
        _codebook_row("T2_text", spec.Q_T2, "텍스트", "자유 기술", "선택. 미동의 행은 빈칸. 통계분석용에는 넣지 않음", "개선 요구 TF, 기능 아이디어"),
        _codebook_row("T3_text", spec.Q_T3, "텍스트", "자유 기술", "선택. 미동의 행은 빈칸. 통계분석용에는 넣지 않음", "중요도·만족도가 모두 높은 항목과 연결해 지켜야 할 점 확인"),
    ])
    return pd.DataFrame(rows)


def _excluded_table(frame, reason_series):
    return pd.DataFrame({
        "원래 행 번호": frame["_source_row"].astype(int).to_numpy(),
        "timestamp": frame["_timestamp_raw"].to_numpy(),
        "사유": reason_series,
    })


def _log(step, before, after, removed, reason, note):
    return {
        "단계": step,
        "처리 전 행 수": before,
        "처리 후 행 수": after,
        "뺀 수": removed,
        "사유": reason,
        "비고": note,
    }


def build_survey(frame=None):
    spec = load_spec()
    frame = load_renamed_survey(frame)
    logs = []
    n_raw = len(frame)
    logs.append(_log(
        "원본 로드", n_raw, n_raw, 0, "",
        "설문지 응답 시트1. 교육용 합성데이터 — 실제 응답 아님. "
        "원래 행 번호는 엑셀 행 번호(1행은 머리글).",
    ))
    frame["_early"] = [
        early_reason(consent, eligible, timestamp, t1_text)
        for consent, eligible, timestamp, t1_text in zip(
            frame["consent"], frame["eligible"], frame["timestamp"], frame["T1_text"]
        )
    ]
    excluded_frames = []
    current = frame
    for reason in ["동의 안 함", "조건 미충족", "테스트 응답"]:
        hit = current["_early"] == reason
        before = len(current)
        excluded_frames.append(_excluded_table(current.loc[hit], reason))
        current = current.loc[~hit].copy()
        logs.append(_log(reason, before, len(current), int(hit.sum()), reason, "처음 걸린 사유 하나만 기록"))

    groups = find_duplicate_groups(current)
    drop_index = []
    bundle_notes = []
    duplicate_rows = []
    for number, group in enumerate(groups, start=1):
        kept = group.iloc[-1]
        removed = group.iloc[:-1]
        drop_index.extend(list(removed.index))
        removed_text = ", ".join(removed["_timestamp_raw"].tolist())
        bundle_notes.append(f"묶음{number} 남김 {kept['_timestamp_raw']} / 제외 {removed_text}")
        duplicate_rows.append(_excluded_table(removed, "중복 제출"))
    before = len(current)
    current = current.drop(index=drop_index).copy()
    logs.append(_log(
        "중복 제출", before, len(current), len(drop_index), "중복 제출",
        "timestamp를 뺀 값이 같고 이웃 시각 차이가 5분 이하인 묶음에서 마지막만 남김. "
        + (" | ".join(bundle_notes) if bundle_notes else "묶음 없음"),
    ))
    if duplicate_rows:
        excluded_frames.extend(duplicate_rows)
    excluded = pd.concat(excluded_frames, ignore_index=True)
    excluded = excluded.sort_values("원래 행 번호", kind="mergesort").reset_index(drop=True)

    current = current.sort_values(["timestamp", "_source_row"], kind="mergesort").reset_index(drop=True)
    current["respondent_id"] = [f"R{i:03d}" for i in range(1, len(current) + 1)]
    current["data_type"] = "synthetic"
    logs.append(_log(
        "응답자 번호", len(current), len(current), 0, "",
        "timestamp 오름차순. respondent_id=R001부터. data_type=synthetic (교육용 합성데이터).",
    ))

    codes = item_codes(spec)
    dk_notes = []
    for code in codes:
        scores = []
        problems = []
        for value in current[f"{code}_I"]:
            number, problem = _to_scale(value)
            if problem is not None:
                problems.append(value)
            scores.append(number)
        if problems:
            print(f"{code}_I에서 1~5가 아닌 값 {len(problems)}개. 예: {problems[:5]!r}")
            raise SystemExit(1)
        current[f"{code}_I"] = _series_int(scores, current.index)

    dk_counts = {}
    other_blank = {}
    for code in codes:
        scores = []
        dk = 0
        blank = 0
        bad = []
        for value in current[f"{code}_S"]:
            number, problem = _to_scale(value)
            if problem == "dk":
                dk += 1
            elif problem == "blank":
                blank += 1
            elif problem == "bad":
                bad.append(value)
            scores.append(number)
        if bad:
            print(f"{code}_S에서 해석할 수 없는 값 {len(bad)}개. 예: {bad[:5]!r}")
            raise SystemExit(1)
        current[f"{code}_S"] = _series_int(scores, current.index)
        dk_counts[code] = dk
        other_blank[code] = blank
        dk_notes.append(f"{code} 판단 어려움 {dk}건, 그 외 빈칸 {blank}건")
    logs.append(_log(
        "만족도 판단 어려움", len(current), len(current), 0, "",
        "빈칸은 평균으로 채우지 않음. " + ", ".join(dk_notes),
    ))

    band_blank = []
    for code in spec.NUMBER_BANDS:
        options = spec.band_options(code)
        converted = []
        bad = []
        for respondent, value in zip(current["respondent_id"], current[code]):
            if is_blank(value):
                band_blank.append(f"{respondent} {code}=빈칸")
                converted.append(pd.NA)
                continue
            text = str(value).strip()
            if text not in options:
                bad.append(f"{respondent} {text!r}")
                converted.append(pd.NA)
                continue
            converted.append(spec.band_code(code, text))
        if bad:
            print(f"{code} 보기를 구간 코드로 바꾸지 못했습니다: {bad[:5]}")
            raise SystemExit(1)
        current[f"{code}_band"] = _series_int(converted, current.index)
        current = current.drop(columns=[code])
    logs.append(_log(
        "구간 코드", len(current), len(current), 0, "",
        "설문 v2.1: 숫자 3문항 구간형(예비 입력 반영). 보기 문구를 1~5로 바꿈. "
        + ("분석에 남은 행의 빈칸 0건" if not band_blank else f"빈칸 {len(band_blank)}건: " + "; ".join(band_blank)),
    ))

    for code in ["O1", "O2", "O3"]:
        converted = []
        bad = []
        for value in current[code]:
            number = _leading_int(value)
            if is_blank(number):
                bad.append(value)
            converted.append(number)
        if bad:
            print(f"{code}에서 맨 앞 숫자를 읽지 못한 값 {len(bad)}개. 예: {bad[:5]!r}")
            raise SystemExit(1)
        current[code] = _series_int(converted, current.index)

    post_options = _basic_options(spec, "post_edit")
    missing_post = [option for option in post_options if option not in POST_EDIT_SCORE]
    if missing_post:
        print("post_edit 보기에 점수 규칙이 없습니다:", missing_post)
        raise SystemExit(1)
    labels = []
    scores = []
    bad_post = []
    for value in current["post_edit"]:
        text = "" if is_blank(value) else str(value).strip()
        labels.append(text)
        if text not in POST_EDIT_SCORE:
            bad_post.append(text)
            scores.append(pd.NA)
        else:
            scores.append(POST_EDIT_SCORE[text])
    if bad_post:
        print("post_edit 보기를 점수로 바꾸지 못했습니다:", bad_post[:5])
        raise SystemExit(1)
    current["post_edit_label"] = labels
    current["post_edit"] = _series_int(scores, current.index)

    code_plan = [
        ("role", ROLE_CODES, False),
        ("career", CAREER_CODES, True),
        ("team_size", TEAM_CODES, True),
        ("tool_type", TOOL_CODES, False),
        ("asset_type", ASSET_CODES, False),
        ("age_band", None, True),
        ("gender", None, False),
    ]
    for column, short_codes, ordered in code_plan:
        if column == "age_band":
            options = _basic_options(spec, "age_band")
            current[column] = _as_category(current[column], options, ordered=True)
            continue
        if column == "gender":
            current[column] = _as_category(current[column], list(spec.GENDER_OPTS), ordered=False)
            continue
        options = _basic_options(spec, column)
        _require_same_length(column, options, short_codes)
        mapping = dict(zip(options, short_codes))
        short = []
        for value in current[column]:
            text = "" if is_blank(value) else str(value).strip()
            if text not in mapping:
                print(f"{column} 값을 코드로 바꾸지 못했습니다: {text!r}")
                raise SystemExit(1)
            short.append(mapping[text])
        short_name = {
            "role": "role_code",
            "career": "career_code",
            "team_size": "team_code",
            "tool_type": "tool_code",
            "asset_type": "asset_code",
        }[column]
        current[short_name] = short
        current[column] = _as_category(current[column], options, ordered=ordered)
    current["is_3d"] = _series_int(
        [pd.NA if is_blank(code) else int(code == "3d") for code in current["asset_code"]],
        current.index,
    )

    for code in codes:
        current[f"{code}_G"] = current[f"{code}_I"] - current[f"{code}_S"]

    known_codes = set(codes)
    both_none = 0
    priority_frames = {f"priority_{code}": [] for code in codes}
    priority_n = []
    priority_none = []
    for respondent, raw_value in zip(current["respondent_id"], current["priority_items"]):
        text = "" if is_blank(raw_value) else str(raw_value).strip()
        found = []
        for code in CODE_RE.findall(text):
            if code not in known_codes:
                print(f"{respondent} 우선순위에서 알 수 없는 코드 {code}: {text!r}")
                raise SystemExit(1)
            if code not in found:
                found.append(code)
        if len(found) > 3:
            print(f"{respondent} 우선순위를 3개보다 많이 골랐습니다: {found} / {text!r}")
            raise SystemExit(1)
        chose_none = "특별히 없음" in text
        if chose_none and found:
            both_none += 1
            none_flag = 0
        elif chose_none:
            none_flag = 1
        else:
            none_flag = 0
        for code in codes:
            priority_frames[f"priority_{code}"].append(1 if code in found else 0)
        priority_n.append(len(found))
        priority_none.append(none_flag)
    for name, values in priority_frames.items():
        current[name] = _series_int(values, current.index)
    current["priority_n"] = _series_int(priority_n, current.index)
    current["priority_none"] = _series_int(priority_none, current.index)
    logs.append(_log(
        "체크박스", len(current), len(current), 0, "",
        f"특별히 없음과 다른 항목을 함께 고른 행 {both_none}건. 함께 고른 경우 다른 항목만 인정하고 priority_none=0.",
    ))
    logs.append(_log(
        "설문 v2", len(current), len(current), 0, "",
        "설문 v2: 문구 수정, 모집 경로 추가",
    ))
    logs.append(_log(
        "설문 v2.1", len(current), len(current), 0, "",
        "설문 v2.1: 숫자 3문항 구간형(예비 입력 반영)",
    ))

    for code in kano_codes(spec):
        categories = []
        for functional, dysfunctional in zip(current[f"{code}_F"], current[f"{code}_D"]):
            if is_blank(functional) or is_blank(dysfunctional):
                categories.append(pd.NA)
                continue
            left = KANO_SYMBOL.get(str(functional).strip())
            right = KANO_SYMBOL.get(str(dysfunctional).strip())
            if left is None or right is None:
                print(f"{code} Kano 보기를 기호로 바꾸지 못했습니다: {functional!r} / {dysfunctional!r}")
                raise SystemExit(1)
            categories.append(KANO_TABLE[(left, right)])
        current[f"{code}_cat"] = pd.Series(categories, index=current.index, dtype="object")

    declined = current["opt_consent"].map(
        lambda value: isinstance(value, str) and value.startswith("동의하지 않습니다")
    )
    for column in ["gender", "T1_text", "T2_text", "T3_text"]:
        filled = current[column].map(lambda value: not is_blank(value))
        bad_ids = current.loc[declined & filled, "respondent_id"].tolist()
        if bad_ids:
            print(f"선택 정보에 동의하지 않았는데 {column}이 채워진 행: {bad_ids}")
            raise SystemExit(1)

    export_columns = stats_columns(spec)
    missing_cols = [name for name in export_columns if name not in current.columns]
    if missing_cols:
        print("통계분석용 열이 없습니다:", missing_cols)
        raise SystemExit(1)
    text_columns = ["T1_text", "T2_text", "T3_text"]
    full = current[export_columns + text_columns].copy()
    stats = current[export_columns].copy()
    return {
        "stats": stats,
        "full": full,
        "excluded": excluded,
        "log_rows": logs,
        "codebook": build_codebook(spec),
        "spec": spec,
        "dk_counts": dk_counts,
        "both_none": both_none,
    }


def _kano_matrix():
    symbols = ["L", "M", "N", "W", "D"]
    rows = []
    for functional in symbols:
        row = {"있을 때\\없을 때": functional}
        for dysfunctional in symbols:
            row[dysfunctional] = KANO_TABLE[(functional, dysfunctional)]
        rows.append(row)
    return pd.DataFrame(rows)


def _kano_legend():
    return pd.DataFrame([
        {"구분": "보기", "기호": "L", "뜻": "마음에 든다"},
        {"구분": "보기", "기호": "M", "뜻": "당연히 있어야 한다"},
        {"구분": "보기", "기호": "N", "뜻": "상관없다"},
        {"구분": "보기", "기호": "W", "뜻": "참을 수 있다"},
        {"구분": "보기", "기호": "D", "뜻": "마음에 들지 않는다"},
        {"구분": "분류", "기호": "A", "뜻": "매력적"},
        {"구분": "분류", "기호": "O", "뜻": "일원적"},
        {"구분": "분류", "기호": "M", "뜻": "당연적"},
        {"구분": "분류", "기호": "I", "뜻": "무관심"},
        {"구분": "분류", "기호": "R", "뜻": "역방향"},
        {"구분": "분류", "기호": "Q", "뜻": "모순"},
    ])


def _plain(frame):
    out = frame.copy()
    for name in out.columns:
        if isinstance(out[name].dtype, pd.CategoricalDtype):
            out[name] = out[name].astype("object")
    return out


def _excel_col(index):
    letters = ""
    number = index
    while number:
        number, rem = divmod(number - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def _raw_letters(spec):
    headers = list(pd.read_excel(
        config.survey_xlsx(), sheet_name="설문지 응답 시트1", nrows=0
    ).columns)
    mapping = column_map(spec)
    letters = {}
    for index, header in enumerate(headers, start=1):
        variable = mapping.get(header)
        if variable is None:
            print("원자료 열의 변수명 없음:", header)
            raise SystemExit(1)
        letters[variable] = _excel_col(index)
    return letters


def _item_code(variable):
    if variable.endswith("_text"):
        return ""
    if variable.startswith("priority_") and variable not in {"priority_n", "priority_none", "priority_items"}:
        return variable.split("_", 1)[1]
    head = variable.split("_", 1)[0]
    if len(head) == 2 and head[0] in "GEPTK" and head[1].isdigit():
        return head
    return ""


def _domain(variable):
    if variable in {"respondent_id", "data_type"}:
        return "관리"
    if variable.endswith("_I"):
        return "중요도"
    if variable.endswith("_S"):
        return "만족도"
    if variable.endswith("_G"):
        return "격차"
    if variable.endswith(("_F", "_D", "_cat")):
        return "기능 반응(Kano)"
    if variable in {"O1", "O2", "O3"}:
        return "종합 평가"
    if variable.startswith("priority_"):
        return "우선 개선"
    if variable.endswith("_text") or variable in {
        "question", "status", "text_raw", "text_clean", "tokens", "n_tokens", "tokens_sl",
    }:
        return "서술형"
    return "응답자·이용 특성"


_LONG_META = {
    "question": ("서술형 문항", "문자", "T1 / T2 / T3", "빈칸 없음", "어느 자유 의견 문항인지", "문항별로 나누어 셈"),
    "status": ("서술형 상태", "문자", "valid / blank / none", "빈칸 없음", "빈칸·없음·유효 응답을 나눈 표시", "유효 응답만 TF에 넣음"),
    "text_raw": ("서술형 원문", "텍스트", "자유 기술. 빈칸은 빈칸", "선택. 미동의 행은 빈칸", "T1·T2·T3 원문", "원문 예시와 점수를 함께 읽기"),
    "text_clean": ("정리한 문장", "텍스트", "표기와 복합어를 맞춘 문장", "blank·none이면 빈칸", "원문에 표기 통일·복합어 사전을 적용한 문장", "토큰을 만들 입력"),
    "tokens": ("명사 토큰", "텍스트", "공백으로 이은 명사", "blank·none·불용어 제거 후면 빈칸", "Kiwi 명사. 불용어는 뺌", "TF와 언급률"),
    "n_tokens": ("토큰 수", "정수", "0 이상", "빈칸 없음", "tokens의 단어 수", "1,000단어당 빈도의 분모"),
    "tokens_sl": ("영문 토큰", "텍스트", "소문자 영문 토큰", "없으면 빈칸. 분석 본문에는 넣지 않음", "영문 SL 표기", "영문 표기 확인용"),
}


def _source(variable, letters):
    if variable in _LONG_META:
        return "전처리 생성(text_clean.py)"
    if variable in letters:
        return f"03 설문지 응답 시트1!{letters[variable]}"
    return "전처리 생성(survey_clean.py)"


def _dictionary_fields(variable, codebook, short_names):
    code = _item_code(variable)
    row = codebook.get(variable)
    if row is None:
        if variable not in _LONG_META:
            return None
        label, kind, values, missing, question, link = _LONG_META[variable]
        return label, kind, values, missing, question, link
    label = short_names[code] if code in short_names else str(row["원래 문항(전체 제목)"])
    return (
        label,
        str(row["유형"]),
        str(row["값/범위"]),
        str(row["빈칸 기준"]),
        str(row["원래 문항(전체 제목)"]),
        str(row["분석 연결"]),
    )


def build_sheet_dictionary(spec, frames):
    """통계분석용·TF분석용·Kano용·TF분석용_토큰의 모든 열을 한 행씩 적는다."""
    codebook = {row["변수명"]: row for _, row in build_codebook(spec).iterrows()}
    short_path = config.ROOT / "04_분석" / "item_short_names.csv"
    short_table = pd.read_csv(short_path)
    short_names = dict(zip(short_table["항목"], short_table["짧은이름"]))
    letters = _raw_letters(spec)
    rows = []
    missing = []
    for sheet, frame in frames:
        for variable in frame.columns:
            fields = _dictionary_fields(variable, codebook, short_names)
            if fields is None:
                missing.append(f"{sheet}.{variable}")
                continue
            label, kind, values, missing_rule, question, link = fields
            rows.append({
                "sheet": sheet,
                "variable": variable,
                "label_ko": label,
                "type": kind,
                "values_or_rule": values,
                "missing_rule": missing_rule,
                "source": _source(variable, letters),
                "question_or_definition": question,
                "domain": _domain(variable),
                "analysis_link": link,
            })
    dictionary = pd.DataFrame(rows, columns=[
        "sheet", "variable", "label_ko", "type", "values_or_rule", "missing_rule",
        "source", "question_or_definition", "domain", "analysis_link",
    ])
    return dictionary, missing


def _wide_text(stats, tf):
    base = stats[["respondent_id", "data_type", "role", "career", "team_size"]].copy()
    for question, column in (("T1", "T1_text"), ("T2", "T2_text"), ("T3", "T3_text")):
        part = tf.loc[tf["question"] == question, ["respondent_id", "text_raw"]].copy()
        if part["respondent_id"].duplicated().any() or len(part) != len(base):
            print("서술형 넓은 표의 행이 맞지 않습니다:", question, len(part))
            raise SystemExit(1)
        part = part.rename(columns={"text_raw": column})
        base = base.merge(part, on="respondent_id", how="left")
        base[column] = base[column].where(base[column].notna(), "")
    if len(base) != 300:
        print("TF분석용 행 수가 300이 아닙니다:", len(base))
        raise SystemExit(1)
    return base


def _kept_made_on(path):
    if not path.exists():
        return datetime.now().date().isoformat()
    current = pd.read_excel(path, sheet_name="안내")
    matched = current.loc[current["항목"] == "만든 날짜", "내용"]
    if matched.empty:
        return datetime.now().date().isoformat()
    value = matched.iloc[0]
    if hasattr(value, "isoformat"):
        return value.date().isoformat() if hasattr(value, "date") else value.isoformat()
    return str(value)


def write_outputs(survey, texts):
    """xlsx와 csv를 저장한다. 데이터 시트는 1행부터 머리글이다."""
    spec = survey["spec"]
    out_dir = config.processed_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    stats = _plain(survey["stats"])
    logs = list(survey["log_rows"]) + list(texts["log_rows"])
    logs.append(_log(
        "예비 입력", len(stats), len(stats), 0, "",
        "실제 응답 시트의 2026-12-03 01:26 응답 1건은 조사자 본인의 예비 입력(v2 폼)이며 분석 대상이 아님",
    ))
    log_frame = pd.DataFrame(logs, columns=["단계", "처리 전 행 수", "처리 후 행 수", "뺀 수", "사유", "비고"])

    xlsx_path = out_dir / "04_전처리결과.xlsx"
    made_on = _kept_made_on(xlsx_path)
    guide = pd.DataFrame([
        ["표시", "교육용 합성데이터 — 실제 응답 아님"],
        ["원본 파일", "03_데이터/raw/03_설문응답_더미데이터.xlsx (설문지 응답 시트1)"],
        ["만든 날짜", made_on],
        ["스크립트", "survey_clean.py, text_clean.py, check_preprocess.py, 04_전처리.ipynb"],
        ["설문 공개 시각", config.SURVEY_OPEN.strftime("%Y-%m-%d %H:%M")],
        ["통계분석용 행 수", len(stats)],
        ["제외 행 수", len(survey["excluded"])],
        ["Kiwi 버전", texts["kiwi_version"]],
        ["기사", texts["articles_status"]],
        ["data_type", "synthetic = 교육용 합성데이터"],
        ["시트", "쓰임"],
        ["통계분석용", "숫자 분석에 쓰는 표. 서술형 원문은 넣지 않음"],
        ["TF분석용", "응답자 한 행에 서술형 원문 3칸"],
        ["변수사전", "통계분석용·TF분석용·Kano용·TF분석용_토큰의 열 설명"],
        ["Kano용", "기능 반응과 Kano 분류. 1행이 머리글"],
        ["Kano 평가표", "있을 때·없을 때 평가표와 기호 설명"],
        ["TF분석용_토큰", "응답자×문항의 긴 표. 원문·정리 문장·토큰"],
        ["처리 기록", "전처리 단계와 뺀 행"],
        ["안내", "이 파일의 표시와 시트 목록"],
    ], columns=["항목", "내용"])

    wide = _wide_text(stats, texts["tf"])
    kano_cols = ["respondent_id", "role", "career", "team_size"]
    for code in kano_codes(spec):
        kano_cols += [f"{code}_F", f"{code}_D", f"{code}_cat"]
    kano_data = stats[kano_cols]
    dictionary, missing_variables = build_sheet_dictionary(spec, [
        ("통계분석용", stats),
        ("TF분석용", wide),
        ("Kano용", kano_data),
        ("TF분석용_토큰", texts["tf"]),
    ])
    print("변수사전", len(dictionary), "행", dictionary.groupby("sheet").size().to_dict())
    print("변수명이 빠진 열", missing_variables if missing_variables else "없음")
    matrix = _kano_matrix()
    legend = _kano_legend()
    title = pd.DataFrame([[
        "교육용 합성데이터 — 실제 응답 아님. "
        "위 표는 Kano 평가표(행=있을 때, 열=없을 때)이다."
    ]])

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        stats.to_excel(writer, sheet_name="통계분석용", index=False)
        wide.to_excel(writer, sheet_name="TF분석용", index=False)
        dictionary.to_excel(writer, sheet_name="변수사전", index=False)
        kano_data.to_excel(writer, sheet_name="Kano용", index=False)
        title.to_excel(writer, sheet_name="Kano 평가표", index=False, header=False)
        matrix_row = len(title) + 1
        matrix.to_excel(writer, sheet_name="Kano 평가표", index=False, startrow=matrix_row)
        legend_row = matrix_row + len(matrix) + 2
        legend.to_excel(writer, sheet_name="Kano 평가표", index=False, startrow=legend_row)
        texts["tf"].to_excel(writer, sheet_name="TF분석용_토큰", index=False)
        log_frame.to_excel(writer, sheet_name="처리 기록", index=False)
        guide.to_excel(writer, sheet_name="안내", index=False)

    _write_csv(stats, out_dir / "survey_clean.csv")
    _write_csv(survey["excluded"], out_dir / "excluded_rows.csv")
    _write_csv(texts["postings"], out_dir / "corpus_postings_tokens.csv")
    _write_csv(texts["single_chars"], out_dir / "review_single_char_tokens.csv")
    if texts["articles"] is not None:
        _write_csv(texts["articles"], out_dir / "corpus_articles_counts.csv")
    if texts["removed_lines"] is not None:
        _write_csv(texts["removed_lines"], out_dir / "review_removed_lines.csv")
    return xlsx_path


def _write_csv(frame, path):
    frame.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")


def run_pipeline():
    from text_clean import build_texts

    survey = build_survey()
    texts = build_texts(survey["full"])
    path = write_outputs(survey, texts)
    print(f"저장: {path}")
    print(f"분석 행 {len(survey['stats'])}, 제외 {len(survey['excluded'])}")
    print("기사:", texts["articles_status"])
    for item in texts["short_articles"]:
        print("300자 미만 기사:", item)
    return survey, texts


if __name__ == "__main__":
    run_pipeline()
