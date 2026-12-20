"""검정과 효과 크기.

라이브러리가 같은 값을 내는 부분은 check_analysis.py에서 소수 10자리까지 맞춘다.
식은 각 함수 독스트링에 적는다.
"""
import math

import numpy as np
import pandas as pd
from scipy import stats


def _clean_pair(x, y):
    left = np.asarray(pd.to_numeric(pd.Series(x), errors="coerce"), dtype=float)
    right = np.asarray(pd.to_numeric(pd.Series(y), errors="coerce"), dtype=float)
    mask = np.isfinite(left) & np.isfinite(right)
    return left[mask], right[mask]


def _clean_1d(values):
    array = np.asarray(pd.to_numeric(pd.Series(values), errors="coerce"), dtype=float)
    return array[np.isfinite(array)]


def paired_t(x, y):
    """대응표본 t. 둘 다 있는 사람만 쓴다.

    d = x - y, m = mean(d), s = 표본표준편차(ddof=1), n = len(d)
    t = m / (s / sqrt(n)), df = n - 1
    p = 양측 t 분포
    95% CI = m ± t_{0.975, df} * s / sqrt(n)
    dz = m / s
    """
    left, right = _clean_pair(x, y)
    diff = left - right
    n = int(diff.size)
    if n < 2:
        return {"n": n, "mean_diff": np.nan, "sd_diff": np.nan, "t": np.nan,
                "df": np.nan, "p": np.nan, "ci_low": np.nan, "ci_high": np.nan, "dz": np.nan}
    mean_diff = float(np.mean(diff))
    sd_diff = float(np.std(diff, ddof=1))
    df = n - 1
    se = sd_diff / math.sqrt(n)
    t_stat = mean_diff / se if se > 0 else np.nan
    p_value = float(2 * stats.t.sf(abs(t_stat), df)) if se > 0 else np.nan
    critical = float(stats.t.ppf(0.975, df))
    half = critical * se
    dz = mean_diff / sd_diff if sd_diff > 0 else np.nan
    return {
        "n": n,
        "mean_diff": mean_diff,
        "sd_diff": sd_diff,
        "t": float(t_stat),
        "df": float(df),
        "p": p_value,
        "ci_low": mean_diff - half,
        "ci_high": mean_diff + half,
        "dz": float(dz),
    }


def welch_t(a, b):
    """웰치 t. 두 집단의 분산이 같다고 두지 않는다.

    t = (m1 - m2) / sqrt(s1^2/n1 + s2^2/n2)
    df = (s1^2/n1 + s2^2/n2)^2 / ((s1^2/n1)^2/(n1-1) + (s2^2/n2)^2/(n2-1))  (Welch–Satterthwaite)
    95% CI는 이 표준오차와 이 df의 t 임계값을 쓴다.
    Hedges g = J * (m1 - m2) / s_pool
    s_pool = sqrt(((n1-1)s1^2 + (n2-1)s2^2) / (n1+n2-2))
    J = 1 - 3 / (4*(n1+n2) - 9)
    """
    left = _clean_1d(a)
    right = _clean_1d(b)
    n1, n2 = int(left.size), int(right.size)
    empty = {
        "n_a": n1, "n_b": n2, "mean_a": np.nan, "mean_b": np.nan, "mean_diff": np.nan,
        "t": np.nan, "df": np.nan, "p": np.nan, "ci_low": np.nan, "ci_high": np.nan, "g": np.nan,
    }
    if n1 < 2 or n2 < 2:
        return empty
    m1, m2 = float(np.mean(left)), float(np.mean(right))
    v1, v2 = float(np.var(left, ddof=1)), float(np.var(right, ddof=1))
    se2 = v1 / n1 + v2 / n2
    diff = m1 - m2
    if se2 <= 0:
        return empty
    t_stat = diff / math.sqrt(se2)
    df = se2 ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
    p_value = float(2 * stats.t.sf(abs(t_stat), df))
    half = float(stats.t.ppf(0.975, df)) * math.sqrt(se2)
    pool = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    correction = 1 - 3 / (4 * (n1 + n2) - 9)
    g_value = correction * diff / pool if pool > 0 else np.nan
    return {
        "n_a": n1, "n_b": n2, "mean_a": m1, "mean_b": m2, "mean_diff": diff,
        "t": float(t_stat), "df": float(df), "p": p_value,
        "ci_low": diff - half, "ci_high": diff + half, "g": float(g_value),
    }


