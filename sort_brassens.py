import re
import unicodedata
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

# Font registration: Didot (serif) + Courier New (mono), fallback to built-ins
SERIF_FONT = "Times-Roman"
MONO_FONT = "Courier"
try:
    pdfmetrics.registerFont(
        TTFont("Didot", "/System/Library/Fonts/Supplemental/Didot.ttc", subfontIndex=0)
    )
    pdfmetrics.registerFont(
        TTFont("CourierNew", "/System/Library/Fonts/Supplemental/Courier New.ttf")
    )
    SERIF_FONT = "Didot"
    MONO_FONT = "CourierNew"
except Exception:
    pass

with open("chansonnier brassens.txt", "r", encoding="utf-8") as f:
    lines = f.readlines()

album_pattern = re.compile(r"^\d+\)\s+[A-ZÀ-Ü0-9\s\-\',\.\:&]+$")
song_pattern = re.compile(r"^[A-ZÀ-Ü0-9\s\-\',\.\:&\!\?\(\)\"]+$")


def is_song_title_line(stripped):
    if not stripped:
        return False
    if re.match(r"^\d+\)", stripped):
        return False
    if not song_pattern.match(stripped):
        return False
    # Prevent chord lines from being interpreted as titles.
    if len(stripped) > 90:
        return False
    if not any(ch.isalpha() for ch in stripped):
        return False
    return True


songs = []
current_album = None
current_song = None
current_song_lines = []

for i, line in enumerate(lines):
    stripped = line.strip()
    if album_pattern.match(stripped):
        current_album = stripped
    elif is_song_title_line(stripped):
        # Save previous song if exists
        if current_song is not None:
            songs.append(
                {
                    "title": current_song,
                    "album": current_album,
                    "content": "".join(current_song_lines).rstrip(),
                }
            )
        current_song = stripped
        current_song_lines = []
    elif current_song is not None:
        current_song_lines.append(line)

# Save the last song
if current_song is not None:
    songs.append(
        {
            "title": current_song,
            "album": current_album,
            "content": "".join(current_song_lines).rstrip(),
        }
    )


def normalized_sort_key(text):
    normalized = unicodedata.normalize("NFKD", text.lower())
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    normalized = normalized.replace("'", " ").replace("’", " ")
    normalized = re.sub(r"[^a-z0-9\s\-]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    normalized = re.sub(r"^(l|la|le|les)\s+", "", normalized)
    return normalized


songs_sorted = sorted(songs, key=lambda x: normalized_sort_key(x["title"]))

OUTPUT_BASE = "Brassens_chansonnier_intégral"
PAGE_WIDTH, PAGE_HEIGHT = A4
PAGE_MARGIN = 36


def _hex(c):
    """ReportLab HexColor from theme color (accepts HexColor or colors.Color)."""
    if hasattr(c, "hexval"):
        return c
    return colors.HexColor(c) if isinstance(c, str) else c


# Theme definitions: name, suffix, colors, ornament flags (color_meta_hex for TOC/HTML)
THEME_SEPIA = {
    "name": "sepia",
    "suffix": "sepia",
    "color_title": colors.HexColor("#2C1810"),
    "color_body": colors.HexColor("#3C2415"),
    "color_meta": colors.HexColor("#8B7D6B"),
    "color_meta_hex": "#8B7D6B",
    "color_rule": colors.HexColor("#96783C"),
    "color_page_num": colors.HexColor("#8B7D6B"),
    "show_title_rule": True,
    "show_header_rule": True,
    "show_song_end_ornament": True,
    "show_cover_ornament": True,
    "cover_top_ratio": 0.30,
}

THEME_CLASSIQUE = {
    "name": "classique",
    "suffix": "classique",
    "color_title": colors.black,
    "color_body": colors.black,
    "color_meta": colors.HexColor("#666666"),
    "color_meta_hex": "#666666",
    "color_rule": colors.HexColor("#AAAAAA"),
    "color_page_num": colors.HexColor("#666666"),
    "show_title_rule": True,
    "show_header_rule": True,
    "show_song_end_ornament": True,
    "show_cover_ornament": True,
    "cover_top_ratio": 0.30,
}

THEME_BRUT = {
    "name": "brut",
    "suffix": "brut",
    "color_title": colors.black,
    "color_body": colors.black,
    "color_meta": colors.HexColor("#888888"),
    "color_meta_hex": "#888888",
    "color_rule": colors.HexColor("#888888"),
    "color_page_num": colors.black,
    "show_title_rule": False,
    "show_header_rule": False,
    "show_song_end_ornament": False,
    "show_cover_ornament": False,
    "cover_top_ratio": 0.18,
}

THEMES = [THEME_SEPIA, THEME_CLASSIQUE, THEME_BRUT]


class ThinRule(Flowable):
    """Horizontal hairline rule (e.g. under song title)."""

    def __init__(self, width_frac, color, thickness=0.5):
        self.width_frac = width_frac
        self.color = _hex(color)
        self.thickness = thickness

    def wrap(self, availWidth, availHeight):
        self._width = availWidth * self.width_frac
        self._height = self.thickness * 2
        return (self._width, self._height)

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, self._height / 2, self._width, self._height / 2)


