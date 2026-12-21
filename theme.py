"""Единый визуальный язык портфолио — «editorial».

Идея: не ещё одна тёмная тема с неоновыми градиентами, а вёрстка
аналитического журнала. Тёплая бумага вместо экрана, крупная засечная
типографика для заголовков, моноширинный для чисел, и **один**
смысловой акцент вместо радуги.

Три правила, из которых следует всё остальное:

1. **Бумага, а не экран.** Фон — тёплый светлый (#F7F3EA). Тёмная тема
   выглядит как дашборд, а дашборд читается как «сгенерировано».
2. **Заголовок засечным, числа моноширинным.** Это сразу отличает
   вёрстку от шаблона: «Times New Roman в Word» — плохо, но Source Serif 4
   в заголовке рядом с JetBrains Mono в цифрах — как в Financial Times.
3. **Акцент один.** Оранжевый означает «вот главное». Всё остальное —
   графит. Если акцент используется в трёх местах на странице, он
   перестаёт работать.

Модуль общий для всех трёх репозиториев портфолио: копируется в каждый
репозиторий как `theme.py`, чтобы не зависеть от внешних зависимостей.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent

#: Каталог со шрифтами. Модуль копируется в каждый репозиторий, поэтому
#: ищем в двух возможных местах: рядом с модулем и внутри `assets/`.
FONT_DIRS = [ROOT / "assets" / "fonts", ROOT / "fonts"]


def _font_path(name: str) -> Path | None:
    """Найти файл шрифта в одном из поддерживаемых каталогов."""
    for directory in FONT_DIRS:
        candidate = directory / name
        if candidate.exists():
            return candidate
    return None


SERIF_FILES = {
    "regular": "SourceSerif4-Regular.otf",
    "semibold": "SourceSerif4-Semibold.otf",
    "bold": "SourceSerif4-Bold.otf",
}
SANS_FILES = {
    "regular": "Inter-Regular.ttf",
    "semibold": "Inter-SemiBold.ttf",
    "bold": "Inter-Bold.ttf",
}
MONO_FILE = "JetBrainsMono-Regular.ttf"

# ---------------------------------------------------------------------------
# Палитра
# ---------------------------------------------------------------------------

PAPER = "#F7F3EA"      # бумага — фон страницы и графиков
PAPER_ALT = "#EFE8D9"  # альтернативная бумага — врезки, плашки
INK = "#17140F"        # основной текст
INK_SOFT = "#6B6153"    # вторичный текст
INK_FAINT = "#9C9284"   # третичный текст, подписи
RULE = "#D9CFBB"       # линейки, рамки
RULE_STRONG = "#B9AC92"  # акцентные линейки

ACCENT = "#C2410C"     # оранжевый — главный акцент, «вот главное»
ACCENT_SOFT = "#E8A87C"  # приглушённый оранжевый — заливки
BLUE = "#1D4E89"       # синий — вторая серия
GREEN = "#2F7A57"      # зелёный — третья серия, «успех»
RED = "#A32B21"        # красный — отрицание, отклонение
VIOLET = "#5B4B8A"     # фиолетовый — четвёртая серия

#: Порядок серий по умолчанию. Оранжевый идёт первым — он главный.
SERIES = [ACCENT, BLUE, GREEN, VIOLET, RED, "#8C7A5C"]

#: Семантические цвета для конкретных смыслов.
POSITIVE = GREEN
NEGATIVE = RED
NEUTRAL = INK_SOFT
WARNING = "#B45309"

# ---------------------------------------------------------------------------
# Шрифты
# ---------------------------------------------------------------------------

SERIF = "Source Serif 4"
SANS = "Inter"
MONO = "JetBrains Mono"


def register_fonts() -> dict[str, str]:
    """Зарегистрировать шрифты в matplotlib. Возвращает доступные семейства."""
    available: list[Path] = []
    for name in (*SERIF_FILES.values(), *SANS_FILES.values(), MONO_FILE):
        path = _font_path(name)
        if path is not None:
            fm.fontManager.addfont(str(path))
            available.append(path)

    serif = SERIF if all(_font_path(n) for n in SERIF_FILES.values()) else "DejaVu Serif"
    sans = SANS if all(_font_path(n) for n in SANS_FILES.values()) else "DejaVu Sans"
    mono = MONO if _font_path(MONO_FILE) else "DejaVu Sans Mono"

    plt.rcParams.update({
        "font.family": sans,
        "font.size": 10,
        "axes.unicode_minus": False,
        # бумага вместо экрана
        "figure.facecolor": PAPER,
        "axes.facecolor": PAPER,
        "savefig.facecolor": PAPER,
        # текст
        "text.color": INK,
        "axes.labelcolor": INK_SOFT,
        "xtick.color": INK_FAINT,
        "ytick.color": INK_FAINT,
        "axes.edgecolor": RULE,
        "axes.titlecolor": INK,
        "axes.titleweight": "semibold",
        "axes.titlesize": 13,
        "axes.titlelocation": "left",
        "axes.titlepad": 16,
        "axes.labelsize": 10,
        "axes.labelpad": 8,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "legend.columnspacing": 1.4,
        # сетка — только опорная, не сплошная клетка
        "grid.color": RULE,
        "grid.alpha": 0.9,
        "grid.linewidth": 0.7,
        "grid.linestyle": "-",
        # линии
        "lines.linewidth": 2.0,
        "lines.markersize": 5.5,
        "lines.solid_capstyle": "round",
        # подписи
        "figure.dpi": 120,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.28,
        "patch.edgecolor": PAPER,
        "patch.linewidth": 0,
        "mathtext.fontset": "dejavuserif",
    })
    return {"serif": serif, "sans": sans, "mono": mono}


def register_pdf_fonts() -> dict[str, str]:
    """Зарегистрировать шрифты для reportlab.

    Возвращает отображение «роль → имя шрифта». Если файлов нет, отображение
    пустое и reportlab возьмёт свои шрифты.
    """
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    mapping: dict[str, str] = {}

    serif_paths = {k: _font_path(v) for k, v in SERIF_FILES.items()}
    # reportlab не умеет OTF с CFF-контурами — берём TTF-версию Source Serif 4
    serif_ttf = {k: _font_path(v.replace(".otf", ".ttf")) for k, v in SERIF_FILES.items()}
    if all(serif_ttf.values()):
        serif_paths = serif_ttf
    if all(serif_paths.values()):
        pdfmetrics.registerFont(TTFont("SourceSerif4", str(serif_paths["regular"])))
        pdfmetrics.registerFont(TTFont("SourceSerif4-Semibold", str(serif_paths["semibold"])))
        pdfmetrics.registerFont(TTFont("SourceSerif4-Bold", str(serif_paths["bold"])))
        pdfmetrics.registerFontFamily(
            "SourceSerif4",
            normal="SourceSerif4",
            bold="SourceSerif4-Bold",
            italic="SourceSerif4",
            boldItalic="SourceSerif4-Bold",
        )
        mapping |= {"serif": "SourceSerif4",
                    "serif_semibold": "SourceSerif4-Semibold",
                    "serif_bold": "SourceSerif4-Bold"}
    elif all(serif_ttf.values()):
        pdfmetrics.registerFont(TTFont("SourceSerif4", str(serif_ttf["regular"])))
        pdfmetrics.registerFont(TTFont("SourceSerif4-Semibold", str(serif_ttf["semibold"])))
        pdfmetrics.registerFont(TTFont("SourceSerif4-Bold", str(serif_ttf["bold"])))
        pdfmetrics.registerFontFamily(
            "SourceSerif4",
            normal="SourceSerif4",
            bold="SourceSerif4-Bold",
            italic="SourceSerif4",
            boldItalic="SourceSerif4-Bold",
        )
        mapping |= {"serif": "SourceSerif4",
                    "serif_semibold": "SourceSerif4-Semibold",
                    "serif_bold": "SourceSerif4-Bold"}

    sans_paths = {k: _font_path(v) for k, v in SANS_FILES.items()}
    if all(sans_paths.values()):
        pdfmetrics.registerFont(TTFont("Inter", str(sans_paths["regular"])))
        pdfmetrics.registerFont(TTFont("Inter-SemiBold", str(sans_paths["semibold"])))
        pdfmetrics.registerFont(TTFont("Inter-Bold", str(sans_paths["bold"])))
        pdfmetrics.registerFontFamily(
            "Inter",
            normal="Inter",
            bold="Inter-Bold",
            italic="Inter",
            boldItalic="Inter-Bold",
        )
        mapping |= {"sans": "Inter",
                    "sans_semibold": "Inter-SemiBold",
                    "sans_bold": "Inter-Bold"}

    mono_path = _font_path(MONO_FILE)
    if mono_path is not None:
        pdfmetrics.registerFont(TTFont("JetBrainsMono", str(mono_path)))
        mapping["mono"] = "JetBrainsMono"

    return mapping


def style_axes(ax, title: str | None = None, subtitle: str | None = None,
               source: str | None = None) -> None:
    """Оформить оси в стиле журнальной вёрстки.

    Заголовок — засечным шрифтом, слева; под ним — пояснение серым;
    линии сетки только по опорным значениям; верхнее и правое ребро
    убраны; подпись «источник» — внизу слева мелким моноширинным.
    """
    ax.set_axisbelow(True)
    ax.grid(True, axis="y", color=RULE, alpha=0.9, linewidth=0.7)
    ax.grid(False, axis="x")

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(RULE_STRONG)
        ax.spines[side].set_linewidth(0.9)

    ax.tick_params(length=0, pad=6)

    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=14, pad=24 if subtitle else 12,
                     family=SERIF, fontweight="semibold")
    if subtitle:
        ax.text(0.0, 1.025, subtitle, transform=ax.transAxes,
                color=INK_SOFT, fontsize=9.5, va="bottom", family=SANS)
    if source:
        ax.text(0.0, -0.19, source, transform=ax.transAxes,
                color=INK_FAINT, fontsize=8, va="top",
                family=MONO)


def num(value: float, digits: int = 2, *, sign: bool = False,
        percent: bool = False) -> str:
    """Число для подписи на графике.

    Десятичная запятая без пробела: в моноширинном шрифте «0,25»
    разъезжается в «0, 25», поэтому дробная часть выводится
    полужирным, а целая — обычным моноширинным. Это даёт и акцент,
    и читаемость.
    """
    text = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    integer, _, fraction = text.partition(".")
    sign_char = integer[0] if integer[:1] in "+-" else ""
    digits_int = integer.lstrip("+-")
    out = f"{sign_char}{digits_int}"
    if fraction:
        out += f",{fraction}"
    if percent:
        out += " %"
    return out


def annotate(ax, x, y, text, *, color=INK, size=9, weight="semibold",
             family=SANS, ha="center", va="bottom", **kwargs) -> None:
    """Подписать точку на графике.

    По умолчанию — гротеск (Inter) полужирным: в моноширинном шрифте
    десятичная запятая разъезжается («0, 25»), и подпись ломается.
    Моноширинный (`family=theme.MONO`) оставлен для целых чисел,
    идентификаторов и кодовых значений.
    """
    ax.annotate(text, xy=(x, y), xytext=kwargs.pop("xytext", (0, 8)),
                textcoords="offset points", ha=ha, va=va,
                color=color, fontsize=size, fontweight=weight,
                family=family, **kwargs)


def figure_caption(fig, text: str) -> None:
    """Добавить подпись под рисунком — как в печатном издании."""
    fig.text(0.0, -0.02, text, ha="left", va="top",
             color=INK_FAINT, fontsize=8.5, family=SANS, wrap=True)


__all__ = [
    "PAPER", "PAPER_ALT", "INK", "INK_SOFT", "INK_FAINT", "RULE",
    "RULE_STRONG", "ACCENT", "ACCENT_SOFT", "BLUE", "GREEN", "RED",
    "VIOLET", "SERIES", "POSITIVE", "NEGATIVE", "NEUTRAL", "WARNING",
    "SERIF", "SANS", "MONO", "ROOT", "FONT_DIRS",
    "register_fonts", "register_pdf_fonts", "style_axes", "annotate",
    "figure_caption", "num",
]
