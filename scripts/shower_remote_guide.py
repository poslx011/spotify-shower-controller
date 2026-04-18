import math, os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether, Preformatted, Image
)
from reportlab.graphics.shapes import (
    Drawing, Rect, String, Line, Circle, Polygon
)

_HERE     = os.path.dirname(os.path.abspath(__file__))   # scripts/
_ROOT     = os.path.dirname(_HERE)                        # repo root
OUTPUT    = os.path.join(_ROOT, "docs", "Shower_Music_Controller_Guide.pdf")
IMAGE_DIR = os.path.join(_ROOT, "project-images")  # reference images live in project-images/

# ── Palette ───────────────────────────────────────────────────────────────────
DARK_BG  = colors.HexColor("#1E1E2E")
ACCENT   = colors.HexColor("#89B4FA")
ACCENT2  = colors.HexColor("#A6E3A1")
WARN     = colors.HexColor("#FAB387")
LIGHT_BG = colors.HexColor("#313244")
MID_GRAY = colors.HexColor("#45475A")
CODE_BG  = colors.HexColor("#F0F4F8")
WHITE    = colors.white

# Diagram palette
D_BLUE_FILL  = "#EEF4FF"; D_BLUE_STR  = "#2563EB"
D_GREEN_FILL = "#F0FDF4"; D_GREEN_STR = "#16A34A"
D_ORG_FILL   = "#FFF7ED"; D_ORG_STR   = "#EA580C"
D_RED_FILL   = "#FEF2F2"; D_RED_STR   = "#DC2626"
D_TEXT       = "#1A1A2E"; D_SUB       = "#555555"; D_LINE = "#4B5563"

# ── Styles ────────────────────────────────────────────────────────────────────
base = getSampleStyleSheet()
def S(name, parent="Normal", **kw):
    return ParagraphStyle(name, parent=base[parent], **kw)

STYLES = {
    "title":    S("title",  "Title",  fontSize=26, textColor=ACCENT,
                  spaceAfter=6, alignment=TA_CENTER, fontName="Helvetica-Bold"),
    "subtitle": S("sub",             fontSize=13, textColor=ACCENT2,
                  spaceAfter=4, alignment=TA_CENTER),
    "h1":       S("h1",             fontSize=16, textColor=ACCENT,
                  spaceBefore=14, spaceAfter=4, fontName="Helvetica-Bold"),
    "h2":       S("h2",             fontSize=12, textColor=ACCENT2,
                  spaceBefore=10, spaceAfter=3, fontName="Helvetica-Bold"),
    "h3":       S("h3",             fontSize=10, textColor=WARN,
                  spaceBefore=8,  spaceAfter=2, fontName="Helvetica-Bold"),
    "body":     S("body",           fontSize=10, textColor=colors.black,
                  spaceAfter=4, leading=14),
    "note":     S("note",           fontSize=9,  textColor=colors.HexColor("#444444"),
                  spaceAfter=3, leading=13, leftIndent=12),
    "toc":      S("toc",            fontSize=11, textColor=colors.black,
                  spaceAfter=3, leading=16),
    "code":     S("code",           fontSize=8,  textColor=colors.HexColor("#1A1A2E"),
                  fontName="Courier", backColor=CODE_BG,
                  spaceAfter=6, spaceBefore=4, leading=12,
                  leftIndent=8,  rightIndent=8,
                  borderColor=colors.HexColor("#90A4C8"), borderWidth=1,
                  borderPadding=6),
    "codeline": S("codeline",       fontSize=8,  textColor=colors.HexColor("#CDD6F4"),
                  fontName="Courier", leading=12,
                  spaceBefore=0, spaceAfter=0,
                  leftIndent=0,  rightIndent=0),
    "caption":  S("caption",        fontSize=8,  textColor=colors.HexColor("#666666"),
                  alignment=TA_CENTER, spaceAfter=6),
}

# ── Layout helpers ────────────────────────────────────────────────────────────
def sp(h=0.12):  return Spacer(1, h * inch)
def hr(c=ACCENT, t=1): return HRFlowable(width="100%", thickness=t, color=c,
                                         spaceAfter=6, spaceBefore=2)
def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def code_block(text):
    """Dark full-width code block — no line numbers so copy/paste goes straight into Arduino IDE."""
    _DARK   = colors.HexColor("#1E1E2E")
    _BORDER = colors.HexColor("#45475A")
    st = STYLES["codeline"]
    rows = []
    for line in text.split('\n'):
        if line.strip():
            # Preserve leading whitespace: replace leading spaces with &nbsp;
            stripped = line.lstrip(' ')
            indent = len(line) - len(stripped)
            safe = '&nbsp;' * indent + esc(stripped)
        else:
            safe = ' '
        rows.append([Paragraph(safe, st)])
    t = Table(rows, colWidths=[6.5*inch])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0,  0), (-1, -1), _DARK),
        ("LEFTPADDING",   (0,  0), (-1, -1), 12),
        ("RIGHTPADDING",  (0,  0), (-1, -1), 12),
        ("TOPPADDING",    (0,  0), (-1, -1), 1),
        ("BOTTOMPADDING", (0,  0), (-1, -1), 1),
        ("TOPPADDING",    (0,  0), (-1,  0), 8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
        ("VALIGN",        (0,  0), (-1, -1), "TOP"),
        ("BOX",           (0,  0), (-1, -1), 1.5, _BORDER),
        ("ROWBACKGROUNDS",(0,  0), (-1, -1), [_DARK]),
    ]))
    return t

def banner(text, bg=LIGHT_BG, fg=WHITE, size=10):
    data = [[Paragraph(f"<b>{esc(text)}</b>",
                       S("bn", fontSize=size, textColor=fg, alignment=TA_LEFT))]]
    t = Table(data, colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
    ]))
    return t

def info_box(lines, bg=colors.HexColor("#EFF6FF"), border=ACCENT):
    rows = [[Paragraph(f"  {esc(l)}",
                       S("ib", fontSize=9.5, textColor=colors.black,
                         leading=14, wordWrap='LTR'))]
            for l in lines]
    t = Table(rows, colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("BOX",           (0, 0), (-1, -1), 2, border),
    ]))
    return t

def parts_table(rows, col_widths):
    hdr = S("th", fontSize=9, textColor=ACCENT, fontName="Helvetica-Bold",
            leading=12, wordWrap='LTR')
    cel = S("td", fontSize=9, textColor=colors.black,
            leading=12, wordWrap='LTR')
    wrapped = []
    for i, row in enumerate(rows):
        st = hdr if i == 0 else cel
        wrapped.append([Paragraph(esc(str(c)), st) for c in row])
    t = Table(wrapped, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1,  0), DARK_BG),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, colors.HexColor("#F3F4F6")]),
        ("GRID",          (0, 0), (-1, -1), 0.5, MID_GRAY),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    return t

# ── Image helper ──────────────────────────────────────────────────────────────
def sized_image(filename, max_width_in=5.5):
    path = os.path.join(IMAGE_DIR, filename)
    try:
        from PIL import Image as PILImg
        w, h = PILImg.open(path).size
        dw = min(max_width_in * inch, float(w))
        dh = dw * h / w
        return Image(path, width=dw, height=dh)
    except Exception:
        dw = max_width_in * inch
        return Image(path, width=dw, height=dw * 0.65)

def image_block(filename, caption, max_width_in=5.5):
    img = sized_image(filename, max_width_in)
    wrap = Table([[img]], colWidths=[6.5 * inch])
    wrap.setStyle(TableStyle([("ALIGN", (0,0), (-1,-1), "CENTER"),
                               ("VALIGN",(0,0), (-1,-1), "MIDDLE")]))
    cap = Paragraph(f"<i>{esc(caption)}</i>", STYLES["caption"])
    return [wrap, sp(0.05), cap]

# ── Drawing helpers ───────────────────────────────────────────────────────────
def hx(s): return colors.HexColor(s)

def d_box(d, x, y, w, h, lines,
          fill=D_BLUE_FILL, stroke=D_BLUE_STR, font_size=8):
    """Draw a rounded rect with centered multi-line text.
    lines = list of (text, style) where style in 'bold','normal','small'"""
    d.add(Rect(x, y, w, h, rx=4, ry=4,
               fillColor=hx(fill), strokeColor=hx(stroke), strokeWidth=1.5))
    n    = len(lines)
    lh   = font_size + 3
    top_y = y + h/2 + (n * lh) / 2 - lh * 0.7
    cx   = x + w / 2
    for i, (txt, style) in enumerate(lines):
        fn  = "Helvetica-Bold" if style == "bold" else "Helvetica"
        fs  = font_size - 1 if style == "small" else font_size
        fc  = hx(D_TEXT) if style != "sub" else hx(D_SUB)
        d.add(String(cx, top_y - i * lh, txt,
                     textAnchor="middle", fontName=fn,
                     fontSize=fs, fillColor=fc))

def d_arrow(d, x1, y1, x2, y2, label=None, lo=(0, 5)):
    d.add(Line(x1, y1, x2, y2,
               strokeColor=hx(D_LINE), strokeWidth=1.5))
    dx, dy = x2 - x1, y2 - y1
    L = math.sqrt(dx*dx + dy*dy)
    if L > 0:
        ux, uy = dx/L, dy/L
        ax, ay = x2 - ux*9, y2 - uy*9
        px, py = -uy*3.5, ux*3.5
        d.add(Polygon([x2, y2, ax+px, ay+py, ax-px, ay-py],
                      fillColor=hx(D_LINE), strokeColor=None))
    if label:
        d.add(String((x1+x2)/2 + lo[0], (y1+y2)/2 + lo[1], label,
                     textAnchor="middle", fontName="Helvetica",
                     fontSize=7, fillColor=hx(D_SUB)))

def d_line(d, x1, y1, x2, y2, label=None, lo=(0, 5)):
    d.add(Line(x1, y1, x2, y2,
               strokeColor=hx(D_LINE), strokeWidth=1.5))
    if label:
        d.add(String((x1+x2)/2 + lo[0], (y1+y2)/2 + lo[1], label,
                     textAnchor="middle", fontName="Helvetica",
                     fontSize=7, fillColor=hx(D_SUB)))

