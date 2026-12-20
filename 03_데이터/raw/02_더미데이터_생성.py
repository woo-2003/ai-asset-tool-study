"""설문 응답 더미데이터(교육용 합성데이터) 생성.

구글 설문 응답 시트와 같은 열 구조로 만든다. 값은 아래 '심어 둔 가정'에 따라
난수로 만들며, 실제 사람의 응답이 아니다.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# spec.py는 02_설문/에 있다. raw는 읽기 전용이지만 이 생성 스크립트만 경로를 고친다.
_SCRIPT_DIR = Path(__file__).resolve().parent
_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "02_설문"))

import spec as S

SEED = 20261124
N_VALID = 300
rng = None  # make_dataset가 호출될 때 시드를 넣는다

# 모집 경로는 점수와 무관하다. 보기 순서는 spec.BASIC의 recruit_channel과 같다.
RECRUIT_P = {
    "학생·취업 준비 중": [0.40, 0.15, 0.25, 0.02, 0.13, 0.05],
    "현업 3년 이하": [0.08, 0.30, 0.20, 0.22, 0.15, 0.05],
    "현업 3년 초과": [0.03, 0.30, 0.12, 0.35, 0.15, 0.05],
}
RECRUIT_HEADS = ["수업·학과·동아리", "개발자 커뮤니티", "AI 생성 도구 커뮤니티", "회사·팀", "지인 소개", "기타"]


# ---------------------------------------------------------------- 1. 심어 둔 가정
# 항목별 기준 중요도, 기준 만족도 (1~5점 척도의 평균에 가까운 값)
BASE = {
    "G1": (4.3, 3.0), "G2": (4.0, 3.4), "G3": (3.8, 3.1), "G4": (3.9, 3.3),
    "E1": (4.4, 2.6), "E2": (4.0, 2.9), "E3": (4.1, 3.6), "E4": (3.9, 3.2),
    "P1": (4.2, 2.8), "P2": (3.4, 3.0), "P3": (3.4, 3.4), "P4": (3.9, 2.9),
    "T1": (3.6, 2.8), "T2": (4.5, 3.0), "T3": (4.0, 3.4), "T4": (3.2, 2.9),
}
DK_RATE = {k: 0.04 for k in BASE}          # 만족도 '판단 어려움' 비율
DK_RATE.update({"P2": 0.10, "T4": 0.08, "P3": 0.07})

GROUPS = {
    "role": ([0.40, 0.30, 0.30]),
    "career": ([0.47, 0.33, 0.20]),
    "tool_type": ([0.50, 0.30, 0.20]),
    "asset_type": ([0.35, 0.20, 0.25, 0.20]),
    "age_band": None,  # 경력에 따라 정함
}

KANO_TRUE = {  # 기능별 진짜 범주 비율: A 매력, O 일원, M 당연, I 무관심
    "K1": {"A": .25, "O": .45, "M": .15, "I": .15},
    "K2": {"A": .10, "O": .30, "M": .40, "I": .20},
    "K3": {"A": .40, "O": .20, "M": .10, "I": .30},
    "K4": {"A": .25, "O": .15, "M": .15, "I": .45},
}


def clip_round(x, lo=1, hi=5):
    return np.clip(np.rint(x), lo, hi).astype(int)


# ---------------------------------------------------------------- 2. 응답자 배경
def pick(opts, p, n):
    return rng.choice(opts, size=n, p=p)



def kr_time(t):
    ampm = "오전" if t.hour < 12 else "오후"
    h = t.hour % 12 or 12
    return f"{t.year}. {t.month}. {t.day} {ampm} {h}:{t.minute:02d}:{t.second:02d}"


def make_dataset(seed, n, inject_problems=True):
    """교육용 합성데이터 설문 응답을 만든다.

    seed는 난수 시드, n은 정상 응답 수다. inject_problems가 참이면
    전처리 연습용 문제 행을 뒤에 붙인다. 문제 유형은
    반환 표의 attrs["problem_flags"]에 행 순서로 들어 있다.
    """
    global rng
    rng = np.random.default_rng(seed)

    role_opts = S.BASIC[1][3]
    career_opts = S.BASIC[2][3]
    team_opts = S.BASIC[3][3]
    tool_opts = S.BASIC[4][3]
    asset_opts = S.BASIC[5][3]
    age_opts = S.BASIC[0][3]

    role = pick(role_opts, GROUPS["role"], n)
    career = pick(career_opts, GROUPS["career"], n)
    team = np.empty(n, dtype=object)
    age = np.empty(n, dtype=object)
    for i in range(n):
        if career[i] == career_opts[0]:
            team[i] = pick(team_opts, [0.45, 0.45, 0.10], 1)[0]
            age[i] = pick(age_opts, [0.75, 0.25, 0.0, 0.0], 1)[0]
        elif career[i] == career_opts[1]:
            team[i] = pick(team_opts, [0.20, 0.45, 0.35], 1)[0]
            age[i] = pick(age_opts, [0.25, 0.60, 0.15, 0.0], 1)[0]
        else:
            team[i] = pick(team_opts, [0.10, 0.35, 0.55], 1)[0]
            age[i] = pick(age_opts, [0.0, 0.30, 0.45, 0.25], 1)[0]
    tool = pick(tool_opts, GROUPS["tool_type"], n)
    asset = np.empty(n, dtype=object)
    for i in range(n):
        p = [0.50, 0.25, 0.10, 0.15] if role[i] == role_opts[0] else [0.25, 0.20, 0.35, 0.20]
        asset[i] = pick(asset_opts, p, 1)[0]
    is3d = asset == asset_opts[2]
    is_art = role == role_opts[0]
    senior = career == career_opts[2]

    # ---------------------------------------------------------------- 3. 중요도·만족도
    a_i = rng.normal(0, 0.35, n)   # 사람마다 높게/낮게 답하는 성향 (중요도)
    b_i = rng.normal(0, 0.35, n)   # (만족도)
    imp, sat = {}, {}
    for code, (mi, ms) in BASE.items():
        di = np.zeros(n)
        ds = np.zeros(n)
        if code == "G2":
            di += 0.5 * is_art                                   # 아트는 비교 기능을 더 중요하게
        if code == "P2":
            di += 0.8 * is3d                                     # 3D 제작자는 3D 미리보기를 더 중요하게
        if code == "T2":
            di += 0.4 * senior
            ds -= 0.2 * senior                                   # 경력 3년 초과는 통제 요구가 큼
        if code == "T4":
            di += np.where(team == team_opts[1], 0.4, 0) + np.where(team == team_opts[2], 0.9, 0)
        if code == "E1":
            ds += np.where(tool == tool_opts[2], 0.5, 0) + np.where(tool == tool_opts[1], -0.3, 0)
        # P4: 학생·현업 차이 없음 (검증용), P3: 격차 없음 (검증용)
        imp[code] = clip_round(mi + di + a_i + rng.normal(0, 0.75, n))
        sat[code] = clip_round(ms + ds + b_i + rng.normal(0, 0.80, n))

    sat_obs = {}
    for code in BASE:
        s = sat[code].astype(object)
        dk = rng.random(n) < DK_RATE[code]
        s[dk] = "판단 어려움"
        sat_obs[code] = s

    # ---------------------------------------------------------------- 4. 행동 문항
    e1s = sat["E1"].astype(float)
    e2s = sat["E2"].astype(float)
    use_count = np.clip(np.rint(np.exp(rng.normal(np.log(12), 0.7, n))), 3, 300).astype(int)
    mu_att = np.exp(1.8 - 0.2 * (e1s - 3))
    gen_attempts = np.clip(rng.negative_binomial(3, 3 / (3 + mu_att)) + 1, 1, 200)
    log_adopt = 3.2 - 0.25 * (e1s - 3) - 0.15 * (e2s - 3) + 0.4 * is3d + rng.normal(0, 0.6, n)
    adopt_min = np.clip(np.rint(np.exp(log_adopt)), 1, 1440).astype(int)
    p_edit = 1 / (1 + np.exp(-(0.3 - 0.5 * (e1s - 3) + rng.normal(0, 0.8, n))))
    post_opts = S.BASIC[9][3]
    post_edit = np.where(p_edit > .75, post_opts[0], np.where(p_edit > .5, post_opts[1],
                         np.where(p_edit > .25, post_opts[2], post_opts[3])))

    # ---------------------------------------------------------------- 5. Kano
    F_LIKE, F_MUST, F_NEU, F_LIVE, F_DIS = S.KANO_COLS
    MID = [F_MUST, F_NEU, F_LIVE]


    def kano_pair(cat):
        if cat == "A":
            return F_LIKE, rng.choice(MID)
        if cat == "O":
            return F_LIKE, F_DIS
        if cat == "M":
            return rng.choice(MID), F_DIS
        if cat == "I":
            return rng.choice(MID), rng.choice(MID)
        # 모순 응답
        return F_LIKE, F_LIKE


    kano_f, kano_d, kano_true = {}, {}, {}
    for k, probs in KANO_TRUE.items():
        fs, ds, cs = [], [], []
        for i in range(n):
            p = dict(probs)
            if k == "K4" and team[i] == team_opts[2]:
                p["O"] += 0.20
                p["I"] -= 0.20
            cat = rng.choice(list(p), p=list(p.values()))
            if rng.random() < 0.03:
                cat = "Q"
            f, d = kano_pair(cat)
            fs.append(f)
            ds.append(d)
            cs.append(cat)
        kano_f[k], kano_d[k], kano_true[k] = fs, ds, cs

    # ---------------------------------------------------------------- 6. 종합 문항
    gap = {c: imp[c] - sat[c] for c in BASE}
    mean_sat = np.mean([sat[c] for c in BASE], axis=0)
    o1 = clip_round(mean_sat + 0.2 + rng.normal(0, 0.6, n))
    o2 = clip_round(3.9 + 0.3 * (o1 - 3) + rng.normal(0, 0.7, n))
    o3 = clip_round(3.2 + 0.30 * gap["E1"] + 0.20 * gap["E2"] + 0.10 * gap["T4"] + rng.normal(0, 0.8, n))

    labels = {c: S.row_label(c, t) for c, t in S.ALL_ITEMS}
    codes = list(BASE)
    priority = []
    for i in range(n):
        if rng.random() < 0.05:
            priority.append("특별히 없음")
            continue
        score = np.array([gap[c][i] for c in codes], dtype=float) + rng.gumbel(0, 0.7, len(codes))
        k = rng.choice([1, 2, 3], p=[0.15, 0.30, 0.55])
        top = [codes[j] for j in np.argsort(-score)[:k]]
        top.sort(key=codes.index)                    # 구글 시트는 보기 순서대로 적는다
        priority.append(", ".join(labels[c] for c in top))

    # ---------------------------------------------------------------- 7. 선택 문항과 자유 의견
    COMPLAIN = {
        "G1": ["캐릭터 시트를 여러 장 뽑았는데 장마다 화풍이 달라져서 하나로 맞추느라 오래 걸렸어요.",
               "같은 몬스터를 다른 각도로 만들면 색감이랑 선 굵기가 계속 바뀌었습니다."],
        "G2": ["결과가 여러 장 나와도 하나씩 넘겨 봐야 해서 어떤 게 나았는지 비교하기 어려웠어요.",
               "이전 결과와 지금 결과를 나란히 볼 수 없어서 캡처해서 비교했습니다."],
        "G3": ["스케치를 넣어도 구도가 거의 반영되지 않아서 원하는 포즈가 안 나왔어요.",
               "참고 이미지를 넣으면 너무 비슷해지거나 아예 무시돼서 조절이 어려웠습니다."],
        "G4": ["한 번 생성하는 데 시간이 오래 걸려서 여러 번 시도하기가 부담스러웠어요.",
               "마감 직전에 대기열이 길어져서 결과를 기다리다 시간이 다 갔습니다."],
        "E1": ["손 모양 하나만 이상한데 전체를 다시 만들어야 해서 마음에 들던 얼굴까지 바뀌었어요.",
               "무기 부분만 고치고 싶었는데 부분 수정이 안 돼서 포토샵으로 옮겨 직접 그렸습니다.",
               "결과의 90%는 괜찮은데 작은 부분 때문에 계속 처음부터 다시 생성했어요."],
        "E2": ["생성된 이미지를 조금만 옮기거나 크기를 바꾸려 해도 다른 툴로 옮겨야 했어요.",
               "도구 안에서 바로 지우거나 잘라낼 수 없어서 작업 흐름이 자주 끊겼습니다."],
        "E3": ["실수로 덮어쓴 결과를 되돌릴 수 없어서 다시 생성해야 했어요."],
        "E4": ["수정한 결과가 어떻게 보일지 바로 확인이 안 돼서 여러 번 내보내 봐야 했습니다."],
        "P1": ["만든 이미지를 엔진에 넣으려면 크기랑 형식을 따로 바꿔야 해서 번거로웠어요.",
               "투명 배경이나 스프라이트 시트로 바로 뽑을 수 없어서 후처리가 많았습니다."],
        "P2": ["텍스처를 만들었는데 실제 모델에 입혔을 때 어떻게 보일지 미리 알 수 없었어요.",
               "게임 화면에 넣어 보기 전까지는 크기감이 맞는지 판단이 안 됐습니다."],
        "P3": ["어떤 설정으로 만들었는지 기록이 안 남아서 비슷한 결과를 다시 만들 수 없었어요."],
        "P4": ["팀 프로젝트에 써도 되는지 저작권 문제가 걱정돼서 결국 못 쓴 결과가 있었습니다.",
               "어떤 데이터로 학습된 모델인지 몰라서 출처를 설명하기 어려웠어요."],
        "T1": ["같은 문장을 넣어도 결과가 왜 이렇게 다르게 나오는지 알 수 없었어요."],
        "T2": ["AI가 알아서 고쳐 버려서 내가 원하지 않은 부분까지 바뀐 적이 있습니다.",
               "제안된 수정을 하나씩 받아들이거나 거절할 수 없어서 통째로 되돌렸어요."],
        "T3": ["회사 자료를 외부 서비스에 올려도 되는지 확실하지 않아서 망설였습니다."],
        "T4": ["팀원에게 결과를 보여 주려면 캡처해서 메신저로 보내야 했고 의견이 여기저기 흩어졌어요.",
               "어느 부분을 고쳐 달라는 건지 말로 설명하기가 어려웠습니다."],
    }
    WISH = {
        "G1": ["화풍을 한 번 정해 두면 이후 결과에 계속 적용되면 좋겠어요."],
        "G2": ["결과를 한 화면에 나란히 놓고 고를 수 있으면 비교 시간이 줄 것 같아요."],
        "G3": ["스케치 반영 정도를 슬라이더로 조절할 수 있으면 좋겠습니다."],
        "G4": ["미리보기를 먼저 빠르게 보여 주고 고화질은 나중에 만들어 주면 좋겠어요."],
        "E1": ["브러시로 칠한 부분만 다시 생성하면 마음에 드는 부분은 지킬 수 있을 것 같아요.",
               "영역을 골라서 그 부분만 바꾸는 기능이 있으면 생성 횟수가 확 줄 것 같습니다."],
        "E2": ["도구 안에서 바로 옮기고 크기를 바꾸고 지울 수 있으면 다른 툴로 갈 일이 줄어요."],
        "E3": ["작업 기록이 남아서 언제든 이전 단계로 돌아갈 수 있으면 좋겠습니다."],
        "E4": ["고치는 즉시 결과가 화면에 보이면 좋겠어요."],
        "P1": ["엔진에 맞는 크기와 형식으로 바로 내보내기가 되면 후처리 시간이 줄 것 같아요."],
        "P2": ["3D 모델이나 게임 화면에 바로 얹어 보는 미리보기가 있으면 좋겠습니다."],
        "P3": ["만든 설정이 자동으로 기록되면 나중에 같은 스타일로 다시 만들기 쉬울 것 같아요."],
        "P4": ["결과마다 사용 가능 범위와 출처를 표시해 주면 안심하고 쓸 수 있을 것 같습니다."],
        "T1": ["결과가 나온 이유를 간단히라도 설명해 주면 다음 시도를 정하기 쉬울 것 같아요."],
        "T2": ["AI가 바꾼 부분을 표시하고 내가 승인할 때만 반영되면 좋겠습니다."],
        "T3": ["자료가 외부로 나가지 않는다는 게 분명히 보장되면 좋겠어요."],
        "T4": ["결과 위 원하는 위치에 바로 코멘트를 남길 수 있으면 피드백이 빨라질 것 같아요."],
    }
    KEEP = ["여러 가지 아이디어를 짧은 시간에 볼 수 있는 점은 꼭 유지됐으면 좋겠어요.",
            "초안을 빠르게 만들어 주는 속도가 가장 만족스러웠습니다.",
            "참고 이미지를 넣어 분위기를 잡는 기능이 편했어요.",
            "브라우저에서 바로 쓸 수 있어서 설치 없이 시작할 수 있는 점이 좋았습니다.",
            "배경처럼 반복 작업이 많은 에셋을 빨리 만들 수 있었어요.",
            "생성 결과를 저장해 두고 나중에 다시 볼 수 있는 점이 좋았습니다.",
            "색 조합 아이디어를 얻는 데 도움이 많이 됐어요.",
            "작업 초반 콘셉트를 팀원과 맞출 때 유용했습니다."]
    GENERIC_COMPLAIN = ["결과가 마음에 들 때까지 너무 여러 번 생성해야 했어요.",
                        "생성 결과를 실제 작업에 바로 쓰기 어려웠습니다."]
    VARIANTS = [("캐릭터", "케릭터"), ("참고 이미지", "레퍼런스"), ("포토샵", "포샵"), ("텍스처", "텍스쳐")]


    def write_text(bank, top_code, generic):
        r = rng.random()
        if r < 0.12:
            return ""
        if r < 0.17:
            return "없음"
        if rng.random() < 0.6 and top_code in bank:
            s = rng.choice(bank[top_code])
        else:
            s = rng.choice(generic)
        if rng.random() < 0.10:  # 표기 흔들림 (전처리 연습용)
            a, b = VARIANTS[rng.integers(len(VARIANTS))]
            s = s.replace(a, b)
        return s


    opt_yes = rng.random(n) < 0.85
    gender = pick(S.GENDER_OPTS, [0.42, 0.50, 0.02, 0.06], n)
    all_wish = [s for v in WISH.values() for s in v]
    all_complain = [s for v in COMPLAIN.values() for s in v] + GENERIC_COMPLAIN
    t1, t2, t3 = [], [], []
    for i in range(n):
        gi = {c: gap[c][i] for c in codes}
        top = max(gi, key=gi.get)
        t1.append(write_text(COMPLAIN, top, all_complain))
        t2.append(write_text(WISH, top, all_wish))
        t3.append(write_text({}, None, KEEP))

    # ---------------------------------------------------------------- 8. 응답 시트 형태로 조립
    basic_cols = [question for _code, question, _kind, _opts in S.BASIC]
    COLS = ["타임스탬프", S.Q_CONSENT, S.Q_ELIG] + basic_cols
    grid_cols = []
    for _, name, items in S.AREAS:
        for c, t in items:
            grid_cols.append((f"{S.imp_title(name)} [{S.row_label(c, t)}]", "I", c))
        for c, t in items:
            grid_cols.append((f"{S.sat_title(name)} [{S.row_label(c, t)}]", "S", c))
    kano_cols = [(f"{S.Q_KANO_F} [{S.row_label(k, t)}]", "F", k) for k, t in S.KANO_FEATURES] + \
                [(f"{S.Q_KANO_D} [{S.row_label(k, t)}]", "D", k) for k, t in S.KANO_FEATURES]
    COLS += [c for c, _, _ in grid_cols] + [c for c, _, _ in kano_cols]
    COLS += [S.Q_O1, S.Q_O2, S.Q_O3, S.Q_PRIORITY, S.Q_OPT_CONSENT, S.Q_GENDER, S.Q_T1, S.Q_T2, S.Q_T3]

    start = datetime(2026, 11, 28, 9, 0, 0)
    rows = []
    for i in range(n):
        r = {c: "" for c in COLS}
        r["_t"] = start + timedelta(seconds=float(rng.uniform(0, 8 * 24 * 3600)))
        r[S.Q_CONSENT] = S.CONSENT_YES
        r[S.Q_ELIG] = S.ELIG_YES
        vals = [age[i], role[i], career[i], team[i], tool[i], asset[i],
                S.band_label("use_count", int(use_count[i])),
                S.band_label("gen_attempts", int(gen_attempts[i])),
                S.band_label("adopt_min", int(adopt_min[i])),
                post_edit[i]]
        for (_, q, _, _), v in zip(S.BASIC, vals):
            r[q] = v
        for col, kind, c in grid_cols:
            r[col] = int(imp[c][i]) if kind == "I" else sat_obs[c][i]
        for col, kind, k in kano_cols:
            r[col] = kano_f[k][i] if kind == "F" else kano_d[k][i]
        r[S.Q_O1] = S.O1_OPTS[o1[i] - 1]
        r[S.Q_O2] = S.INTENT_OPTS[o2[i] - 1]
        r[S.Q_O3] = S.INTENT_OPTS[o3[i] - 1]
        r[S.Q_PRIORITY] = priority[i]
        r[S.Q_OPT_CONSENT] = S.OPT_YES if opt_yes[i] else S.OPT_NO
        if opt_yes[i]:
            r[S.Q_GENDER] = gender[i] if rng.random() > 0.03 else ""
            r[S.Q_T1], r[S.Q_T2], r[S.Q_T3] = t1[i], t2[i], t3[i]
        rows.append(r)

    if inject_problems:
        # ---------------------------------------------------------------- 9. 전처리 연습용 문제 행 넣기
        injected = []
        for j in range(3):          # 설문 공개 전 테스트 응답
            r = dict(rows[j])
            r["_t"] = datetime(2026, 11, 27, 22, 10 + j * 3, 0)
            r[S.Q_T1] = "테스트"
            r[S.Q_OPT_CONSENT] = S.OPT_YES
            r["_flag"] = "테스트 응답"
            rows.append(r)
        injected.append(("테스트 응답", 3, "공개 전 시각, 자유 의견 '테스트'"))
        for j in rng.choice(n, 4, replace=False):   # 같은 사람이 두 번 제출
            r = dict(rows[j])
            r["_t"] = rows[j]["_t"] + timedelta(minutes=float(rng.uniform(1, 4)))
            r["_flag"] = "중복 제출"
            r["_src"] = int(j)
            rows.append(r)
        injected.append(("중복 제출", 4, "배경·점수가 모두 같은 행이 5분 안에 다시 제출됨"))
        for j in range(3):          # 동의하지 않음
            r = {c: "" for c in COLS}
            r["_t"] = start + timedelta(hours=float(rng.uniform(0, 190)))
            r[S.Q_CONSENT] = S.CONSENT_NO
            r["_flag"] = "동의 안 함"
            rows.append(r)
        injected.append(("동의 안 함", 3, "동의 문항 외에는 빈칸"))
        for j in range(5):          # 참여 조건 미충족
            r = {c: "" for c in COLS}
            r["_t"] = start + timedelta(hours=float(rng.uniform(0, 190)))
            r[S.Q_CONSENT] = S.CONSENT_YES
            r[S.Q_ELIG] = S.ELIG_NO
            r["_flag"] = "조건 미충족"
            rows.append(r)
        injected.append(("조건 미충족", 5, "참여 조건에서 '아니요' 후 바로 제출"))

    # 기존 rng 호출이 모두 끝난 뒤. 모집 경로만 별도 생성기를 쓴다.
    recruit_item = next(item for item in S.BASIC if item[0] == "recruit_channel")
    recruit_q, recruit_opts = recruit_item[1], list(recruit_item[3])
    career_q = next(item[1] for item in S.BASIC if item[0] == "career")
    if list(RECRUIT_P) != list(S.BASIC[2][3]) or any(len(p) != len(recruit_opts) or abs(sum(p) - 1) > 1e-9 for p in RECRUIT_P.values()):
        raise SystemExit("모집 경로 확률표가 경력 보기·합계 1과 맞지 않습니다.")
    rng_recruit = np.random.default_rng(seed + 1)
    for i in range(n):
        rows[i][recruit_q] = str(rng_recruit.choice(recruit_opts, p=RECRUIT_P[rows[i][career_q]]))
    for extra in rows[n:]:
        flag = extra.get("_flag", "")
        if flag == "테스트 응답":
            extra[recruit_q] = "기타"
        elif flag == "중복 제출":
            extra[recruit_q] = rows[extra["_src"]][recruit_q]
        else:
            extra[recruit_q] = ""

    rows.sort(key=lambda r: r["_t"])


    df = pd.DataFrame([{**{c: r[c] for c in COLS}, "타임스탬프": kr_time(r["_t"])} for r in rows], columns=COLS)
    for c in [q for _, q, t, _ in S.BASIC if t == "number"] + [c for c, k, _ in grid_cols if k == "I"]:
        df[c] = pd.to_numeric(df[c].replace("", None)).astype("Int64")
    flags = pd.Series([r.get("_flag", "") for r in rows])

    df.attrs["problem_flags"] = flags.tolist()
    return df


def _excel_col(index):
    letters = ""
    number = index
    while number:
        number, rem = divmod(number - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def _variable_names(headers):
    sys.path.insert(0, str(_ROOT / "03_데이터" / "scripts"))
    from survey_clean import column_map

    mapping = column_map(S)
    names = []
    for header in headers:
        if header not in mapping:
            print("변수명 없음:", header)
            raise SystemExit(1)
        names.append(mapping[header])
    return names


_VALUE_RULES = {
    "타임스탬프": (
        "가상 응답 시각. 날짜·시간으로 읽음. 설문 공개 시각 전 응답은 테스트 응답",
        "테스트 응답·중복 제출(같은 답이 5분 안에 다시 제출) 찾기. 실제 조사 일정이 아님",
    ),
    "동의": ("동의합니다=1, 동의하지 않습니다=0 (모의 값)", "0이면 분석에서 제외"),
    "참여 조건": ("예=1, 아니요=0", "0이면 분석에서 제외"),
    "연령대": ("4구간 범주 그대로", "응답자 구성"),
    "역할": (
        "3범주. 코드 열 role_code도 만듦",
        "H3(G2 중요도, 아트 대 나머지 Welch t), 역할별 우선 선택률, 역할별 서술형 1,000단어당 빈도, H8 통제 변수",
    ),
    "경력": (
        "3범주. 순서 점수로 계산하지 않음",
        "H4(T2 격차, 3집단 Welch ANOVA), H6(P4 중요도, 학생 대 현업 Welch t), H8 통제 변수",
    ),
    "팀 규모": ("3범주", "H2(T4 중요도, 3집단 Welch ANOVA), 팀 규모별 Kano K4"),
    "도구 형태": ("3범주", "H5(E1 만족도, 3집단 Welch ANOVA)"),
    "만드는 에셋": ("4범주. 3D 여부 열(is_3d)도 만듦", "3D 제작자의 P2 중요도 설명"),
    "사용 횟수": ("5구간 → 1~5 코드. 구간 이름은 보존", "응답자 구성"),
    "생성 횟수": ("5구간 → 1~5 코드", "H7 보조 해석"),
    "작업에 쓰기까지 시간": ("5구간 → 1~5 코드", "H7(E1·E2 만족도와 스피어만 상관)"),
    "다른 툴에서 고치는 정도": ("4단계 → 숫자 코드, 원래 보기 문구도 보존", "H7 보조 해석"),
    "모집 경로": ("6범주", "표본 편향 확인용. 가설 검정에 쓰지 않음"),
    "중요도": ("1~5 숫자", "H1(대응표본 t, 16개 Holm), IPA, 격차(_G)"),
    "만족도": (
        "1~5 숫자. '판단 어려움'은 NA로 두고 3점으로 바꾸지 않음",
        "H1, IPA, H5(E1), H7(E1·E2), 만족도 16문항 상관행렬",
    ),
    "기능 반응": ("5개 보기 → L·M·N·W·D 기호", "Kano 범주(_cat), 만족 계수 CS+·불만 계수 CS−"),
    "전반 만족(O1)": ('"1 매우 불만족"~"5 매우 만족" → 1~5', "응답 분포, 종합 3문항 상관"),
    "계속 쓸 의향(O2)": ("1~5", "종합 3문항 상관"),
    "새 도구 의향(O3)": ("1~5. 같은 소개문을 읽고 답함", "H8 종속변수, 종합 3문항 상관"),
    "먼저 좋아져야 할 항목": (
        "쉼표로 이은 최대 3개 → 항목별 0/1 16열, 선택 수, 특별히 없음. "
        "'특별히 없음'을 다른 항목과 함께 고르면 다른 항목만 인정하고 건수를 기록",
        "선택률(분모 = 이 문항 유효 응답자), 우선순위 규칙 4번",
    ),
    "선택 정보 동의": ("동의=1, 비동의=0", "선택 문항 빈칸의 이유 구분"),
    "성별": ("4범주, 선택", "응답자 구성만. 비교 분석에 쓰지 않음"),
    "서술형": (
        "원문 보존. '없음'·빈칸은 유효 응답과 따로 셈. 표기 통일·불용어·복합어 사전은 03_데이터/dict",
        "TF와 언급률, 역할별 1,000단어당 빈도, 원문 예시와 점수를 함께 읽기",
    ),
}


def _bundle(variable):
    fixed = {
        "timestamp": "타임스탬프",
        "consent": "동의",
        "eligible": "참여 조건",
        "age_band": "연령대",
        "role": "역할",
        "career": "경력",
        "team_size": "팀 규모",
        "tool_type": "도구 형태",
        "asset_type": "만드는 에셋",
        "use_count": "사용 횟수",
        "gen_attempts": "생성 횟수",
        "adopt_min": "작업에 쓰기까지 시간",
        "post_edit": "다른 툴에서 고치는 정도",
        "recruit_channel": "모집 경로",
        "O1": "전반 만족(O1)",
        "O2": "계속 쓸 의향(O2)",
        "O3": "새 도구 의향(O3)",
        "priority_items": "먼저 좋아져야 할 항목",
        "opt_consent": "선택 정보 동의",
        "gender": "성별",
        "T1_text": "서술형",
        "T2_text": "서술형",
        "T3_text": "서술형",
    }
    if variable in fixed:
        return fixed[variable]
    if variable.endswith("_I"):
        return "중요도"
    if variable.endswith("_S"):
        return "만족도"
    if variable.endswith("_F") or variable.endswith("_D"):
        return "기능 반응"
    print("묶음 없음:", variable)
    raise SystemExit(1)


def _option_counts(frame, question, options):
    counts = frame[question].value_counts(dropna=False)
    parts = [f"{option} {int(counts.get(option, 0))}명" for option in options]
    known = sum(int(counts.get(option, 0)) for option in options)
    if known != len(frame):
        parts.append(f"그 밖 {len(frame) - known}명")
    return " / ".join(parts)


def _valid_text_count(series):
    none_values = {"", "없음", "없습니다", "없다", "딱히 없음", "특별히 없음", "x", "-", "."}
    text = series.fillna("").astype(str).str.strip()
    return int((~text.isin(none_values)).sum())


def _codebook_fields(table, name):
    if name not in table:
        print("변수사전에 없음:", name)
        raise SystemExit(1)
    row = table[name]
    definition = str(row["question_or_definition"])
    rule = f"{row['values_or_rule']}. {row['missing_rule']}"
    link = str(row["analysis_link"])
    return definition, rule, link


def _derived_rows(codebook):
    rows = []

    def add(group, name, definition, rule, link):
        rows.append([group, name, definition, rule, link])

    definition, rule, link = _codebook_fields(codebook, "respondent_id")
    add("분석용 ID", "respondent_id", definition, rule, link)
    definition, rule, link = _codebook_fields(codebook, "data_type")
    add("자료 유형", "data_type", definition, rule, link)
    for name in ["role_code", "career_code", "team_code", "tool_code", "asset_code"]:
        definition, rule, link = _codebook_fields(codebook, name)
        add("코드", name, definition, rule, link)
    definition, rule, link = _codebook_fields(codebook, "is_3d")
    add("3D 여부", "is_3d", definition, rule, link)
    for name in ["use_count_band", "gen_attempts_band", "adopt_min_band"]:
        definition, rule, link = _codebook_fields(codebook, name)
        add("구간 코드", name, definition, rule, link)
    add(
        "격차",
        "G1_G~T4_G",
        "각 항목의 중요도 − 만족도 (예: E1_G = E1_I − E1_S)",
        "−4~4 정수. 중요도·만족도 중 하나라도 빈칸이면 빈칸",
        "H1(대응표본 t), IPA, H4(T2_G), H8(E1~E4·T4 격차)",
    )
    _definition, rule, _link = _codebook_fields(codebook, "K1_cat")
    add(
        "Kano 분류",
        "K1_cat~K4_cat",
        "기능이 있을 때(F)·없을 때(D) 응답 조합으로 정한 Kano 범주",
        rule,
        "Kano 범주 비율, CS+·CS−, 기능 후보 규칙 3번",
    )
    _definition, rule, _link = _codebook_fields(codebook, "priority_G1")
    add(
        "우선 선택",
        "priority_G1~priority_T4",
        '"먼저 좋아져야 할 요소" 문항에서 그 항목을 골랐는지',
        rule,
        "선택률(분모 = 이 문항 유효 응답자), 기능 후보 규칙 4번",
    )
    definition, rule, link = _codebook_fields(codebook, "priority_n")
    add("우선 선택", "priority_n", definition, rule, link)
    definition, rule, link = _codebook_fields(codebook, "priority_none")
    add("우선 선택", "priority_none", definition, rule, link)
    add(
        "다중 검정",
        "p_holm",
        "같은 묶음의 검정을 Holm 방법으로 보정한 p값",
        "분석 단계에서 계산하며 전처리 엑셀의 열이 아님",
        "여러 검정을 한 번에 볼 때 함께 보고, p값만으로 우선순위를 정하지 않음",
    )
    add(
        "텍스트 지표",
        "TF / 언급률 / 천단어당",
        "단어가 나온 횟수, 그 단어를 쓴 응답자 비율, 역할별 유효 단어 1,000개당 빈도",
        "유효 서술형만 셈. 표기 통일·불용어·복합어 사전은 03_데이터/dict",
        "단어 빈도를 요구의 크기로 확대하지 않고 원문과 함께 읽음",
    )
    return rows


def _data_guide_rows(df, flags, injected):
    names = _variable_names(list(df.columns))
    if len(names) != 63:
        print("열 수가 63이 아닙니다:", len(names))
        raise SystemExit(1)
    valid = df.loc[flags.eq("")].copy()
    questions = {code: question for code, question, _kind, _opts in S.BASIC}
    options = {code: opts for code, _question, _kind, opts in S.BASIC}
    sat_headers = [
        f"{S.sat_title(name)} [{S.row_label(code, text)}]"
        for _title, name, items in S.AREAS
        for code, text in items
    ]
    dk_cells = int(sum(int((valid[column] == "판단 어려움").sum()) for column in sat_headers))
    declined = valid[S.Q_OPT_CONSENT].fillna("").astype(str).str.startswith("동의하지 않습니다")
    filled_optional = 0
    for column in [S.Q_GENDER, S.Q_T1, S.Q_T2, S.Q_T3]:
        text = valid.loc[declined, column].fillna("").astype(str).str.strip()
        filled_optional += int((text != "").sum())
    text_valid = {column: _valid_text_count(valid[column]) for column in [S.Q_T1, S.Q_T2, S.Q_T3]}
    last_col = _excel_col(len(df.columns))
    last_row = len(df) + 1
    rows = [
        ["더미데이터 안내 및 변수명"],
        [],
        ["자료 성격", "실제 응답이 아닌 교육용 합성데이터. 응답 시각·동의·서술형까지 모두 생성한 가상 값이며 실제 사용자나 넥슨의 조사 결과로 제시하지 않음"],
        ["입력 위치", (
            f"설문지 응답 시트1의 A1:{last_col}{last_row}. 1행은 머리글. "
            f"구글 설문 v2.1 응답 시트와 열 이름·순서가 같음(2026-12-18 대조, {len(df.columns)}열). "
            "구글 설문의 실제 응답 수에는 반영되지 않음"
        )],
        ["설문 버전·링크", (
            f"{S.SURVEY_VERSION} · "
            "https://docs.google.com/forms/d/e/1FAIpQLSf2Zd99cAnaQDqMrW8YFVTQ2UrovBxIYxDetnlK2uCaj0L37Q/viewform"
        )],
        ["가상 표본", (
            f"정상 응답 {len(valid)}명, 문제 행 {int((~flags.eq('')).sum())}행. "
            f"역할: {_option_counts(valid, questions['role'], options['role'])}. "
            f"경력: {_option_counts(valid, questions['career'], options['career'])}. "
            f"팀 규모: {_option_counts(valid, questions['team_size'], options['team_size'])}. "
            f"도구 형태: {_option_counts(valid, questions['tool_type'], options['tool_type'])}"
        )],
        ["생성 조건", (
            f"02_더미데이터_생성.py, 난수 시드 {SEED}. "
            "심어 둔 차이는 심어 둔 정답 시트에 있고 데이터를 만들기 전에 정함. "
            "특정 p값이나 유의성을 맞추지 않음. 서술형은 미리 쓴 문장 묶음에서 골라 단어 빈도가 그 영향을 받음"
        )],
        ["결측값", (
            f"'판단 어려움'은 빈칸(NA)으로 처리. 정상 응답의 만족도 칸에 '판단 어려움' {dk_cells}칸. "
            f"선택 정보 미동의 {int(declined.sum())}명이고, 그 사람들의 성별·서술형 중 채워진 칸은 {filled_optional}칸. "
            f"서술형 유효 응답(빈칸·없음 제외) T1 {text_valid[S.Q_T1]}명, T2 {text_valid[S.Q_T2]}명, T3 {text_valid[S.Q_T3]}명. "
            "검정마다 유효 표본 수를 따로 보고함"
        )],
        ["해석 기준", (
            "만족도는 최근 4주 동안 주로 쓴 지금 도구에 대한 평가. O3은 소개문의 새 도구에 대한 의향. "
            "중요도−만족도 차이만으로 기능 우선순위를 확정하지 않고, "
            "기획서 8장의 네 규칙(IPA·Holm 유의·Kano·우선 선택률)을 함께 봄"
        )],
        ["코랩에서 읽기", "05 분석 노트북 [2]에서 이 엑셀을 전처리 없이 그대로 올림. 응답 시트는 자동 선택. 원자료는 그대로 두고 분석용 사본에서 형 변환·결측 처리"],
        ["문제 행", "건수와 알아보는 법"],
    ]
    for name, _design_count, how in injected:
        count = int((flags == name).sum())
        rows.append([name, f"{count}건 · {how}"])
    rows.append(["모집 경로 생성 규칙", "점수와 무관, 경력별 구성만 다름"])
    rows.append(["경력 \\ 경로", " | ".join(RECRUIT_HEADS)])
    for career, probs in RECRUIT_P.items():
        rows.append([career, " | ".join(f"{p:.2f}" for p in probs)])
    section_ga = sum(1 for row in rows if any(row))
    rows.append([])
    rows.append(["원자료 열", "변수명", "설문 질문", "값·전처리", "분석과 연결"])
    for index, (header, variable) in enumerate(zip(df.columns, names), start=1):
        rule, link = _VALUE_RULES[_bundle(variable)]
        rows.append([_excel_col(index), variable, header, rule, link])
    section_na = len(df.columns)
    rows.append([])
    rows.append(["구분", "변수명", "정의", "생성·처리 기준", "분석과 연결"])
    codebook_path = _ROOT / "03_데이터" / "processed" / "04_전처리결과.xlsx"
    codebook = pd.read_excel(codebook_path, sheet_name="변수사전")
    stats_rows = codebook[codebook["sheet"] == "통계분석용"]
    lookup = {row["variable"]: row for _, row in stats_rows.iterrows()}
    derived = _derived_rows(lookup)
    rows.extend(derived)
    counts = {"가": section_ga, "나": section_na, "다": len(derived)}
    return rows, counts


if __name__ == "__main__":
    labels = {c: S.row_label(c, t) for c, t in S.ALL_ITEMS}
    df = make_dataset(SEED, N_VALID, True)
    flags = pd.Series(df.attrs["problem_flags"])
    injected = [
        ("테스트 응답", 3, "공개 전 시각, 자유 의견 '테스트'"),
        ("중복 제출", 4, "배경·점수가 모두 같은 행이 5분 안에 다시 제출됨"),
        ("동의 안 함", 3, "동의 문항 외에는 빈칸"),
        ("조건 미충족", 5, "참여 조건에서 '아니요' 후 바로 제출"),
    ]
    # ---------------------------------------------------------------- 10. 정답표 (분석이 찾아야 할 것)
    truth = []
    for c, (mi, ms) in BASE.items():
        truth.append({"항목": labels[c], "기준 중요도": mi, "기준 만족도": ms, "기준 격차": round(mi - ms, 1),
                      "판단 어려움 비율": DK_RATE[c]})
    truth = pd.DataFrame(truth).sort_values("기준 격차", ascending=False)
    effects = pd.DataFrame([
        ("H2", "T4 중요도", "팀 규모", "혼자 대비 2~5명 +0.4, 6명 이상 +0.9", "있음"),
        ("H3", "G2 중요도", "역할", "아트 +0.5", "있음"),
        ("H4", "T2 격차", "경력", "3년 초과: 중요도 +0.4, 만족도 −0.2", "있음"),
        ("H5", "E1 만족도", "도구 형태", "내장 기능 +0.5, 내 PC 설치 −0.3 (웹 기준)", "있음"),
        ("H6", "P4 중요도·만족도", "학생 vs 현업", "차이 0", "없음 (검증용)"),
        ("보조", "P2 중요도", "3D 에셋 제작", "+0.8", "있음"),
        ("H7", "E1·E2 만족도 → 채택 시간(구간 코드 기준)", "", "만족도 1점 높을수록 채택 시간 약 22%·14% 짧아짐", "있음"),
        ("H8", "E1·E2·T4 격차 → 새 도구 이용 의향", "", "계수 0.30, 0.20, 0.10", "있음"),
        ("검증용", "P3 격차", "", "중요도 = 만족도 = 3.4", "없음 (검증용)"),
    ], columns=["가설", "대상", "비교 집단", "심어 둔 효과", "효과"])
    kano_tbl = pd.DataFrame([{"기능": S.row_label(k, t), **{f"진짜 {c}": v for c, v in KANO_TRUE[k].items()}}
                             for k, t in S.KANO_FEATURES])

    guide_rows, guide_counts = _data_guide_rows(df, flags, injected)
    print("안내 행 수", guide_counts)

    out = Path(sys.argv[1]) if len(sys.argv) > 1 else _SCRIPT_DIR / "03_설문응답_더미데이터.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        df.to_excel(w, sheet_name="설문지 응답 시트1", index=False)
        guide_sheet = w.book.create_sheet("데이터 안내·변수명")
        for row_index, row in enumerate(guide_rows, start=1):
            for col_index, value in enumerate(row, start=1):
                if value is None or value == "":
                    continue
                guide_sheet.cell(row_index, col_index, value)
        truth.to_excel(w, sheet_name="심어 둔 정답", index=False)
        effects.to_excel(w, sheet_name="심어 둔 정답", index=False, startrow=len(truth) + 3)
        kano_tbl.to_excel(w, sheet_name="심어 둔 정답", index=False, startrow=len(truth) + len(effects) + 6)
        pd.DataFrame({"참고": ["모집 경로: 점수와 관계 없음(경력별 구성만 다름)"]}).to_excel(
            w, sheet_name="심어 둔 정답", index=False,
            startrow=len(truth) + len(effects) + len(kano_tbl) + 9,
        )
    df.to_csv(out.with_suffix(".csv"), index=False, encoding="utf-8-sig", lineterminator="\n")
    pd.DataFrame({"타임스탬프": df["타임스탬프"], "문제 유형": flags}).query("`문제 유형` != ''").to_csv(
        out.parent / "문제행_목록(채점용).csv", index=False, encoding="utf-8-sig", lineterminator="\n")
    print(df.shape, flags.value_counts().to_dict())
    valid = df.loc[flags.eq("")]
    career_q = next(item[1] for item in S.BASIC if item[0] == "career")
    recruit_item = next(item for item in S.BASIC if item[0] == "recruit_channel")
    channel_opts = list(recruit_item[3])
    share = pd.crosstab(valid[career_q], valid[recruit_item[1]], normalize="index")
    share = share.reindex(index=list(S.BASIC[2][3]), columns=channel_opts)
    print(share.round(4).to_string())