def welch_anova(groups):
    """웰치 일원분산분석.

    w_i = n_i / s_i^2,  W = sum(w_i),  m = sum(w_i * mean_i) / W
    A = sum(w_i * (mean_i - m)^2) / (k - 1)
    λ = sum( (1 - w_i/W)^2 / (n_i - 1) )
    F = A / (1 + 2*(k-2)*λ / (k^2 - 1))
    df1 = k - 1
    df2 = (k^2 - 1) / (3λ)
    ω²는 보고용으로, 분산이 같다고 둔 보통 일원분산분석의 제곱합으로 계산한다.
    ω² = (SS_b - df_b * MS_w) / (SS_b + SS_w + MS_w)
    """
    cleaned = [(_clean_1d(group)) for group in groups]
    cleaned = [group for group in cleaned if group.size >= 2]
    k = len(cleaned)
    if k < 2:
        return {"k": k, "f": np.nan, "df1": np.nan, "df2": np.nan, "p": np.nan, "omega2": np.nan}
    means = np.array([np.mean(group) for group in cleaned], dtype=float)
    variances = np.array([np.var(group, ddof=1) for group in cleaned], dtype=float)
    sizes = np.array([group.size for group in cleaned], dtype=float)
    if np.any(variances <= 0) or not np.all(np.isfinite(variances)):
        return {"k": k, "f": np.nan, "df1": np.nan, "df2": np.nan, "p": np.nan, "omega2": np.nan}
    weights = sizes / variances
    weight_sum = float(weights.sum())
    weighted_mean = float(np.sum(weights * means) / weight_sum)
    numerator = float(np.sum(weights * (means - weighted_mean) ** 2) / (k - 1))
    lam = float(np.sum((1 - weights / weight_sum) ** 2 / (sizes - 1)))
    adjust = 1 + (2 * (k - 2) * lam) / (k ** 2 - 1)
    f_stat = numerator / adjust if adjust != 0 else np.nan
    df1 = k - 1
    df2 = (k ** 2 - 1) / (3 * lam) if lam > 0 else np.nan
    p_value = float(stats.f.sf(f_stat, df1, df2)) if np.isfinite(df2) else np.nan
    grand_n = float(sizes.sum())
    grand = float(np.sum(sizes * means) / grand_n)
    ss_between = float(np.sum(sizes * (means - grand) ** 2))
    ss_within = float(np.sum((sizes - 1) * variances))
    df_within = grand_n - k
    ms_within = ss_within / df_within if df_within > 0 else np.nan
    omega_den = ss_between + ss_within + ms_within
    omega2 = (ss_between - df1 * ms_within) / omega_den if omega_den else np.nan
    return {
        "k": k,
        "f": float(f_stat),
        "df1": float(df1),
        "df2": float(df2),
        "p": p_value,
        "omega2": float(omega2),
    }


def games_howell(groups):
    """Games–Howell 쌍 비교. p값은 스튜던트화 범위 분포로 구한다. 이 보정이 곧 다중비교 보정이다.

    집단 i, j에 대해
    diff = mean_i - mean_j
    se = sqrt(s_i^2/n_i + s_j^2/n_j)
    t = diff / se
    df는 Welch–Satterthwaite
    q = |t| * sqrt(2)
    p = studentized_range 생존함수(q, k, df)
    95% CI = diff ± (q_{0.95, k, df} / sqrt(2)) * se
    """
    cleaned = [(_clean_1d(group)) for group in groups]
    labels = []
    arrays = []
    for index, group in enumerate(cleaned):
        if group.size >= 2:
            labels.append(index)
            arrays.append(group)
    k = len(arrays)
    rows = []
    if k < 2:
        return rows
    means = [float(np.mean(group)) for group in arrays]
    variances = [float(np.var(group, ddof=1)) for group in arrays]
    sizes = [int(group.size) for group in arrays]
    for i in range(k):
        for j in range(i + 1, k):
            se2 = variances[i] / sizes[i] + variances[j] / sizes[j]
            if se2 <= 0:
                continue
            se = math.sqrt(se2)
            diff = means[i] - means[j]
            t_stat = diff / se
            df = se2 ** 2 / (
                (variances[i] / sizes[i]) ** 2 / (sizes[i] - 1)
                + (variances[j] / sizes[j]) ** 2 / (sizes[j] - 1)
            )
            q_stat = abs(t_stat) * math.sqrt(2)
            p_value = float(stats.studentized_range.sf(q_stat, k, df))
            critical = float(stats.studentized_range.ppf(0.95, k, df)) / math.sqrt(2) * se
            rows.append({
                "i": labels[i],
                "j": labels[j],
                "diff": diff,
                "se": se,
                "t": t_stat,
                "df": float(df),
                "p": p_value,
                "ci_low": diff - critical,
                "ci_high": diff + critical,
                "보정": "Games–Howell 자체 보정",
            })
    return rows