def d_label(d, x, y, text, anchor="middle", fs=7, bold=False, color=D_SUB):
    d.add(String(x, y, text, textAnchor=anchor,
                 fontName="Helvetica-Bold" if bold else "Helvetica",
                 fontSize=fs, fillColor=hx(color)))

# ── Diagram 1: System Overview ────────────────────────────────────────────────
def diag_system_overview():
    W, H = 468, 175
    d = Drawing(W, H)

    # Background
    d.add(Rect(0, 0, W, H, fillColor=hx("#FAFAFA"),
               strokeColor=hx("#E5E7EB"), strokeWidth=0.5))

    BW, BH = 100, 44
    # Row 1: Phone  Router  ESP32
    boxes_r1 = [
        (8,   105, "Your Phone",   [("Your Phone","bold"),("(Spotify)","small")], D_BLUE_FILL,  D_BLUE_STR),
        (174, 105, "Router",       [("Home Router","bold"),("WiFi 2.4 GHz","small")], D_GREEN_FILL, D_GREEN_STR),
        (340, 105, "ESP32",        [("ESP32","bold"),("Dev Board","small")],       D_ORG_FILL,   D_ORG_STR),
    ]
    for bx, by, _, lines, f, s in boxes_r1:
        d_box(d, bx, by, BW, BH, lines, fill=f, stroke=s, font_size=9)

    # Row 1 arrows
    d_arrow(d, 108, 127, 174, 127, label="WiFi", lo=(0,6))
    d_arrow(d, 274, 127, 340, 127, label="WiFi", lo=(0,6))

    # Row 2: Display + Buttons (below ESP32)
    d_box(d, 268, 18, 108, 44,
          [("TFT Display","bold"),("Song + Artist","small")],
          fill=D_BLUE_FILL, stroke=D_BLUE_STR, font_size=9)
    d_box(d, 390, 18, 78, 44,
          [("3x Buttons","bold"),("PREV PLAY NEXT","small")],
          fill=D_ORG_FILL, stroke=D_ORG_STR, font_size=9)

    # Lines from ESP32 down
    d_line(d, 350, 105, 322, 62, label="SPI", lo=(-18, 0))
    d_line(d, 410, 105, 429, 62, label="GPIO", lo=(22, 0))

    d_label(d, W/2, 4, "System Data Flow", anchor="middle", fs=8,
            bold=True, color=D_TEXT)
    return d

# ── Diagram 2: Wiring Block Diagram ──────────────────────────────────────────
def diag_wiring_block():
    D_PURPLE_FILL = "#F5F3FF"; D_PURPLE_STR = "#7C3AED"
    W, H = 468, 310
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=hx("#FAFAFA"),
               strokeColor=hx("#E5E7EB"), strokeWidth=0.5))

    # ESP32 center-left
    d_box(d, 100, 128, 130, 50,
          [("ESP32","bold"),("Dev Board","normal")],
          fill=D_ORG_FILL, stroke=D_ORG_STR, font_size=9)

    # TFT Display — above ESP32
    d_box(d, 100, 228, 130, 48,
          [("ILI9341 TFT","bold"),("2.8\" Display","normal")],
          fill=D_BLUE_FILL, stroke=D_BLUE_STR, font_size=9)

    # Buttons — below ESP32
    d_box(d, 100, 48, 130, 48,
          [("3x Buttons","bold"),("PREV  PLAY  NEXT","small")],
          fill=D_ORG_FILL, stroke=D_ORG_STR, font_size=9)

    # 3.3V Regulator — right of ESP32
    d_box(d, 262, 128, 90, 50,
          [("3.3V Reg","bold"),("Buck-Boost","normal")],
          fill=D_PURPLE_FILL, stroke=D_PURPLE_STR, font_size=9)

    # TP4056 — right of Regulator
    d_box(d, 372, 128, 85, 50,
          [("TP4056","bold"),("Charger","normal")],
          fill=D_GREEN_FILL, stroke=D_GREEN_STR, font_size=9)

    # Battery — above TP4056
    d_box(d, 362, 228, 105, 48,
          [("LiPo Battery","bold"),("3.7V 2000mAh","normal")],
          fill=D_RED_FILL, stroke=D_RED_STR, font_size=9)

    # Connections
    # Display  <-> ESP32 (vertical)
    d_arrow(d, 165, 228, 165, 178, label="8 wires (SPI)", lo=(38,0))

    # ESP32  <-> Buttons (vertical)
    d_arrow(d, 165, 128, 165, 96, label="3 wires (GPIO)", lo=(38,0))

    # Regulator -> ESP32  (horizontal)
    d_arrow(d, 262, 153, 230, 153, label="3.3V", lo=(0,7))

    # TP4056 -> Regulator  (horizontal)
    d_arrow(d, 372, 153, 352, 153, label="OUT", lo=(0,7))

    # Battery <-> TP4056  (vertical)
    d_arrow(d, 414, 228, 414, 178, label="B+ / B-", lo=(28,0))

    # USB port note below TP4056
    d_line(d, 414, 128, 414, 100)
    d.add(Rect(337, 78, 155, 22, rx=3, ry=3,
               fillColor=hx("#FFFBEB"),
               strokeColor=hx("#D97706"), strokeWidth=1))
    d_label(d, 414, 84,
            "Built-in USB port  (plug charger here)",
            anchor="middle", fs=7.5, bold=False, color="#92400E")

    d_label(d, W/2, 296, "Wiring Block Overview", anchor="middle",
            fs=8, bold=True, color=D_TEXT)
    return d

# ── Helper: mm to inches string ──────────────────────────────────────────────
def mm2in(mm):
    """Convert mm to inches, return a nicely formatted string."""
    val = mm / 25.4
    # Use fractions for common drill sizes, decimals otherwise
    return f'{val:.2f}"'

# ── Diagram 3: Front Panel Drilling Layout ────────────────────────────────────
def diag_front_panel():
    """Scaled 3.5 pts/mm. Enclosure front: 115 x 90 mm."""
    SC   = 3.5          # pts per mm
    ML   = 32           # left margin
    MB   = 28           # bottom margin
    MT   = 52           # top margin — extra room for dimension arrow + title
    EW   = 115 * SC     # enclosure width  in pts
    EH   = 90  * SC     # enclosure height in pts
    W    = int(EW + ML * 2 + 0.5)
    H    = int(EH + MB + MT + 0.5)
    d    = Drawing(W, H)

    # Background
    d.add(Rect(0, 0, W, H, fillColor=hx("#FAFAFA"),
               strokeColor=None, strokeWidth=0))

    # Enclosure outline
    d.add(Rect(ML, MB, EW, EH, rx=5, ry=5,
               fillColor=hx("#F8FAFC"), strokeColor=hx("#374151"),
               strokeWidth=2))

    # Display cutout — centred horizontally: X = (115-58)/2 = 28.5mm
    CX_MM = (115 - 58) / 2          # 28.5 mm from left edge
    CX = ML + CX_MM * SC
    # Y from top=8mm  →  from bottom = (90-8-44)*SC + MB = 38*SC + MB
    CY = MB + 38 * SC
    CW = 58 * SC
    CH = 44 * SC
    d.add(Rect(CX, CY, CW, CH, rx=2, ry=2,
               fillColor=hx(D_BLUE_FILL),
               strokeColor=hx(D_BLUE_STR), strokeWidth=1.5))
    d_label(d, CX + CW/2, CY + CH/2 + 5,
            "Display Cutout", anchor="middle", fs=8, bold=True, color=D_BLUE_STR)
    d_label(d, CX + CW/2, CY + CH/2 - 8,
            f'{mm2in(58)} x {mm2in(44)}', anchor="middle", fs=7, color=D_BLUE_STR)

    # Cutout position labels
    d_label(d, CX + 2, CY + CH + 4,
            f'X={mm2in(CX_MM)} (centred)', anchor="start", fs=6.5, color="#374151")
    d_label(d, CX + CW + 3, CY + CH/2,
            f'Y={mm2in(8)}', anchor="start", fs=6.5, color="#374151")

    # Button holes  (19mm thread = radius 9.5mm)  →  3/4" drill bit
    BR = 9.5 * SC
    btn_x   = [19 * SC, 58 * SC, 96 * SC]
    btn_x_mm = [19, 58, 96]
    btn_y_enc = 72
    btn_cy  = MB + (90 - btn_y_enc) * SC

    labels = ["PREV", "PLAY", "NEXT"]
    for i, bx_mm in enumerate(btn_x):
        cx = ML + bx_mm
        d.add(Circle(cx, btn_cy, BR,
                     fillColor=hx(D_ORG_FILL),
                     strokeColor=hx(D_ORG_STR), strokeWidth=1.5))
        d_label(d, cx, btn_cy - 2, labels[i], anchor="middle",
                fs=7, bold=True, color=D_ORG_STR)
        d_label(d, cx, MB - 14,
                f'X={mm2in(btn_x_mm[i])}', anchor="middle", fs=6.5, color="#374151")

    # Y label on right side
    d_line(d, ML + EW + 4, btn_cy, ML + EW + 14, btn_cy)
    d_label(d, ML + EW + 16, btn_cy - 3,
            f'Y={mm2in(72)}  Drill: {mm2in(19)} (3/4")', anchor="start", fs=6.5, color="#374151")

    # Width dimension arrow
    dim_y = MB + EH + 14
    d_arrow(d, ML, dim_y, ML + EW, dim_y)
    d_arrow(d, ML + EW, dim_y, ML, dim_y)
    d_label(d, ML + EW/2, dim_y + 5,
            f'{mm2in(115)}', anchor="middle", fs=7.5, bold=True, color=D_TEXT)

    # Height dimension arrow on left
    d_arrow(d, ML - 14, MB, ML - 14, MB + EH)
    d_arrow(d, ML - 14, MB + EH, ML - 14, MB)
    d_label(d, ML - 18, MB + EH/2,
            f'{mm2in(90)}', anchor="end", fs=7.5, bold=True, color=D_TEXT)

    # Title
    d_label(d, W/2, MB + EH + 36,
            'Front Panel  —  Drilling Layout  (dimensions in inches)',
            anchor="middle", fs=8, bold=True, color=D_TEXT)
    return d

