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
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

# Try to register a font that supports French characters, fall back to default if not available
try:
    pdfmetrics.registerFont(TTFont("DejaVuSans", "/System/Library/Fonts/Helvetica.ttc"))
    default_font = "DejaVuSans"
except:
    default_font = "Helvetica"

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

OUTPUT_FILE = "Brassens_chansonnier_intégral.pdf"
PAGE_WIDTH, PAGE_HEIGHT = A4
PAGE_MARGIN = 36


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
            self.draw_page_number(total_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, total_pages):
        if self._pageNumber == 1:
            # No page number on cover page.
            return
        current = self._pageNumber - 1
        total = max(total_pages - 1, 1)
        self.setFont(default_font, 8)
        self.setFillColor(colors.grey)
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
    def __init__(self, **kwds):
        super().__init__(**kwds)
        self._table = None

    def wrap(self, availWidth, availHeight):
        if len(self._lastEntries) == 0:
            entries = [(0, "Index (en cours de génération)", 0, None)]
        else:
            entries = self._lastEntries

        col_gap = 10
        col_width = (availWidth - col_gap) / 2.0
        style = self.getLevelStyle(0)

        paragraphs = []
        for entry in entries:
            _, text, page_num = entry[0], entry[1], entry[2]
            # page_num is 0-based display number; link target is document page (page_num + 1)
            doc_page = page_num + 1
            para = Paragraph(
                f"{escape(text)} <font color='#666666'><a href='#p{doc_page}'>{page_num}</a></font>",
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


# Create PDF
doc = SongBookDocTemplate(
    OUTPUT_FILE,
    pagesize=A4,
    leftMargin=PAGE_MARGIN,
    rightMargin=PAGE_MARGIN,
    topMargin=PAGE_MARGIN,
    bottomMargin=PAGE_MARGIN,
)
styles = getSampleStyleSheet()

# Create custom styles
song_title_style = ParagraphStyle(
    "SongTitle",
    parent=styles["Heading1"],
    fontName=default_font,
    fontSize=14,
    spaceAfter=8,
    alignment=0,
)

album_inline_style = ParagraphStyle(
    "AlbumInline",
    parent=styles["BodyText"],
    fontName=default_font,
    fontSize=9,
    textColor=colors.grey,
    alignment=2,
    leading=11,
    spaceAfter=0,
)

album_below_style = ParagraphStyle(
    "AlbumBelow",
    parent=styles["BodyText"],
    fontName=default_font,
    fontSize=9,
    textColor=colors.grey,
    alignment=0,
    leading=11,
    spaceAfter=10,
)

cover_title_style = ParagraphStyle(
    "CoverTitle",
    parent=styles["Title"],
    fontName=default_font,
    fontSize=28,
    leading=34,
    alignment=1,
    spaceAfter=20,
)

cover_subtitle_style = ParagraphStyle(
    "CoverSubtitle",
    parent=styles["BodyText"],
    fontName=default_font,
    fontSize=12,
    leading=16,
    alignment=1,
    spaceAfter=8,
)

cover_source_style = ParagraphStyle(
    "CoverSource",
    parent=styles["BodyText"],
    fontName=default_font,
    fontSize=10,
    leading=14,
    alignment=1,
    spaceAfter=8,
)

index_title_style = ParagraphStyle(
    "IndexTitle",
    parent=styles["Heading1"],
    fontName=default_font,
    fontSize=18,
    alignment=1,
    spaceAfter=12,
)

toc_entry_style = ParagraphStyle(
    "TOCEntry",
    parent=styles["BodyText"],
    fontName=default_font,
    fontSize=8.5,
    leading=9.5,
    spaceBefore=0,
    spaceAfter=0,
)

toc_header_style = ParagraphStyle(
    "TOCHeader",
    parent=styles["BodyText"],
    fontName=default_font,
    fontSize=9,
    leading=11,
    textColor=colors.grey,
    alignment=1,
    spaceAfter=8,
)

# Preformatted style for preserving original formatting
preformatted_style = ParagraphStyle(
    "Preformatted",
    fontName=default_font,
    fontSize=9,
    leading=11,  # Tighter line spacing
    leftIndent=0,
    rightIndent=0,
    spaceAfter=0,
    spaceBefore=0,
)

story = []

# Cover page
story.append(Spacer(1, PAGE_HEIGHT * 0.18))
story.append(Paragraph("Georges Brassens", cover_title_style))
story.append(Paragraph("Chansonnier intégral", cover_title_style))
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

# Index (Table des matières)
story.append(Paragraph("Index", index_title_style))
toc = CompactTwoColumnTOC()
toc.levelStyles = [toc_entry_style]
story.append(toc)
story.append(PageBreak())

for song in songs_sorted:
    title_text = to_title_case(song["title"].strip())
    album_text = format_album(song["album"])

    title_width = pdfmetrics.stringWidth(title_text, default_font, 14)
    album_width = pdfmetrics.stringWidth(album_text, default_font, 9)
    gap_width = 20
    fits_single_line = (title_width + album_width + gap_width) <= doc.width

    if fits_single_line:
        # Two columns on one line: title left, album right and smaller.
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

    # Add song content as preformatted text to preserve original formatting
    if song["content"].strip():
        story.append(Preformatted(song["content"], preformatted_style))

    # Add page break after each song
    story.append(PageBreak())

doc.multiBuild(story, canvasmaker=NumberedCanvas)