def holm(pvals):
    """Holm 단계 하향.

    p를 작은 순으로 놓고, i번째(0부터)에 (m - i) * p_(i)를 곱한다.
    작은 쪽부터 누적 최댓값을 취해 순서를 유지하고, 1을 넘으면 1로 자른다.
    """
    p = np.asarray(pvals, dtype=float)
    m = int(p.size)
    adjusted = np.full(m, np.nan)
    order = np.argsort(p)
    running = 0.0
    for rank, index in enumerate(order):
        value = (m - rank) * float(p[index])
        running = max(running, value)
        adjusted[index] = min(running, 1.0)
    return adjusted


def spearman(x, y):
    """스피어만 순위상관. 평균 순위의 피어슨 상관이다.

    같은 값은 평균 순위를 준다. ρ = corr(rank x, rank y), p는 양측.
    """
    left, right = _clean_pair(x, y)
    n = int(left.size)
    if n < 3:
        return {"rho": np.nan, "p": np.nan, "n": n}
    rank_x = pd.Series(left).rank(method="average").to_numpy()
    rank_y = pd.Series(right).rank(method="average").to_numpy()
    rank_x = rank_x - rank_x.mean()
    rank_y = rank_y - rank_y.mean()
    denom = math.sqrt(float(np.sum(rank_x ** 2) * np.sum(rank_y ** 2)))
    rho = float(np.sum(rank_x * rank_y) / denom) if denom > 0 else np.nan
    if n > 2 and abs(rho) < 1:
        t_stat = rho * math.sqrt((n - 2) / (1 - rho ** 2))
        p_value = float(2 * stats.t.sf(abs(t_stat), n - 2))
    elif abs(rho) == 1:
        p_value = 0.0
    else:
        p_value = np.nan
    return {"rho": rho, "p": p_value, "n": n}


def _spearman_rho(x, y, axis=-1):
    """순위 평균의 피어슨 상관. axis를 따라 한 번에 여러 순열을 계산한다."""
    rank_x = stats.rankdata(x, method="average", axis=axis)
    rank_y = stats.rankdata(y, method="average", axis=axis)
    rank_x = rank_x - np.mean(rank_x, axis=axis, keepdims=True)
    rank_y = rank_y - np.mean(rank_y, axis=axis, keepdims=True)
    numer = np.sum(rank_x * rank_y, axis=axis)
    denom = np.sqrt(np.sum(rank_x * rank_x, axis=axis) * np.sum(rank_y * rank_y, axis=axis))
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = numer / denom
    return rho


def spearman_permutation(x, y, seed, n_resamples=9999):
    """스피어만 상관의 양측 순열검정.

    짝을 유지한 채 두 변수의 순서를 각각 섞는다. 시드는 쌍마다 따로 둔다.
    p는 (극단 순열 수 + 1) / (순열 수 + 1)을 양쪽에 적용한 값이다.
    """
    left, right = _clean_pair(x, y)
    n = int(left.size)
    if n < 3:
        return {"rho": np.nan, "p": np.nan, "n": n}

    def statistic(xa, xb, axis=-1):
        return _spearman_rho(xa, xb, axis=axis)

    result = stats.permutation_test(
        (left, right),
        statistic,
        permutation_type="pairings",
        vectorized=True,
        n_resamples=n_resamples,
        alternative="two-sided",
        rng=int(seed),
    )
    return {
        "rho": float(np.asarray(result.statistic)),
        "p": float(np.asarray(result.pvalue)),
        "n": n,
    }


def kano_coef(counts):
    """카노 만족·불만 계수. Q와 R은 분모에 넣지 않는다.

    CS+ = (A + O) / (A + O + M + I)
    CS− = -(O + M) / (A + O + M + I)
    """
    count = {key: float(counts.get(key, 0)) for key in ("A", "O", "M", "I", "R", "Q")}
    base = count["A"] + count["O"] + count["M"] + count["I"]
    if base <= 0:
        return {"cs_plus": np.nan, "cs_minus": np.nan, "base": 0.0}
    return {
        "cs_plus": (count["A"] + count["O"]) / base,
        "cs_minus": -((count["O"] + count["M"]) / base),
        "base": base,
    }


def mean_ci(values):
    """한 집단 평균의 95% CI. mean ± t_{0.975, n-1} * s / sqrt(n)."""
    array = _clean_1d(values)
    n = int(array.size)
    if n < 2:
        mean = float(np.mean(array)) if n else np.nan
        return {"n": n, "mean": mean, "sd": np.nan, "ci_low": np.nan, "ci_high": np.nan}
    mean = float(np.mean(array))
    sd = float(np.std(array, ddof=1))
    half = float(stats.t.ppf(0.975, n - 1)) * sd / math.sqrt(n)
    return {"n": n, "mean": mean, "sd": sd, "ci_low": mean - half, "ci_high": mean + half}