# ── Diagram 4: Side Panel Drilling Layout ────────────────────────────────────
def diag_side_panel():
    """Scaled 3.5 pts/mm. Enclosure side: 115 x 55 mm."""
    SC = 3.5
    ML = 32; MB = 28
    EW = 115 * SC
    EH = 55  * SC
    W  = int(EW + ML * 2 + 0.5)
    H  = int(EH + MB * 2 + 0.5)
    d  = Drawing(W, H)

    d.add(Rect(0, 0, W, H, fillColor=hx("#FAFAFA"),
               strokeColor=None))

    # Enclosure outline
    d.add(Rect(ML, MB, EW, EH, rx=5, ry=5,
               fillColor=hx("#F8FAFC"),
               strokeColor=hx("#374151"), strokeWidth=2))

    # USB hole: center X=57mm, Y=45mm from top, diameter ~10mm (radius 5mm)
    ux = ML + 57 * SC
    uy = MB + 10 * SC
    UR = 5 * SC
    d.add(Circle(ux, uy, UR,
                 fillColor=hx(D_GREEN_FILL),
                 strokeColor=hx(D_GREEN_STR), strokeWidth=1.5))
    d_label(d, ux, uy - 1, "USB", anchor="middle", fs=7, bold=True,
            color=D_GREEN_STR)

    # Labels
    d_label(d, ux, MB - 14,
            f'X={mm2in(57)} (centred)', anchor="middle", fs=7, color="#374151")
    d_line(d, ML + EW + 4, uy, ML + EW + 14, uy)
    d_label(d, ML + EW + 16, uy - 3,
            f'Y={mm2in(45)}  Drill: {mm2in(10)} (3/8")', anchor="start", fs=6.5, color="#374151")

    # Width dimension
    top_y = MB + EH + 12
    d_arrow(d, ML, top_y, ML + EW, top_y)
    d_arrow(d, ML + EW, top_y, ML, top_y)
    d_label(d, ML + EW/2, top_y + 5,
            f'{mm2in(115)}', anchor="middle", fs=7.5, bold=True, color=D_TEXT)

    # Height dimension
    d_arrow(d, ML - 14, MB, ML - 14, MB + EH)
    d_arrow(d, ML - 14, MB + EH, ML - 14, MB)
    d_label(d, ML - 18, MB + EH/2,
            f'{mm2in(55)}', anchor="end", fs=7.5, bold=True, color=D_TEXT)

    d_label(d, W/2, H - 10,
            'Side Panel  —  USB Charging Port  (dimensions in inches)',
            anchor="middle", fs=8, bold=True, color=D_TEXT)
    return d

# ── Diagram 5 & 6: Large Enclosure (158x90x60mm) Drilling Layouts ────────────
def diag_front_panel_large():
    """Scaled 2.8 pts/mm. Larger enclosure front: 158 x 90 mm."""
    SC   = 2.8          # pts per mm (slightly smaller scale to fit)
    ML   = 32
    MB   = 28
    MT   = 52
    EW   = 158 * SC
    EH   = 90  * SC
    W    = int(EW + ML * 2 + 0.5)
    H    = int(EH + MB + MT + 0.5)
    d    = Drawing(W, H)

    d.add(Rect(0, 0, W, H, fillColor=hx("#FAFAFA"),
               strokeColor=None, strokeWidth=0))

    # Enclosure outline
    d.add(Rect(ML, MB, EW, EH, rx=5, ry=5,
               fillColor=hx("#F8FAFC"), strokeColor=hx("#374151"),
               strokeWidth=2))

    # Display cutout — centred horizontally: X = (158-58)/2 = 50mm
    CX_MM = (158 - 58) / 2
    CX = ML + CX_MM * SC
    CY = MB + 38 * SC   # Y from top = 8mm → from bottom = (90-8-44)=38mm
    CW = 58 * SC
    CH = 44 * SC
    d.add(Rect(CX, CY, CW, CH, rx=2, ry=2,
               fillColor=hx(D_BLUE_FILL),
               strokeColor=hx(D_BLUE_STR), strokeWidth=1.5))
    d_label(d, CX + CW/2, CY + CH/2 + 5,
            "Display Cutout", anchor="middle", fs=8, bold=True, color=D_BLUE_STR)
    d_label(d, CX + CW/2, CY + CH/2 - 8,
            f'{mm2in(58)} x {mm2in(44)}', anchor="middle", fs=7, color=D_BLUE_STR)

    d_label(d, CX + 2, CY + CH + 4,
            f'X={mm2in(CX_MM)} (centred)', anchor="start", fs=6.5, color="#374151")
    d_label(d, CX + CW + 3, CY + CH/2,
            f'Y={mm2in(8)}', anchor="start", fs=6.5, color="#374151")

    # Button holes — spread wider to use the extra width
    # Evenly spaced: 158/4 = 39.5mm intervals → X = 39.5, 79, 118.5
    BR = 9.5 * SC
    btn_x_mm = [39, 79, 119]
    btn_y_enc = 72
    btn_cy = MB + (90 - btn_y_enc) * SC

    labels = ["PREV", "PLAY", "NEXT"]
    for i, bx_mm in enumerate(btn_x_mm):
        cx = ML + bx_mm * SC
        d.add(Circle(cx, btn_cy, BR,
                     fillColor=hx(D_ORG_FILL),
                     strokeColor=hx(D_ORG_STR), strokeWidth=1.5))
        d_label(d, cx, btn_cy - 2, labels[i], anchor="middle",
                fs=7, bold=True, color=D_ORG_STR)
        d_label(d, cx, MB - 14,
                f'X={mm2in(bx_mm)}', anchor="middle", fs=6.5, color="#374151")

    d_line(d, ML + EW + 4, btn_cy, ML + EW + 14, btn_cy)
    d_label(d, ML + EW + 16, btn_cy - 3,
            f'Y={mm2in(72)}  Drill: {mm2in(19)} (3/4")', anchor="start", fs=6.5, color="#374151")

    # Width dimension
    dim_y = MB + EH + 14
    d_arrow(d, ML, dim_y, ML + EW, dim_y)
    d_arrow(d, ML + EW, dim_y, ML, dim_y)
    d_label(d, ML + EW/2, dim_y + 5,
            f'{mm2in(158)}', anchor="middle", fs=7.5, bold=True, color=D_TEXT)

    # Height dimension
    d_arrow(d, ML - 14, MB, ML - 14, MB + EH)
    d_arrow(d, ML - 14, MB + EH, ML - 14, MB)
    d_label(d, ML - 18, MB + EH/2,
            f'{mm2in(90)}', anchor="end", fs=7.5, bold=True, color=D_TEXT)

    d_label(d, W/2, MB + EH + 36,
            'Front Panel (Large Enclosure)  —  Drilling Layout  (dimensions in inches)',
            anchor="middle", fs=8, bold=True, color=D_TEXT)
    return d

def diag_side_panel_large():
    """Scaled 2.8 pts/mm. Larger enclosure side: 158 x 60 mm."""
    SC = 2.8
    ML = 32; MB = 28
    EW = 158 * SC
    EH = 60  * SC
    W  = int(EW + ML * 2 + 0.5)
    H  = int(EH + MB * 2 + 0.5)
    d  = Drawing(W, H)

    d.add(Rect(0, 0, W, H, fillColor=hx("#FAFAFA"),
               strokeColor=None))

    d.add(Rect(ML, MB, EW, EH, rx=5, ry=5,
               fillColor=hx("#F8FAFC"),
               strokeColor=hx("#374151"), strokeWidth=2))

    # USB hole: center X=79mm (centered on 158), Y=50mm from top
    ux = ML + 79 * SC
    uy = MB + (60 - 50) * SC   # Y from top=50mm → from bottom=10mm
    UR = 5 * SC
    d.add(Circle(ux, uy, UR,
                 fillColor=hx(D_GREEN_FILL),
                 strokeColor=hx(D_GREEN_STR), strokeWidth=1.5))
    d_label(d, ux, uy - 1, "USB", anchor="middle", fs=7, bold=True,
            color=D_GREEN_STR)

    d_label(d, ux, MB - 14,
            f'X={mm2in(79)} (centred)', anchor="middle", fs=7, color="#374151")
    d_line(d, ML + EW + 4, uy, ML + EW + 14, uy)
    d_label(d, ML + EW + 16, uy - 3,
            f'Y={mm2in(50)}  Drill: {mm2in(10)} (3/8")', anchor="start", fs=6.5, color="#374151")

    # Width dimension
    top_y = MB + EH + 12
    d_arrow(d, ML, top_y, ML + EW, top_y)
    d_arrow(d, ML + EW, top_y, ML, top_y)
    d_label(d, ML + EW/2, top_y + 5,
            f'{mm2in(158)}', anchor="middle", fs=7.5, bold=True, color=D_TEXT)

    # Height dimension
    d_arrow(d, ML - 14, MB, ML - 14, MB + EH)
    d_arrow(d, ML - 14, MB + EH, ML - 14, MB)
    d_label(d, ML - 18, MB + EH/2,
            f'{mm2in(60)}', anchor="end", fs=7.5, bold=True, color=D_TEXT)

    d_label(d, W/2, H - 10,
            'Side Panel (Large Enclosure)  —  USB Charging Port  (dimensions in inches)',
            anchor="middle", fs=8, bold=True, color=D_TEXT)
    return d

