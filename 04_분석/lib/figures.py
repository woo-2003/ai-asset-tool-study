"""그림 공통 설정. 설문 그림과 공개 자료 그림의 표시 문구를 구분한다."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

from common import PUBLIC_NOTE, SURVEY_NOTE, figure_dir

IMP = "#1B4F72"
SAT = "#7F8C8D"
GAP = "#E67E22"
GAP_PALE = "#F5CBA7"
PALETTE = ["#1B4F72", "#148F77", "#B9770E", "#6C3483", "#922B21", "#1A5276"]
SCORE_BLUE = ["#D4E6F1", "#7FB3D5", "#2E86AB", "#1B4F72", "#0B2545"]
SCORE_GRAY = ["#F4F6F7", "#D5D8DC", "#AEB6BF", "#7F8C8D", "#2C3E50"]
DK_COLOR = "#F5B041"
KANO_COLORS = {
    "A": "#1A5276",
    "O": "#148F77",
    "M": "#B9770E",
    "I": "#7F8C8D",
    "R": "#922B21",
    "Q": "#D5D8DC",
}

_LOG = []
_FONT = None


def korean_font_path():
    """워드클라우드에 넘길 한글 글꼴 파일. 맑은 고딕, 나눔고딕 순으로 찾는다."""
    found = {}
    for face in font_manager.fontManager.ttflist:
        found.setdefault(face.name, face.fname)
    for family in ("Malgun Gothic", "NanumGothic", "Nanum Gothic", "AppleGothic"):
        if family in found:
            return found[family]
    return font_manager.findfont(font_name())


def font_name():
    global _FONT
    if _FONT is None:
        found = {face.name for face in font_manager.fontManager.ttflist}
        for candidate in ("Malgun Gothic", "NanumGothic", "AppleGothic"):
            if candidate in found:
                _FONT = candidate
                break
        if _FONT is None:
            _FONT = font_manager.FontProperties(family="sans-serif").get_name()
        plt.rcParams["font.family"] = _FONT
        plt.rcParams["axes.unicode_minus"] = False
        print(f"그림 글꼴: {_FONT}")
    return _FONT


def new_fig(width=8.0, height=4.8):
    font_name()
    fig, ax = plt.subplots(figsize=(width, height), dpi=150)
    return fig, ax


def save_fig(fig, name, kind, watermark=None, rect=(0, 0.04, 1, 1), mark_x=0.99, mark_ha="right"):
    if watermark is None:
        phrase = SURVEY_NOTE + " (실제 응답 아님)" if kind == "survey" else PUBLIC_NOTE
    else:
        phrase = watermark
    fig.text(mark_x, 0.01, phrase, ha=mark_ha, va="bottom", fontsize=8, color="#555555")
    fig.tight_layout(rect=rect)
    path = figure_dir() / f"{name}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    _LOG.append({
        "file": path.name,
        "kind": kind,
        "watermark": phrase,
        "font": font_name(),
    })
    return path


def flush_log():
    import pandas as pd

    frame = pd.DataFrame(_LOG)
    path = figure_dir().parent / "figure_log.csv"
    if path.exists() and not frame.empty:
        old = pd.read_csv(path, encoding="utf-8-sig")
        frame = pd.concat([old, frame], ignore_index=True)
        frame = frame.drop_duplicates("file", keep="last")
    elif path.exists() and frame.empty:
        return path
    frame.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")
    return path


def palette(n):
    colors = []
    for i in range(n):
        colors.append(PALETTE[i % len(PALETTE)])
    return colors