def wrap_preformatted_to_width(content, font_name, font_size, max_width_pt):
    """Wrap long lines to fit max_width_pt (in points), breaking at word boundaries."""
    if not content or not content.strip():
        return content
    lines_out = []
    for line in content.split("\n"):
        w = pdfmetrics.stringWidth(line, font_name, font_size)
        if w <= max_width_pt:
            lines_out.append(line)
            continue
        # Break line at word boundaries so each part fits
        rest = line
        while rest:
            w_rest = pdfmetrics.stringWidth(rest, font_name, font_size)
            if w_rest <= max_width_pt:
                lines_out.append(rest)
                break
            # Find last break position (space) such that prefix fits
            cut = None
            for i in range(len(rest) - 1, 0, -1):
                if rest[i] in " \t":
                    prefix = rest[:i]
                    if pdfmetrics.stringWidth(prefix, font_name, font_size) <= max_width_pt:
                        cut = i
                        break
            if cut is None:
                # No space that fits; break at last character that fits
                for i in range(len(rest), 0, -1):
                    if pdfmetrics.stringWidth(rest[:i], font_name, font_size) <= max_width_pt:
                        cut = i
                        break
            if cut is None:
                cut = 1
            lines_out.append(rest[:cut].rstrip())
            rest = rest[cut:].lstrip()
    return "\n".join(lines_out)


def to_title_case(text):
    words = text.lower().split()
    if not words:
        return text
    small_words = {
        "a",
        "au",
        "aux",
        "de",
        "des",
        "du",
        "d'",
        "et",
        "la",
        "le",
        "les",
        "ou",
        "pour",
        "sur",
    }
    transformed = []
    for idx, word in enumerate(words):
        normalized = word.strip("-")
        if idx > 0 and normalized in small_words:
            transformed.append(word)
            continue
        transformed.append("-".join(w.capitalize() for w in word.split("-")))
    output = " ".join(transformed)
    output = re.sub(
        r"\b([ldjmstnc])'([a-zà-ü])", lambda m: f"{m.group(1)}'{m.group(2)}", output
    )
    output = re.sub(
        r"\b([ldjmstnc])'([A-ZÀ-Ü])",
        lambda m: f"{m.group(1)}'{m.group(2).lower()}",
        output,
    )
    return output[:1].upper() + output[1:] if output else output


def format_album(album_raw):
    if not album_raw:
        return "Album inconnu"
    match = re.match(r"^(\d+)\)\s*(.+)$", album_raw)
    if match:
        album_no = match.group(1)
        album_name = to_title_case(match.group(2).strip())
        return f"Album: {album_no} {album_name}"
    return f"Album: {to_title_case(album_raw.strip())}"


class NumberedCanvas(canvas.Canvas):
    _theme = None  # Set on subclass before multiBuild (e.g. ThemedCanvas._theme = theme)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_furniture(total_pages)
            super().showPage()
        super().save()

    def _draw_page_furniture(self, total_pages):
        theme = getattr(self, "_theme", None) or {}
        if self._pageNumber == 1:
            return
        current = self._pageNumber - 1
        total = max(total_pages - 1, 1)
        serif = theme.get("serif_font", SERIF_FONT)
        color = theme.get("color_page_num", colors.grey)
        if theme.get("show_header_rule"):
            self.setStrokeColor(theme.get("color_rule", colors.grey))
            self.setLineWidth(0.3)
            y = PAGE_HEIGHT - PAGE_MARGIN + 8
            self.line(PAGE_MARGIN, y, PAGE_WIDTH - PAGE_MARGIN, y)
        self.setFont(serif, 8)
        self.setFillColor(_hex(color))
        self.drawRightString(
            PAGE_WIDTH - PAGE_MARGIN,
            PAGE_MARGIN * 0.55,
            f"Page {current}/{total}",
        )