# ── Diagram 7: Display Mounting Cross-Section ────────────────────────────────
def diag_display_mount():
    """Cross-section showing how the display mounts behind the acrylic window."""
    W, H = 468, 260
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=hx("#FAFAFA"),
               strokeColor=hx("#E5E7EB"), strokeWidth=0.5))

    d_label(d, W/2, H - 10, "Display Mounting  —  Cross-Section (not to scale)",
            anchor="middle", fs=9, bold=True, color=D_TEXT)

    # --- Enclosure lid (thick horizontal bar) ---
    LID_X = 60;  LID_W = 350;  LID_H = 24
    LID_Y = 155
    d.add(Rect(LID_X, LID_Y, LID_W, LID_H, rx=2, ry=2,
               fillColor=hx("#D1D5DB"), strokeColor=hx("#6B7280"), strokeWidth=1.5))
    d_label(d, LID_X + LID_W/2, LID_Y + LID_H/2 - 1,
            "ENCLOSURE LID", anchor="middle", fs=8, bold=True, color="#374151")

    # --- Cutout hole in lid ---
    CUT_X = 155;  CUT_W = 160
    # Draw the cutout as a gap — two lid pieces with space between
    d.add(Rect(LID_X, LID_Y, CUT_X - LID_X, LID_H, rx=0, ry=0,
               fillColor=hx("#D1D5DB"), strokeColor=hx("#6B7280"), strokeWidth=1.5))
    d.add(Rect(CUT_X + CUT_W, LID_Y, LID_X + LID_W - CUT_X - CUT_W, LID_H, rx=0, ry=0,
               fillColor=hx("#D1D5DB"), strokeColor=hx("#6B7280"), strokeWidth=1.5))
    # Cutout opening
    d.add(Rect(CUT_X, LID_Y, CUT_W, LID_H, rx=0, ry=0,
               fillColor=hx("#FAFAFA"), strokeColor=hx("#6B7280"),
               strokeWidth=1, strokeDashArray=[3,2]))

    # --- Acrylic sheet on outside (top of lid) ---
    ACR_OVERHANG = 20  # extends past cutout on each side
    ACR_X = CUT_X - ACR_OVERHANG;  ACR_W = CUT_W + 2 * ACR_OVERHANG
    ACR_H = 8;  ACR_Y = LID_Y + LID_H
    d.add(Rect(ACR_X, ACR_Y, ACR_W, ACR_H, rx=1, ry=1,
               fillColor=hx("#DBEAFE"), strokeColor=hx("#2563EB"), strokeWidth=1.5))
    d_label(d, ACR_X + ACR_W/2, ACR_Y + ACR_H/2 - 1,
            "CLEAR ACRYLIC (2mm)", anchor="middle", fs=7, bold=True, color="#1D4ED8")

    # --- Silicone sealant blobs between acrylic and lid ---
    for sx in [CUT_X - ACR_OVERHANG/2, CUT_X + CUT_W + ACR_OVERHANG/2]:
        d.add(Circle(sx, ACR_Y, 4,
                     fillColor=hx("#FDE68A"), strokeColor=hx("#D97706"), strokeWidth=1))
    d_label(d, CUT_X - ACR_OVERHANG/2 - 30, ACR_Y + 12,
            "silicone sealant", anchor="middle", fs=6.5, color="#92400E")
    d_label(d, CUT_X + CUT_W + ACR_OVERHANG/2 + 30, ACR_Y + 12,
            "silicone sealant", anchor="middle", fs=6.5, color="#92400E")

    # --- Display glass (just below lid, inside the cutout) ---
    GLASS_H = 6;  GLASS_Y = LID_Y - GLASS_H
    GLASS_X = CUT_X + 5;  GLASS_W = CUT_W - 10
    d.add(Rect(GLASS_X, GLASS_Y, GLASS_W, GLASS_H, rx=1, ry=1,
               fillColor=hx("#A7F3D0"), strokeColor=hx("#059669"), strokeWidth=1))
    d_label(d, GLASS_X + GLASS_W/2, GLASS_Y + GLASS_H/2 - 1,
            "DISPLAY GLASS", anchor="middle", fs=6.5, bold=True, color="#065F46")

    # --- Display PCB (below glass) ---
    PCB_H = 12;  PCB_Y = GLASS_Y - PCB_H
    PCB_X = CUT_X - 15;  PCB_W = CUT_W + 30  # PCB wider than viewable area
    d.add(Rect(PCB_X, PCB_Y, PCB_W, PCB_H, rx=1, ry=1,
               fillColor=hx("#16A34A"), strokeColor=hx("#15803D"), strokeWidth=1.5))
    d_label(d, PCB_X + PCB_W/2, PCB_Y + PCB_H/2 - 1,
            "DISPLAY PCB", anchor="middle", fs=7, bold=True, color="#FFFFFF")

    # --- M2 standoffs (two pillars from lid down to PCB) ---
    SO_W = 8;  SO_H = GLASS_H + PCB_H + 4  # gap between lid and PCB bottom
    for so_x in [PCB_X + 8, PCB_X + PCB_W - 8 - SO_W]:
        so_y = PCB_Y - 4
        d.add(Rect(so_x, so_y, SO_W, LID_Y - so_y, rx=1, ry=1,
                   fillColor=hx("#FEF3C7"), strokeColor=hx("#D97706"), strokeWidth=1))
        # Screw head on PCB side
        d.add(Circle(so_x + SO_W/2, so_y, 3,
                     fillColor=hx("#78716C"), strokeColor=hx("#57534E"), strokeWidth=1))

    d_label(d, PCB_X + 12, PCB_Y - 14,
            "M2 standoff", anchor="middle", fs=6.5, bold=True, color="#92400E")
    d_label(d, PCB_X + PCB_W - 12, PCB_Y - 14,
            "M2 standoff", anchor="middle", fs=6.5, bold=True, color="#92400E")

    # --- Labels with arrows ---
    # "OUTSIDE (shower)" label at top
    d_label(d, W/2, ACR_Y + ACR_H + 18,
            "OUTSIDE (shower side)", anchor="middle", fs=8, bold=True, color="#374151")
    d.add(Line(W/2 - 50, ACR_Y + ACR_H + 12, W/2 + 50, ACR_Y + ACR_H + 12,
               strokeColor=hx("#9CA3AF"), strokeWidth=0.5))

    # "INSIDE (electronics)" label at bottom
    d_label(d, W/2, PCB_Y - 28,
            "INSIDE (electronics side)", anchor="middle", fs=8, bold=True, color="#374151")
    d.add(Line(W/2 - 50, PCB_Y - 22, W/2 + 50, PCB_Y - 22,
               strokeColor=hx("#9CA3AF"), strokeWidth=0.5))

    # Dimension: standoff height
    dim_x = PCB_X - 20
    d.add(Line(dim_x, PCB_Y, dim_x, LID_Y,
               strokeColor=hx("#DC2626"), strokeWidth=1))
    d.add(Line(dim_x - 4, PCB_Y, dim_x + 4, PCB_Y,
               strokeColor=hx("#DC2626"), strokeWidth=1))
    d.add(Line(dim_x - 4, LID_Y, dim_x + 4, LID_Y,
               strokeColor=hx("#DC2626"), strokeWidth=1))
    d_label(d, dim_x - 4, (PCB_Y + LID_Y)/2,
            "standoff", anchor="end", fs=6.5, color="#DC2626")
    d_label(d, dim_x - 4, (PCB_Y + LID_Y)/2 - 10,
            "height", anchor="end", fs=6.5, color="#DC2626")

    # Key/legend at bottom
    d_label(d, 20, 30,
            "1. Cut window in lid  2. Glue acrylic to outside with silicone",
            anchor="start", fs=7, color=D_SUB)
    d_label(d, 20, 18,
            "3. Screw M2 standoffs into lid  4. Mount display PCB onto standoffs",
            anchor="start", fs=7, color=D_SUB)
    d_label(d, 20, 6,
            "Adjust standoff height so glass presses gently against acrylic (no air gap)",
            anchor="start", fs=7, bold=True, color="#DC2626")

    return d