class SongBookDocTemplate(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if getattr(flowable, "_is_song_title", False):
            title = getattr(flowable, "_toc_title", "")
            # Bookmark this page so index page numbers can link here (self.page is 1-based)
            self.canv.bookmarkPage("p%d" % self.page)
            self.notify("TOCEntry", (0, title, self.page - 1))


class CompactTwoColumnTOC(TableOfContents):
    """Two-column TOC; set ._toc_page_color (hex string, e.g. '#8B7D6B') for link color."""

    def __init__(self, **kwds):
        super().__init__(**kwds)
        self._table = None
        self._toc_page_color = "#666666"

    def wrap(self, availWidth, availHeight):
        if len(self._lastEntries) == 0:
            entries = [(0, "Index (en cours de génération)", 0, None)]
        else:
            entries = self._lastEntries

        col_gap = 10
        col_width = (availWidth - col_gap) / 2.0
        style = self.getLevelStyle(0)
        color = getattr(self, "_toc_page_color", "#666666")

        paragraphs = []
        for entry in entries:
            _, text, page_num = entry[0], entry[1], entry[2]
            doc_page = page_num + 1
            para = Paragraph(
                f"{escape(text)} <font color='{color}'><a href='#p{doc_page}'>{page_num}</a></font>",
                style,
            )
            paragraphs.append(para)

        rows = []
        for i in range(0, len(paragraphs), 2):
            left = paragraphs[i]
            right = (
                paragraphs[i + 1] if i + 1 < len(paragraphs) else Paragraph("", style)
            )
            rows.append([left, right])

        self._table = Table(
            rows,
            colWidths=[col_width, col_width],
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 1),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ]
            ),
            hAlign="LEFT",
            spaceBefore=0,
            spaceAfter=0,
        )
        self.width, self.height = self._table.wrapOn(self.canv, availWidth, availHeight)
        return (self.width, self.height)