# =============================================================================
# STORY
# =============================================================================
def build_story():
    E = []

    # ── COVER ─────────────────────────────────────────────────────────────────
    E += [
        sp(1.0),
        banner("  DIY SHOWER MUSIC CONTROLLER", bg=DARK_BG, fg=ACCENT, size=20),
        sp(0.15),
        Paragraph("Step-by-Step Build Guide", STYLES["subtitle"]),
        Paragraph(
            "ESP32  |  ILI9341 TFT Display  |  Spotify API  |  IP65 Enclosure",
            S("cov2", fontSize=10,
              textColor=colors.HexColor("#888888"), alignment=TA_CENTER)),
        sp(0.4), hr(ACCENT, 2), sp(0.3),
        Paragraph("Contents", STYLES["h1"]),
    ]
    for num, sec in [
        ("1",  "Parts List & Tools"),
        ("2",  "How It Works"),
        ("3",  "Power Saving — Auto-Dim & Deep Sleep"),
        ("4",  "Boot-Time WiFi Setup Portal"),
        ("5",  "Spotify API Setup"),
        ("6",  "Arduino IDE & Library Setup"),
        ("7",  "Wiring Diagram"),
        ("8",  "Project File Structure & Key Config"),
        ("9",  "Enclosure Drilling Layout"),
        ("10", "Assembly Instructions"),
        ("11", "Mounting & Final Setup"),
        ("12", "Troubleshooting"),
    ]:
        E.append(Paragraph(f"<b>{num}.</b>  {sec}", STYLES["toc"]))
    E.append(PageBreak())

    # ── SECTION 1 — PARTS ─────────────────────────────────────────────────────
    E += [Paragraph("1. Parts List & Tools", STYLES["h1"]), hr()]

    E.append(Paragraph("Electronics", STYLES["h2"]))
    E.append(parts_table([
        ["Component",        "Specification",                                      "~Cost"],
        ["ESP32 Dev Board",  "Any 38-pin ESP32 (WROOM / WROVER)",                 "$8"],
        ["TFT Display",      "2.8\" ILI9341V 240x320 SPI IPS (capacitive touch)", "$10"],
        ["LiPo Battery",     "EEMB 3.7V 2000mAh 103454 — JST connector",         "$12"],
        ["Charge Module",    "TP4056 1A with over-discharge protection",           "$4"],
        ["3.3V Regulator",   "Buck-boost (e.g. Pololu S7V8F3) — required for battery power", "$5"],
        ["Push Buttons",     "16mm IP67 Momentary — 19mm thread (x3)",            "$10"],
        ["Resistors",        "100KΩ through-hole (x2) — battery voltage divider", "$1"],
        ["Misc",             "Jumper wires, solder, heat-shrink tubing",           "$5"],
    ], [1.8*inch, 3.3*inch, 0.7*inch]))
    E.append(sp())

    E.append(Paragraph("Enclosure & Mounting", STYLES["h2"]))
    E.append(parts_table([
        ["Component",           "Specification",                                     "~Cost"],
        ["Enclosure",           "Otdorpatio IP65 ABS — 115 x 90 x 55mm",            "$15"],
        ["Clear Acrylic Sheet", "2mm thick — cut to 60 x 46mm for display window",  "$5"],
        ["Command Strips",      "Large picture-hanging strips (5lb rated)",          "$6"],
        ["Silicone Sealant",    "Clear — seal all cutouts after assembly",           "$5"],
    ], [1.8*inch, 3.3*inch, 0.7*inch]))
    E.append(sp())

    E.append(Paragraph("Tools Required", STYLES["h2"]))
    E.append(parts_table([
        ["Tool",                                 "Purpose"],
        ["Rotary tool (Dremel) + cutting disc",  "Cut rectangular display window"],
        ["Step drill bit set (includes 19mm)",   "Drill button holes"],
        ["Needle file set",                      "Clean up cut edges"],
        ["Multimeter",                           "Verify battery polarity before connecting"],
        ["Soldering iron + solder",              "Secure wire connections"],
        ["Masking tape + marker",                "Mark cut lines on enclosure"],
        ["Small flathead screwdriver",           "Button nut and JST connector work"],
    ], [3.0*inch, 3.5*inch]))
    E.append(PageBreak())

    # ── SECTION 2 — HOW IT WORKS ──────────────────────────────────────────────
    E += [Paragraph("2. How It Works", STYLES["h1"]), hr()]
    E.append(Paragraph(
        "The ESP32 connects to your home WiFi and polls the Spotify Web API every "
        "8 seconds to fetch the currently playing track. The album art, song title, "
        "artist, progress bar, and battery level are shown on the 320x240 TFT display. "
        "The three physical buttons send HTTPS requests to Spotify to control playback. "
        "The firmware is split across 13 files for maintainability — all loaded "
        "automatically by the Arduino IDE from the same sketch folder.",
        STYLES["body"]))
    E.append(sp(0.08))

    E.append(Paragraph("Display Layout", STYLES["h2"]))
    E.append(parts_table([
        ["Region",          "Content"],
        ["Status bar (top)","NOW PLAYING / PAUSED label, battery icon, WiFi strength bars"],
        ["Art area",        "150×150 px album art (decoded from 300×300 JPEG, scaled 2×)"],
        ["Track name",      "Song title — auto-scrolling marquee if too long to fit"],
        ["Artist / Album",  "Artist name and album, truncated with '..' if needed"],
        ["Progress bar",    "Filled bar with dot + elapsed / total times"],
        ["Button bar (btm)","PREV / PLAY-PAUSE / NEXT labels"],
    ], [1.6*inch, 4.9*inch]))
    E.append(sp(0.08))

    E.append(Paragraph("Remote Logging via Telnet", STYLES["h2"]))
    E.append(Paragraph(
        "All log output is mirrored to a telnet server on port 23. Connect from "
        "any machine on the same network to watch logs in real time — no USB cable needed. "
        "Timestamps show wall-clock time synced from NTP (falls back to uptime before sync).",
        STYLES["body"]))
    E.append(code_block(
        "  # Connect from Mac / Linux:\n"
        "  telnet shower-music.local\n"
        "\n"
        "  # Or by static IP (set STATIC_IP_OCTETS in config.h):\n"
        "  telnet <your-static-ip>\n"
        "\n"
        "  # Example log output:\n"
        "  [10:04:06.005][I][BATT] 3.88V (73%)\n"
        "  [10:04:11.598][I][API]  TLS connected in 399 ms\n"
        "  [10:04:12.210][I][ART]  Downloading... (heap=148320 free)\n"
        "  [10:04:14.881][I][ART]  Got 41820 bytes"
    ))
    E.append(sp(0.08))

    E.append(Paragraph("OTA Firmware Updates", STYLES["h2"]))
    E.append(Paragraph(
        "After the first USB flash, all subsequent updates can be pushed over WiFi. "
        "In Arduino IDE select: Tools → Port → Network Ports → shower-music.local. "
        "Then upload normally. An optional OTA password can be set in secrets.h.",
        STYLES["body"]))
    E.append(sp(0.1))
    E.append(diag_system_overview())
    E.append(sp(0.1))
    E.append(info_box([
        "NOTE: Spotify playback control (skip/pause) requires Spotify Premium.",
        "The currently-playing display works on Spotify Free.",
    ], bg=colors.HexColor("#FFF7ED"), border=WARN))
    E.append(PageBreak())

    # ── SECTION 3 — POWER SAVING ──────────────────────────────────────────────
    E += [Paragraph("3. Power Saving — Auto-Dim & Deep Sleep", STYLES["h1"]), hr()]
    E.append(Paragraph(
        "The firmware uses a two-stage idle power-down to maximise battery life. "
        "Both stages require that nothing is currently playing — active playback "
        "keeps the display alive indefinitely.",
        STYLES["body"]))
    E.append(sp(0.05))

    E.append(Paragraph("Stage 1 — Auto-Dim (30 seconds)", STYLES["h2"]))
    E.append(Paragraph(
        "After 30 seconds of no button presses and no active playback, the backlight "
        "turns off and the ILI9341 is sent a Display-OFF command. The ESP32 and WiFi "
        "remain fully active. Any button press instantly wakes the screen and triggers "
        "a full redraw.",
        STYLES["body"]))
    E.append(sp(0.05))

    E.append(Paragraph("Stage 2 — Deep Sleep (5 minutes, battery only)", STYLES["h2"]))
    E.append(Paragraph(
        "After 5 minutes of inactivity the ESP32 enters deep sleep, drawing ~10 µA. "
        "Deep sleep only fires on battery power — on USB-C the device stays dimmed "
        "indefinitely. Press the PLAY button to wake from deep sleep.",
        STYLES["body"]))
    E.append(sp(0.05))
    E.append(parts_table([
        ["State",                         "Current Draw", "2000 mAh Battery Life"],
        ["Active (WiFi on, display on)",   "~220 mA",     "~9 hours"],
        ["Dimmed (display off, WiFi on)",  "~80 mA",      "~25 hours"],
        ["Deep Sleep",                     "~0.01 mA",    "~22,000 hours"],
    ], [2.5*inch, 1.5*inch, 2.5*inch]))
    E.append(sp(0.05))
    E.append(Paragraph(
        "Timeouts are set in config.h and can be changed without touching any other file:",
        STYLES["note"]))
    E.append(code_block(
        "  DIM_TIMEOUT_MS    30 000   // 30 s idle -> backlight off\n"
        "  SLEEP_TIMEOUT_MS  300 000  // 5 min idle -> deep sleep\n"
        "  LONG_PRESS_MS     2 000    // hold PLAY -> immediate sleep"
    ))
    E.append(info_box([
        "Tip: Long-press PLAY for 2 seconds to sleep immediately mid-shower.",
        "On USB power the device never deep-sleeps — only dims after 30 s.",
        "Music playing? Neither dim nor sleep will fire while a track is active.",
    ], bg=colors.HexColor("#F0FDF4"), border=ACCENT2))
    E.append(PageBreak())

    # ── SECTION 4 — WIFI SETUP PORTAL ────────────────────────────────────────
    E += [Paragraph("4. Boot-Time WiFi Setup Portal", STYLES["h1"]), hr()]
    E.append(Paragraph(
        "The device includes a captive-portal configuration mode so you can change "
        "WiFi credentials or the Spotify refresh token without recompiling and "
        "re-flashing the firmware. Saved values survive reboots and deep sleep "
        "and override the compiled-in defaults from secrets.h.",
        STYLES["body"]))
    E.append(sp(0.08))

    E.append(Paragraph("How to Enter Setup Mode", STYLES["h2"]))
    for step in [
        "Power off the device (unplug USB or long-press PLAY to sleep first)",
        "Hold the PLAY button down while powering on",
        "Keep holding for 5 seconds — the display shows 'Setup Mode'",
        "Release PLAY",
        "The device starts a WiFi access point named:  shower-music-setup",
    ]:
        E.append(Paragraph(f"  {step}", STYLES["note"]))
    E.append(sp(0.08))

    E.append(Paragraph("Connecting and Configuring", STYLES["h2"]))
    for step in [
        "On your phone or laptop, join the WiFi network:  shower-music-setup  (no password)",
        "Open a browser and navigate to the IP shown on the display (usually 192.168.4.1)",
        "Fill in your WiFi SSID and password",
        "Optionally paste a new Spotify refresh token (leave blank to keep the current one)",
        "Tap 'Save & reboot' — the device restarts and joins your network",
    ]:
        E.append(Paragraph(f"  {step}", STYLES["note"]))
    E.append(sp(0.08))

    E.append(Paragraph("Exiting the Portal", STYLES["h2"]))
    E.append(parts_table([
        ["Action",                       "How"],
        ["Save changes & reboot",        "Tap 'Save & reboot' in the browser"],
        ["Exit without saving",          "Tap 'Exit without saving' in the browser"],
        ["Physical escape",              "Hold PREV button for 3 seconds — reboots without saving"],
        ["Factory reset credentials",    "Tap 'Clear saved credentials & reboot' — reverts to secrets.h defaults"],
    ], [2.2*inch, 4.3*inch]))
    E.append(sp(0.08))
    E.append(info_box([
        "Saved values are stored in ESP32 flash (NVS) under the 'shower' namespace.",
        "Keys: wifi_ssid, wifi_pass, sp_refresh.  Volume and battery-low warning",
        "are also persisted so they survive reboots and deep sleep.",
    ], bg=colors.HexColor("#EFF6FF"), border=ACCENT))
    E.append(PageBreak())

    # ── SECTION 5 — SPOTIFY API ───────────────────────────────────────────────
    E += [Paragraph("5. Spotify API Setup", STYLES["h1"]), hr()]
    for title, body in [
        ("Step 1 — Create a Developer App",
         "Go to developer.spotify.com/dashboard and log in with your Spotify account. "
         "Click 'Create App'. Name it anything (e.g. 'Shower Remote'). "
         "Set the Redirect URI to: http://127.0.0.1:8888/callback  "
         "(use 127.0.0.1, not localhost — Spotify's dashboard does not accept localhost)"),
        ("Step 2 — Get Your Credentials",
         "After creating the app, click 'Settings'. Copy your CLIENT ID and "
         "CLIENT SECRET — you will need both in the code."),
        ("Step 3 — Get a Refresh Token",
         "Run the one-time Python script below on your computer. It opens a browser, "
         "asks you to log in to Spotify once, then caches a refresh token that the "
         "ESP32 will use automatically from then on — no re-login ever needed."),
    ]:
        E.append(KeepTogether([
            Paragraph(title, STYLES["h3"]),
            Paragraph(body, STYLES["body"]),
            sp(0.05),
        ]))

    E.append(Paragraph("One-Time Token Script — run on your computer", STYLES["h2"]))
    E.append(Paragraph(
        "The repository includes get_token.py which handles the full OAuth flow. "
        "Install the dependency once, set your credentials as environment variables, "
        "then run the script — it opens a browser, you approve, and the refresh token "
        "is printed to the terminal. The full source is in the repository.",
        STYLES["body"]))
    E.append(code_block(
        "  pip install spotipy\n"
        "  export SPOTIFY_CLIENT_ID=your_client_id\n"
        "  export SPOTIFY_CLIENT_SECRET=your_client_secret\n"
        "  python3 get_token.py"
    ))
    E.append(Paragraph(
        "Copy the printed REFRESH_TOKEN value into secrets.h as SECRET_REFRESH_TOKEN. "
        "You only need to do this once — the ESP32 auto-refreshes every 50 minutes.",
        STYLES["note"]))
    E.append(PageBreak())

    # ── SECTION 6 — ARDUINO IDE ───────────────────────────────────────────────
    E += [Paragraph("6. Arduino IDE & Library Setup", STYLES["h1"]), hr()]

    E.append(Paragraph("Add ESP32 Board Support", STYLES["h2"]))
    for step in [
        "Open Arduino IDE 2.x  ->  File  ->  Preferences",
        "In 'Additional boards manager URLs' paste:",
        "  https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json",
        "Go to Tools  ->  Board  ->  Boards Manager",
        "Search 'esp32' and install the Espressif Systems package (3.x or later)",
        "Select: Tools  ->  Board  ->  ESP32 Arduino  ->  'ESP32 Dev Module'",
    ]:
        E.append(Paragraph(f"  {step}", STYLES["note"]))
    E.append(sp())

    E.append(Paragraph("Required Libraries  (Tools -> Library Manager)", STYLES["h2"]))
    E.append(parts_table([
        ["Library",          "Source",           "Purpose"],
        ["TFT_eSPI",         "Library Manager",  "Drive the ILI9341 display over SPI"],
        ["ArduinoJson",      "Library Manager",  "Parse Spotify API JSON responses"],
        ["TJpg_Decoder",     "Library Manager",  "Decode JPEG album art (by Bodmer)"],
        ["WiFiClientSecure", "Built-in (ESP32)", "HTTPS/TLS requests to Spotify"],
        ["ArduinoOTA",       "Built-in (ESP32)", "Over-the-air firmware updates"],
        ["Preferences",      "Built-in (ESP32)", "Persist WiFi creds, volume, token in flash"],
        ["WebServer",        "Built-in (ESP32)", "Serve the boot-time WiFi setup portal"],
    ], [2.0*inch, 2.0*inch, 2.5*inch]))
    E.append(sp())

    E.append(Paragraph("Configure TFT_eSPI  (REQUIRED)", STYLES["h2"]))
    E.append(Paragraph(
        "After installing TFT_eSPI, open the file at "
        "Documents/Arduino/libraries/TFT_eSPI/User_Setup.h and make the three changes below.",
        STYLES["body"]))
    E.append(sp(0.1))
    E.append(Paragraph("Change 1 — Driver (already correct by default, verify it is set):", STYLES["h3"]))
    E.append(code_block(
        "#define ILI9341_DRIVER   // this line must be uncommented — all others commented out"
    ))
    E.append(sp(0.1))
    E.append(Paragraph("Change 2 — Pin numbers (comment out the NodeMCU block, uncomment the ESP32 block):", STYLES["h3"]))
    E.append(code_block(
        "// Comment OUT these NodeMCU lines:\n"
        "//#define TFT_MISO  PIN_D6\n"
        "//#define TFT_MOSI  PIN_D7\n"
        "//#define TFT_SCLK  PIN_D5\n"
        "//#define TFT_CS    PIN_D8\n"
        "//#define TFT_DC    PIN_D3\n"
        "//#define TFT_RST   PIN_D4\n"
        "\n"
        "// Uncomment THESE ESP32 lines:\n"
        "#define TFT_MISO 19\n"
        "#define TFT_MOSI 23\n"
        "#define TFT_SCLK 18\n"
        "#define TFT_CS   15\n"
        "#define TFT_DC    2\n"
        "#define TFT_RST   4"
    ))
    E.append(sp(0.1))
    E.append(Paragraph("Change 3 — SPI frequency (faster rendering on ESP32):", STYLES["h3"]))
    E.append(code_block(
        "// Change from:\n"
        "#define SPI_FREQUENCY  27000000\n"
        "\n"
        "// To:\n"
        "#define SPI_FREQUENCY  40000000"
    ))
    E.append(PageBreak())

    # ── SECTION 7 — WIRING ────────────────────────────────────────────────────
    E += [Paragraph("7. Wiring Diagram", STYLES["h1"]), hr()]

    # Arduino pinout image
    E += image_block("arduino_pinout.jpeg",   # project-images/arduino_pinout.jpeg
                     "ESP32 Dev Board Pin Reference — use this to locate GPIO pins on your board",
                     max_width_in=4.0)
    E.append(sp(0.1))

    E.append(Paragraph("ESP32  <->  ILI9341 TFT Display", STYLES["h2"]))
    E.append(parts_table([
        ["Display Pin", "ESP32 Pin",  "Notes"],
        ["VCC",   "5V or 3.3V", "Match whichever label is on your module's VCC pin"],
        ["GND",   "GND",        "Common ground"],
        ["CS",    "GPIO 15",    "Chip Select"],
        ["RESET", "GPIO 4",     "Reset"],
        ["DC",    "GPIO 2",     "Data / Command select"],
        ["MOSI",  "GPIO 23",    "SPI data line"],
        ["SCK",   "GPIO 18",    "SPI clock"],
        ["LED",   "GPIO 32",    "Backlight — firmware-controlled (HIGH=on). Held LOW during deep sleep."],
        ["MISO",  "GPIO 19",    "Optional — only needed if reading from display"],
    ], [1.1*inch, 1.1*inch, 4.3*inch]))
    E.append(sp())

    E.append(Paragraph("ESP32  <->  Buttons  (all use INPUT_PULLUP — other leg to GND)", STYLES["h2"]))
    E.append(parts_table([
        ["Button", "ESP32 Pin", "Single Tap",         "Double Tap",    "Long Press (2 s)"],
        ["PREV",  "GPIO 13",   "Previous track",      "Volume  -10%",  "—"],
        ["PLAY",  "GPIO 27",   "Play / Pause toggle", "—",             "Deep sleep"],
        ["NEXT",  "GPIO 14",   "Next track",          "Volume +10%",   "—"],
    ], [0.8*inch, 1.0*inch, 1.6*inch, 1.3*inch, 1.8*inch]))
    E.append(sp(0.06))
    E.append(info_box([
        "Boot-time portal: hold PLAY while powering on for 5 s to enter WiFi setup mode.",
        "Wake from deep sleep: press PLAY (the only RTC-capable wakeup pin in use).",
    ], bg=colors.HexColor("#EFF6FF"), border=ACCENT))
    E.append(sp())
    E.append(sp())

    E.append(Paragraph("Power Circuit  (Battery + TP4056 + Regulator)", STYLES["h2"]))
    E.append(Paragraph(
        "The TP4056 outputs 4.2V at full charge, which drops as the battery discharges. "
        "The ESP32's onboard regulator (AMS1117) needs at least 4.3V input to produce "
        "stable 3.3V — so a 3.3V buck-boost regulator is required between the TP4056 "
        "and the ESP32's 3V3 pin. This bypasses the onboard regulator and provides "
        "stable 3.3V across the full battery range (3.0V-4.2V).",
        STYLES["body"]))
    E.append(sp(0.05))
    E.append(parts_table([
        ["Connection",        "From",              "To",              "Notes"],
        ["Battery +",         "LiPo red wire",     "TP4056 B+",       "Verify polarity with multimeter first"],
        ["Battery -",         "LiPo black wire",   "TP4056 B-",       "Common ground"],
        ["TP4056 → Reg +",    "TP4056 OUT+",       "Regulator VIN",   "Raw battery voltage (3.0V-4.2V)"],
        ["TP4056 → Reg -",    "TP4056 OUT-",       "Regulator GND",   "Common ground"],
        ["Reg → ESP32",       "Regulator VOUT",    "ESP32 3V3 pin",   "Stable 3.3V — bypasses onboard regulator"],
        ["Ground",            "Regulator GND",     "ESP32 GND",       "Common ground"],
        ["Batt ADC divider",  "TP4056 OUT+",       "100KΩ → GPIO 33 → 100KΩ → GND",
         "Voltage divider halves battery voltage for ESP32 ADC (max 3.3V)"],
        ["Charge port",       "TP4056 onboard USB", "TP4056 IN+ / IN-",
         "Plug a USB cable directly into the TP4056 to charge"],
    ], [1.1*inch, 1.4*inch, 1.7*inch, 2.3*inch]))
    E.append(sp(0.06))
    E.append(info_box([
        "Battery ADC: wire BAT+ → 100KΩ resistor → GPIO 33 → 100KΩ resistor → GND.",
        "The divider halves the battery voltage (4.2V max → 2.1V) so it stays within",
        "the ESP32 ADC range (0-3.3V). The firmware multiplies the reading by 2.",
        "Voltage below 2.5V on GPIO 33 = no battery detected (USB-only power).",
    ], bg=colors.HexColor("#F5F3FF"), border=colors.HexColor("#7C3AED")))
    E.append(sp(0.1))

    E.append(info_box([
        "Why a regulator? The LiPo outputs 3.0V-4.2V. The ESP32 3V3 pin needs",
        "exactly 3.3V. A buck-boost regulator steps voltage up or down as needed,",
        "giving stable 3.3V across the full discharge curve. Without it, the ESP32",
        "will brown out before the battery is empty, or receive >3.6V at full charge.",
    ], bg=colors.HexColor("#F5F3FF"), border=colors.HexColor("#7C3AED")))
    E.append(sp(0.05))
    E.append(info_box([
        "Charging Port: The USB port is physically part of the TP4056 module.",
        "You do not need to wire anything extra — simply plug a USB cable",
        "directly into the TP4056 board to charge the battery.",
    ], bg=colors.HexColor("#F0F4F8"), border=colors.HexColor("#90A4C8")))
    E.append(sp(0.05))
    E.append(info_box([
        "CRITICAL — Battery Polarity: Before connecting the LiPo, probe the bare",
        "wires with a multimeter. Red wire must read positive (+3.7V). JST connectors",
        "have no polarity standard — connecting backwards WILL damage the TP4056.",
    ], bg=colors.HexColor("#FFF1F2"), border=colors.HexColor("#EF4444")))
    E.append(sp(0.1))

    # Charge port pinout image
    E += image_block("charge_port_pinout.jpeg",   # project-images/charge_port_pinout.jpeg
                     "TP4056 Module — USB port is the built-in connector on the board edge")
    E.append(sp(0.1))

    E.append(Paragraph("Full Wiring Block Overview", STYLES["h2"]))
    E.append(diag_wiring_block())
    E.append(PageBreak())

    # ── SECTION 8 — FILE STRUCTURE & CONFIG ──────────────────────────────────
    import re
    E += [Paragraph("8. Project File Structure & Key Config", STYLES["h1"]), hr()]
    E.append(Paragraph(
        "The sketch is split across 13 files in a single folder. Arduino IDE loads "
        "all .ino files automatically — just open spotify-controller.ino and upload. "
        "The two files you will edit most often are secrets.h (credentials) and "
        "config.h (pins, timing, IP address, timezone).",
        STYLES["body"]))
    E.append(sp(0.08))

    E.append(Paragraph("File Overview", STYLES["h2"]))
    E.append(parts_table([
        ["File",                     "Purpose"],
        ["spotify-controller.ino",   "Entry point: globals, setup(), loop()"],
        ["battery.ino",              "ADC sampling, low-pass filter, percentage with hysteresis"],
        ["buttons.ino",              "Non-blocking state machine: debounce, single/double-tap, long-press"],
        ["display.ino",              "Unified redraw(), art display, marquee, dim/wake, progress bar"],
        ["persist.ino",              "Preferences (NVS flash) wrapper: volume, battery-low flag"],
        ["power.ino",                "enterDeepSleep(), OTA setup (ArduinoOTA)"],
        ["spotify.ino",              "Spotify HTTPS client: auth, now-playing, commands, album art"],
        ["telnet.ino",               "TelnetLogger sink: mirrors Serial + WiFi log stream on port 23"],
        ["web_config.ino",           "Boot-time SoftAP config portal (WiFi + token change)"],
        ["config.h",                 "All compile-time tunables: pins, timings, IP, timezone"],
        ["secrets.h",                "Credentials (gitignored): WiFi, Spotify client ID/secret/token, OTA password"],
        ["state.h",                  "extern declarations for all globals; cross-file forward declarations"],
        ["logger.h",                 "LOGI/LOGW/LOGE/LOGD macros with NTP wall-clock timestamps"],
    ], [2.1*inch, 4.4*inch]))
    E.append(sp(0.1))

    # ---- secrets.h template ----
    E.append(Paragraph("secrets.h — Template (fill in your values)", STYLES["h2"]))
    E.append(info_box([
        "This file is gitignored. Never commit real credentials.",
        "After the first flash you can update WiFi/token via the boot portal (Section 4).",
    ], bg=colors.HexColor("#FFF7ED"), border=WARN))
    E.append(sp(0.06))
    E.append(code_block(
        '  #pragma once\n'
        '  #define SECRET_WIFI_SSID       "Your_WiFi_Name"\n'
        '  #define SECRET_WIFI_PASSWORD   "Your_WiFi_Password"\n'
        '  #define SECRET_CLIENT_ID       "your_spotify_client_id"\n'
        '  #define SECRET_CLIENT_SECRET   "your_spotify_client_secret"\n'
        '  #define SECRET_REFRESH_TOKEN   "your_spotify_refresh_token"\n'
        '  #define SECRET_OTA_PASSWORD    ""   // leave blank to disable OTA password'
    ))
    E.append(sp(0.1))

    # ---- config.h key tunables ----
    E.append(Paragraph("config.h — Key Tunables", STYLES["h2"]))
    E.append(Paragraph(
        "All compile-time tunables live in config.h. This is the only file you need "
        "to touch for hardware or network changes. The full file is in the repository.",
        STYLES["body"]))
    E.append(sp(0.06))
    E.append(parts_table([
        ["Define",               "Default",           "What it controls"],
        ["PIN_PREV / PLAY / NEXT","13 / 27 / 14",     "Button GPIO numbers"],
        ["PIN_BL",               "32",                "Display backlight GPIO (HIGH=on)"],
        ["PIN_BATT",             "33",                "Battery ADC pin (via 100K/100K divider)"],
        ["DIM_TIMEOUT_MS",       "30 000",            "Idle ms before backlight off"],
        ["SLEEP_TIMEOUT_MS",     "300 000",           "Idle ms before deep sleep (battery only)"],
        ["LONG_PRESS_MS",        "2 000",             "Hold PLAY this long to sleep immediately"],
        ["POLL_MS",              "8 000",             "Spotify API polling interval"],
        ["BATT_SMOOTH_ALPHA",    "0.08",              "Low-pass filter weight for battery ADC"],
        ["BATT_PCT_HYSTERESIS",  "2",                 "Min % change to update displayed battery level"],
        ["USE_STATIC_IP",        "1",                 "Set to 0 to use DHCP instead"],
        ["STATIC_IP_OCTETS",     "—",                 "Your device's static LAN IP address"],
        ["TIMEZONE",             "CST6CDT,…",         "POSIX TZ string — sets log timestamps"],
        ["HOSTNAME",             "shower-music",      "mDNS name used for OTA and telnet"],
        ["WATCHDOG_TIMEOUT_S",   "30",                "WDT seconds — reboot if loop() hangs"],
    ], [2.0*inch, 1.3*inch, 3.2*inch]))
    E.append(sp(0.08))
    E.append(info_box([
        "Timezone strings: find yours at github.com/nayarsystems/posix_tz_db",
        "Examples: US Eastern = EST5EDT,M3.2.0,M11.1.0  |  US Pacific = PST8PDT,M3.2.0,M11.1.0",
        "         London = GMT0BST,M3.5.0/1,M10.5.0  |  UTC = UTC0",
    ], bg=colors.HexColor("#EFF6FF"), border=ACCENT))
    E.append(PageBreak())

    # ── SECTION 9 — DRILLING ──────────────────────────────────────────────────
    E += [Paragraph("9. Enclosure Drilling Layout", STYLES["h1"]), hr()]
    E.append(Paragraph(
        "Apply masking tape before marking. All measurements are from the top-left "
        "corner of each panel face. Drill a 3–4mm pilot hole before each 19mm hole "
        "to stop the bit walking.",
        STYLES["body"]))
    E.append(sp(0.1))

    E.append(Paragraph("Front Panel", STYLES["h2"]))
    E.append(diag_front_panel())
    E.append(sp(0.15))

    E.append(Paragraph("Side Panel  (USB charging port)", STYLES["h2"]))
    E.append(diag_side_panel())
    E.append(sp(0.1))

    E.append(PageBreak())
    E.append(Paragraph("Large Enclosure  (6.22 × 3.54 × 2.36 in)", STYLES["h2"]))
    E.append(Paragraph(
        "If you opted for the larger 158 × 90 × 60 mm enclosure, use these drilling "
        "layouts instead. The extra width lets the buttons spread further apart for a "
        "more comfortable reach, and the additional depth makes wiring much easier.",
        STYLES["body"]))
    E.append(sp(0.1))

    E.append(Paragraph("Front Panel  (Large)", STYLES["h2"]))
    E.append(diag_front_panel_large())
    E.append(sp(0.15))

    E.append(Paragraph("Side Panel  (Large — USB charging port)", STYLES["h2"]))
    E.append(diag_side_panel_large())
    E.append(sp(0.1))

    E.append(info_box([
        "Tip: Cut the display window by drilling a 10mm starter hole inside each",
        "corner, then use the Dremel to cut between them along your marked lines.",
        "File all edges smooth before test-fitting the acrylic window.",
    ], bg=colors.HexColor("#F0FDF4"), border=ACCENT2))
    E.append(PageBreak())

    # ── SECTION 10 — ASSEMBLY ─────────────────────────────────────────────────
    E += [Paragraph("10. Assembly Instructions", STYLES["h1"]), hr()]
    for title, body in [
        ("Step 1 - Dry Fit Everything",
         "Before cutting anything, lay all components inside the open enclosure. "
         "Confirm the display PCB, ESP32, battery, and TP4056 all fit with room "
         "for wiring. Mark component positions with a pencil."),
        ("Step 2 - Prepare the Enclosure",
         "Apply masking tape to front and side panels. Transfer the measurements "
         "from Section 8. Drill button holes with a 19mm step bit at slow speed. "
         "Cut the display window with the Dremel. Drill the USB hole on the side. "
         "File all edges smooth. Test-fit all components."),
        ("Step 3 - Verify Battery Polarity",
         "BEFORE connecting anything: set multimeter to DC voltage. Touch red probe "
         "to battery red wire, black probe to black wire. Should read ~+3.7V. If "
         "negative, pop the JST pin out with a screwdriver and swap the wires."),
        ("Step 4 - Wire the Power Circuit",
         "Solder the battery JST connector to TP4056 B+ and B-. "
         "Solder a wire from TP4056 OUT+ to ESP32 VIN. "
         "Solder TP4056 OUT- to ESP32 GND. "
         "Mount the TP4056 so its USB port aligns with the side panel hole."),
        ("Step 5 - Wire the Display",
         "Solder short jumper wires to the display module pins. "
         "Route to the ESP32 following Section 6. Keep wires as short as possible. "
         "Double-check VCC matches your module label (3.3V or 5V)."),
        ("Step 6 - Wire the Buttons",
         "Insert all three buttons through the 19mm front panel holes and secure "
         "each with its nut. Solder one leg to its GPIO pin, other leg to GND. "
         "Cover all joints with heat-shrink tubing."),
        ("Step 7 - Flash the Code",
         "Fill in your WiFi credentials, Spotify Client ID, Client Secret, and Refresh Token "
         "in the sketch. Plug the ESP32 into your computer via USB. "
         "In Arduino IDE go to Tools -> Port and select the port that appears "
         "(e.g. /dev/cu.usbserial-XXXX on Mac). "
         "Click the Upload button (the right-arrow icon) — do NOT use the Debug button, "
         "which requires a separate JTAG hardware debugger. "
         "Once uploaded, open Tools -> Serial Monitor at 115200 baud to verify "
         "WiFi connects and Spotify polling works. Test all three buttons and the "
         "long-press sleep function before sealing the enclosure."),
        ("Step 8 - Mount Display Behind Acrylic Window",
         "Cut a piece of clear acrylic to ~70 x 55mm (must be larger than the lid cutout "
         "by 5-8mm on each side). Apply marine-grade silicone sealant around the outside "
         "edge of the cutout and press the acrylic onto it — the acrylic sits on the "
         "OUTSIDE of the lid like a window pane on a frame. Let the silicone cure 24 hours. "
         "Then screw M2 standoffs (8-10mm tall) into the lid from the inside, matching "
         "the display PCB's mounting holes. Mount the display face-up onto the standoffs "
         "so the glass presses gently against the acrylic — no air gap, or you'll get "
         "condensation fog. Seal button holes and USB port with silicone as well. "
         "See the cross-section diagram below."),
        ("Step 9 - Final Assembly & Close",
         "Arrange components inside: battery flat at the bottom, TP4056 and ESP32 "
         "behind the display. Secure boards with double-sided foam tape. "
         "Close the enclosure lid and tighten all screws. "
         "Connect USB power to boot and run a full test before mounting."),
    ]:
        E.append(KeepTogether([
            banner(title, bg=LIGHT_BG, fg=ACCENT2, size=10),
            sp(0.04),
            Paragraph(body, STYLES["body"]),
            sp(0.08),
        ]))

    # Display mounting cross-section diagram
    E.append(sp(0.15))
    E.append(Paragraph("Display Mounting Detail", STYLES["h2"]))
    E.append(diag_display_mount())
    E.append(sp(0.1))
    E.append(info_box([
        "Standoff height: Measure from the display PCB mounting hole surface to",
        "the top of the glass, then subtract your lid thickness. Typical: 8-10mm.",
        "The goal is gentle contact between glass and acrylic — no air gap.",
    ], bg=colors.HexColor("#FFF7ED"), border=WARN))
    E.append(sp(0.1))
    E.append(info_box([
        "Parts needed: 4x M2 standoffs (8-10mm), 4x M2 screws, 4x M2 nuts,",
        "clear acrylic sheet (2mm thick), marine-grade silicone sealant.",
    ], bg=colors.HexColor("#F0F4F8"), border=colors.HexColor("#90A4C8")))
    E.append(PageBreak())

    # ── SECTION 11 — MOUNTING ─────────────────────────────────────────────────
    E += [Paragraph("11. Mounting & Final Setup", STYLES["h1"]), hr()]

    E.append(Paragraph("Mounting on Tile", STYLES["h2"]))
    for step in [
        "Clean the tile surface with rubbing alcohol and let dry completely",
        "Apply Command large picture-hanging strips to the back of the enclosure",
        "Position just outside the shower spray zone — within arm's reach",
        "Press firmly against tile for 30 seconds",
        "Wait 1 hour before testing (strips need time to bond)",
    ]:
        E.append(Paragraph(f"  * {step}", STYLES["body"]))
    E.append(sp())

    E.append(Paragraph("Daily Use", STYLES["h2"]))
    for step in [
        "Open Spotify on your phone and start playing music",
        "Display shows album art + current track within ~10 seconds of boot",
        "PREV / NEXT — single tap to skip tracks",
        "PREV / NEXT — double tap (within 300 ms) to adjust volume ±10%",
        "PLAY — short press to play/pause",
        "PLAY — hold 2 seconds to enter deep sleep immediately",
        "Display auto-dims after 30 s of inactivity (press any button to wake)",
        "Device auto-sleeps after 5 min idle on battery (press PLAY to wake)",
        "Charge via the USB port on the side (red LED = charging, green = full)",
        "Change WiFi or Spotify token: hold PLAY while powering on for 5 s",
        "Push firmware OTA: Arduino IDE → Tools → Port → shower-music.local",
        "View live logs: telnet shower-music.local  (or telnet <your-static-ip> — see STATIC_IP_OCTETS in config.h)",
    ]:
        E.append(Paragraph(f"  * {step}", STYLES["body"]))
    E.append(PageBreak())

    # ── SECTION 12 — TROUBLESHOOTING ─────────────────────────────────────────
    E += [Paragraph("12. Troubleshooting", STYLES["h1"]), hr()]
    E.append(parts_table([
        ["Problem",                           "Likely Cause",                   "Fix"],
        ["Display stays blank",               "TFT_eSPI misconfigured",         "Re-check User_Setup.h driver and pin numbers"],
        ["Display shows garbled lines",       "Wrong SPI pins",                 "Confirm TFT_CS/DC/RST/MOSI/SCK all match wiring"],
        ["WiFi won't connect",                "Wrong creds or 5GHz band",       "ESP32 is 2.4GHz only — check SSID/password in secrets.h or portal"],
        ["Spotify auth error 401",            "Expired refresh token",          "Re-run token script or use boot portal (Section 4) to update token"],
        ["Buttons don't respond",             "Wrong pin or loose wire",        "Confirm GPIO numbers in config.h match your wiring"],
        ["Boot loop on button press",         "Watchdog timeout during TLS",    "Verify WATCHDOG_TIMEOUT_S >= 30 in config.h"],
        ["Album art missing / 'Too large'",   "JPEG exceeds buffer or no heap", "Check telnet log for Content-Length vs ART_BUF_SIZE (90000)"],
        ["Album art 'Connect failed'",        "Two TLS sessions collide",       "Already fixed: firmware drops API session before art download"],
        ["Battery icon not shown on wake",    "redraw() not firing",            "Already fixed: setup() calls redraw() unconditionally after boot"],
        ["Battery % drops fast",              "WiFi TX ADC noise",              "Lower BATT_SMOOTH_ALPHA / raise BATT_PCT_HYSTERESIS in config.h"],
        ["'Battery critical' on USB power",   "Divider reads near 0V",          "Verify BATT_USB_THRESHOLD_V = 2.5 in config.h"],
        ["Can't reach setup portal URL",      "SoftAP not ready",               "Wait 5s after 'Setup Mode' appears on screen; try the IP shown on display"],
        ["Can't skip tracks",                 "Spotify Free account",           "Playback control requires Spotify Premium"],
        ["Long press won't sleep",            "LONG_PRESS_MS too high",         "Reduce LONG_PRESS_MS in config.h (default 2000 ms)"],
        ["Device won't wake from sleep",      "Wrong wakeup pin",               "Only PLAY (GPIO 27) wakes from deep sleep — use that button"],
        ["TP4056 hot during charge",          "Normal up to ~40°C",             "If too hot to touch, check battery is undamaged"],
        ["Logs show '^' timestamp prefix",    "NTP not yet synced",             "Normal for first ~2s after WiFi connect; disappears once NTP replies"],
        ["OTA upload not found",              "mDNS not resolving",             "Try IP directly: Tools → Port → enter your static IP (STATIC_IP_OCTETS in config.h) manually"],
    ], [1.7*inch, 1.7*inch, 3.1*inch]))
    E.append(sp(0.2))
    E.append(hr(ACCENT2))
    E.append(Paragraph(
        "Good luck with the build!  Estimated build time: 3-5 hours.",
        S("final", fontSize=11, textColor=colors.HexColor("#555555"),
          alignment=TA_CENTER)))

    return E


# =============================================================================
def main():
    doc = SimpleDocTemplate(
        OUTPUT, pagesize=letter,
        leftMargin=0.75*inch, rightMargin=0.75*inch,
        topMargin=0.75*inch,  bottomMargin=0.75*inch,
        title="Shower Music Controller — Build Guide",
    )
    doc.build(build_story())
    print(f"PDF saved: {OUTPUT}")

if __name__ == "__main__":
    main()