def build_pdf(songs_sorted, theme):
    output_file = f"{OUTPUT_BASE}_{theme['suffix']}.pdf"
    doc = SongBookDocTemplate(
        output_file,
        pagesize=A4,
        leftMargin=PAGE_MARGIN,
        rightMargin=PAGE_MARGIN,
        topMargin=PAGE_MARGIN,
        bottomMargin=PAGE_MARGIN,
    )
    styles = getSampleStyleSheet()
    serif, mono = SERIF_FONT, MONO_FONT
    c_title = _hex(theme["color_title"])
    c_body = _hex(theme["color_body"])
    c_meta = _hex(theme["color_meta"])
    c_rule = _hex(theme["color_rule"])

    song_title_style = ParagraphStyle(
        "SongTitle",
        parent=styles["Heading1"],
        fontName=serif,
        fontSize=14,
        textColor=c_title,
        spaceAfter=6,
        alignment=0,
    )
    album_inline_style = ParagraphStyle(
        "AlbumInline",
        parent=styles["BodyText"],
        fontName=serif,
        fontSize=9,
        textColor=c_meta,
        alignment=2,
        leading=11,
        spaceAfter=0,
    )
    album_below_style = ParagraphStyle(
        "AlbumBelow",
        parent=styles["BodyText"],
        fontName=serif,
        fontSize=9,
        textColor=c_meta,
        alignment=0,
        leading=11,
        spaceAfter=10,
    )
    cover_title_style = ParagraphStyle(
        "CoverTitle",
        parent=styles["Title"],
        fontName=serif,
        fontSize=28,
        textColor=c_title,
        leading=34,
        alignment=1,
        spaceAfter=20,
    )
    cover_title_style2 = ParagraphStyle(
        "CoverTitle2",
        parent=styles["Title"],
        fontName=serif,
        fontSize=20,
        textColor=c_title,
        leading=26,
        alignment=1,
        spaceAfter=8,
    )
    cover_subtitle_style = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["BodyText"],
        fontName=serif,
        fontSize=12,
        textColor=c_body,
        leading=16,
        alignment=1,
        spaceAfter=8,
    )
    cover_source_style = ParagraphStyle(
        "CoverSource",
        parent=styles["BodyText"],
        fontName=serif,
        fontSize=10,
        textColor=c_meta,
        leading=14,
        alignment=1,
        spaceAfter=8,
    )
    cover_ornament_style = ParagraphStyle(
        "CoverOrnament",
        parent=styles["BodyText"],
        fontName=serif,
        fontSize=12,
        textColor=c_rule,
        alignment=1,
        spaceAfter=8,
        spaceBefore=8,
    )
    index_title_style = ParagraphStyle(
        "IndexTitle",
        parent=styles["Heading1"],
        fontName=serif,
        fontSize=18,
        textColor=c_title,
        alignment=1,
        spaceAfter=12,
    )
    toc_entry_style = ParagraphStyle(
        "TOCEntry",
        parent=styles["BodyText"],
        fontName=serif,
        fontSize=8.5,
        textColor=c_body,
        leading=9.5,
        spaceBefore=0,
        spaceAfter=0,
    )
    preformatted_style = ParagraphStyle(
        "Preformatted",
        fontName=mono,
        fontSize=9,
        textColor=c_body,
        leading=11,
        leftIndent=0,
        rightIndent=0,
        spaceAfter=0,
        spaceBefore=0,
    )
    song_end_ornament_style = ParagraphStyle(
        "SongEndOrnament",
        parent=styles["BodyText"],
        fontName=serif,
        fontSize=10,
        textColor=c_rule,
        alignment=1,
        spaceAfter=0,
        spaceBefore=0,
    )

    story = []

    # Cover page
    story.append(Spacer(1, PAGE_HEIGHT * theme["cover_top_ratio"]))
    story.append(Paragraph("Georges Brassens", cover_title_style))
    story.append(Paragraph("Chansonnier intégral", cover_title_style2))
    if theme["show_cover_ornament"]:
        story.append(Paragraph("——— ◆ ———", cover_ornament_style))
    story.append(Spacer(1, 24))
    story.append(
        Paragraph(
            "Recueil trié alphabétiquement avec textes et accords guitare.",
            cover_subtitle_style,
        )
    )
    story.append(Spacer(1, 24))
    story.append(
        Paragraph(
            "Source directe des textes formatés et accords : "
            '<u>http://clarckgaybeul.free.fr/</u> ("Made by Joulss in 2001")',
            cover_source_style,
        )
    )
    story.append(
        Paragraph(
            'Source mentionnée : "Les accord &amp; textes viennent du site '
            '<u>http://beausoleil.free.fr</u>"',
            cover_source_style,
        )
    )
    story.append(
        Paragraph(
            "Reformatage et mise en page pdf: Martin Van der Linden, Face B, "
            + datetime.now().strftime("%Y")
            + " — <u>https://www.facebook.com/profile.php?id=61582782102975</u>",
            cover_source_style,
        )
    )
    story.append(PageBreak())

    # Index
    story.append(Paragraph("Index", index_title_style))
    toc = CompactTwoColumnTOC()
    toc._toc_page_color = theme.get("color_meta_hex", "#666666")
    toc.levelStyles = [toc_entry_style]
    story.append(toc)
    story.append(PageBreak())

    for song in songs_sorted:
        title_text = to_title_case(song["title"].strip())
        album_text = format_album(song["album"])

        title_width = pdfmetrics.stringWidth(title_text, serif, 14)
        album_width = pdfmetrics.stringWidth(album_text, serif, 9)
        gap_width = 20
        fits_single_line = (title_width + album_width + gap_width) <= doc.width

        if fits_single_line:
            title_para = Paragraph(escape(title_text), song_title_style)
            album_para = Paragraph(escape(album_text), album_inline_style)
            album_col_width = album_width + 6
            title_col_width = doc.width - album_col_width
            row = [[title_para, album_para]]
            table = Table(row, colWidths=[title_col_width, album_col_width])
            table.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ]
                )
            )
            table._is_song_title = True
            table._toc_title = title_text
            story.append(table)
        else:
            title_para = Paragraph(escape(title_text), song_title_style)
            title_para._is_song_title = True
            title_para._toc_title = title_text
            story.append(title_para)
            story.append(Paragraph(escape(album_text), album_below_style))

        if theme["show_title_rule"]:
            story.append(ThinRule(0.6, theme["color_rule"], 0.5))
            story.append(Spacer(1, 4))

        if song["content"].strip():
            wrapped_content = wrap_preformatted_to_width(
                song["content"], mono, 9, doc.width
            )
            story.append(Preformatted(wrapped_content, preformatted_style))

        if theme["show_song_end_ornament"]:
            story.append(Spacer(1, 8))
            story.append(Paragraph("· · ·", song_end_ornament_style))

        story.append(PageBreak())

    class ThemedCanvas(NumberedCanvas):
        _theme = theme

    doc.multiBuild(story, canvasmaker=ThemedCanvas)
    return output_file


for theme in THEMES:
    out = build_pdf(songs_sorted, theme)
    print(f"Généré : {out}")
