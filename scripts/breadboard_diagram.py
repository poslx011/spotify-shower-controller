#!/usr/bin/env python3
"""breadboard_diagram.py  v5 — Two breadboards end-to-end (short sides touching).
ESP32 top pins in BB1 row j, bottom pins in BB2 row a.  Power rails in the middle.

Output: docs/breadboard_wiring.jpg  (one directory up from this scripts/ folder)
Run:    python3 scripts/breadboard_diagram.py
Deps:   pip install cairosvg Pillow  (cairosvg also needs cairo system library)
"""

import os
_HERE   = os.path.dirname(os.path.abspath(__file__))   # scripts/
_ROOT   = os.path.dirname(_HERE)                        # repo root
JPG_OUT = os.path.join(_ROOT, "docs", "breadboard_wiring.jpg")
CW, CH = 1800, 1420

_els = []
def _a(s): _els.append(s)

def rect(x,y,w,h,fill='none',stroke='none',sw=1,rx=0):
    _a(f'<rect x="{round(x)}" y="{round(y)}" width="{round(w)}" height="{round(h)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" rx="{rx}"/>')

def txt(x,y,s,sz=11,fill='#1F2937',anchor='start',bold=False,rotate=0,italic=False):
    fw='bold' if bold else 'normal'; fs='italic' if italic else 'normal'
    tr=f' transform="rotate({rotate} {round(x)} {round(y)})"' if rotate else ''
    _a(f'<text x="{round(x)}" y="{round(y)}" font-size="{sz}" fill="{fill}" text-anchor="{anchor}" font-weight="{fw}" font-style="{fs}" font-family="Arial,Helvetica,sans-serif"{tr}>{s}</text>')

def wire(pts,color,w=2,dash=''):
    d=' L '.join(f'{round(x)},{round(y)}' for x,y in pts)
    da=f' stroke-dasharray="{dash}"' if dash else ''
    _a(f'<path d="M {d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{da}/>')

def dot(cx,cy,r,fill,stroke='none',sw=1):
    _a(f'<circle cx="{round(cx)}" cy="{round(cy)}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def group(s): _a(f'\n<!-- {s} -->')

C = {
    'pwr':'#EF4444','gnd':'#374151','cs':'#F97316','dc':'#CA8A04',
    'rst':'#EC4899','sck':'#3B82F6','miso':'#9333EA','mosi':'#16A34A',
    'btn':'#0D9488','vin':'#991B1B','led':'#D97706','reg':'#7C3AED',
    'batt':'#F59E0B',
}
DIM = '#94A3B8'

# ── Breadboard geometry ──────────────────────────────────────────────────────
PITCH = 11        # px per hole
COLS  = 40        # columns per board
BB_W  = COLS * PITCH + 55            # ~495 px  (long dimension, along columns)
BB_X  = 50

def board_ys(by):
    """Return row / rail y-positions for a board whose top edge is at y=by."""
    yt  = by + 18                     # top power rail
    ya  = by + 40                     # row a
    gap = ya + 4*PITCH + 20           # center gap
    yf  = ya + 4*PITCH + 26           # row f
    yj  = yf + 4*PITCH               # row j
    yb_ = yj + 18                     # bottom power rail
    return dict(
        top=yt,
        a=ya, b=ya+PITCH, c=ya+2*PITCH, d=ya+3*PITCH, e=ya+4*PITCH,
        gap=gap,
        f=yf, g=yf+PITCH, h=yf+2*PITCH, i=yf+3*PITCH, j=yj,
        bot=yb_,
    )

BB1_Y = 95
b1    = board_ys(BB1_Y)
BB_H1 = b1['bot'] + 12 - BB1_Y       # visual height of board
BB2_Y = BB1_Y + BB_H1 + 10           # small visual gap between boards
b2    = board_ys(BB2_Y)
BB_H2 = b2['bot'] + 12 - BB2_Y

def col_x(c):
    return BB_X + 28 + c * PITCH

# ── Draw one breadboard ──────────────────────────────────────────────────────
def draw_board(bx, by, bh, ys, label):
    rect(bx, by, BB_W, bh, fill='#F5E6C8', stroke='#C8A96E', sw=2, rx=6)
    # Top power rail (+)
    rect(bx+14, ys['top']-7, BB_W-28, 14, fill='#FEE2E2', stroke='#EF4444', sw=1, rx=3)
    txt(bx+20, ys['top']+3, '+', 8, '#EF4444', bold=True)
    txt(bx+BB_W-26, ys['top']+3, '+', 8, '#EF4444', bold=True)
    # Bottom power rail (−)
    rect(bx+14, ys['bot']-7, BB_W-28, 14, fill='#E5E7EB', stroke='#374151', sw=1, rx=3)
    txt(bx+20, ys['bot']+3, '−', 8, '#374151', bold=True)
    txt(bx+BB_W-26, ys['bot']+3, '−', 8, '#374151', bold=True)
    # Center gap
    _a(f'<line x1="{bx+14}" y1="{round(ys["gap"])}" x2="{bx+BB_W-14}" y2="{round(ys["gap"])}" '
        f'stroke="#C8A96E" stroke-width="1.5" stroke-dasharray="4,3"/>')
    # Row labels + holes
    for rl in 'abcdefghij':
        yy = ys[rl]
        txt(bx+6, yy+3.5, rl, 7.5, '#78716C')
        txt(bx+BB_W-4, yy+3.5, rl, 7.5, '#78716C', anchor='end')
    for c in range(COLS):
        hx = col_x(c)
        for rl in 'abcdefghij':
            dot(hx, ys[rl], 2.5, '#D4A843', stroke='#8B6914', sw=0.5)
        dot(hx, ys['top'], 2.5, '#D4A843', stroke='#8B6914', sw=0.5)
        dot(hx, ys['bot'], 2.5, '#D4A843', stroke='#8B6914', sw=0.5)
    txt(bx + BB_W//2, by - 8, label, 9, '#78716C', anchor='middle', italic=True)

group('Breadboards')
draw_board(BB_X, BB1_Y, BB_H1, b1, 'Breadboard 1  (top)')
draw_board(BB_X, BB2_Y, BB_H2, b2, 'Breadboard 2  (bottom)')
# Move BB2 label below the board (the default one above gets hidden by ESP32)
txt(BB_X + BB_W//2, BB2_Y + BB_H2 + 10, 'Breadboard 2  (bottom)', 9, '#78716C', anchor='middle', italic=True)

# Join label — off to the right side so it doesn't clash with ESP32
txt(BB_X + BB_W + 4, (BB1_Y + BB_H1 + BB2_Y)//2 + 4,
    '\u2190 boards touching \u2014 power rails in middle',
    7, '#A8A29E', italic=True)

# ── ESP32 chip ───────────────────────────────────────────────────────────────
# Both pin rows share the SAME column positions (directly across from each other)
ESP_COL = 10      # first pin column

L_PINS = [                                          # BB1 row j  (top side, left→right)
    ('VIN', None,''),('GND','gnd','\u2212btn'),
    ('D13','btn','PREV'),('D12',None,''),('D14','btn','NEXT'),
    ('D27','btn','PLAY'),('D26',None,''),('D25',None,''),
    ('D33',None,''),('D32',None,''),('D35','batt','BATT_V'),('D34',None,''),
    ('VN', None,''),('VP', None,''),('EN', None,''),
]
R_PINS = [                                          # BB2 row a  (bottom side, left→right)
    ('3V3','pwr','\u2190REG'),('GND','gnd','\u2212disp'),
    ('D15','cs','LCD_CS'),('D2','dc','LCD_RS'),('D4','rst','LCD_RST'),
    ('RX2',None,''),('TX2',None,''),('D5',None,''),
    ('D18','sck','SCK'),('D19','miso','MISO'),
    ('D21',None,''),('RX0',None,''),('TX0',None,''),
    ('D22',None,''),('D23','mosi','MOSI'),
]

pin_x = [col_x(ESP_COL + i) for i in range(15)]

# ESP32 body rectangle — spans from just above BB1 row j to just below BB2 row a
EBX1 = pin_x[0]  - 8
EBX2 = pin_x[-1] + 8
EBY1 = b1['j']   - 12
EBY2 = b2['a']   + 12

group('ESP32')
rect(EBX1, EBY1, EBX2-EBX1, EBY2-EBY1, fill='#1C3557', stroke='#0F2442', sw=2, rx=5)

# USB port (left end)
USB_W, USB_H = 22, 30
rect(EBX1 - USB_W, (EBY1+EBY2)//2 - USB_H//2, USB_W, USB_H,
     fill='#374151', stroke='#1F2937', sw=1.5, rx=3)
txt(EBX1 - USB_W//2, (EBY1+EBY2)//2 + 4, 'USB', 7, '#D1D5DB', anchor='middle', bold=True)

# Chip labels
MCX = (EBX1 + EBX2) // 2
MCY = (EBY1 + EBY2) // 2
txt(MCX, MCY - 8, 'ESP32', 14, '#60A5FA', anchor='middle', bold=True)
txt(MCX, MCY + 8, 'DevKit V1', 8, '#93C5FD', anchor='middle')

# ── Pin dots and labels ──────────────────────────────────────────────────────
# Top pins — BB1 row j
for i, (lbl, ck, note) in enumerate(L_PINS):
    col = C[ck] if ck else DIM
    x = pin_x[i]
    dot(x, b1['j'], 4, col, stroke='white', sw=1)
    s = lbl + (f'/{note}' if note else '')
    # Use wire colour for active pins, near-black for unused — readable on tan background
    txt(x+3, b1['g']+2, s, 7, col if ck else '#1F2937', rotate=-60)

# Bottom pins — BB2 row a
for i, (lbl, ck, note) in enumerate(R_PINS):
    col = C[ck] if ck else DIM
    x = pin_x[i]
    dot(x, b2['a'], 4, col, stroke='white', sw=1)
    s = lbl + (f'/{note}' if note else '')
    txt(x+3, b2['g'], s, 7, col if ck else '#1F2937', rotate=60)

# ── Buttons in BB1 rows a-c ─────────────────────────────────────────────────
group('Buttons')
BTNS = [('PREV','D13', 2, 1), ('PLAY','D27', 5, 6), ('NEXT','D14', 4, 11)]
#        name,  gpio,  L_PINS idx, start column

for name, gpio, lpin_idx, scol in BTNS:
    ck  = L_PINS[lpin_idx][1]
    col = C[ck]
    bx_ = col_x(scol)
    by_ = b1['a'] - 8
    bw_ = col_x(scol + 3) - bx_
    bh_ = b1['c'] - b1['a'] + 18
    rect(bx_-4, by_, bw_+8, bh_, fill='#F0FDF4', stroke='#16A34A', sw=1.5, rx=4)
    dot(col_x(scol+1), b1['b'], 8, '#BBF7D0', stroke='#16A34A', sw=2)
    txt(col_x(scol+1), b1['b']+3.5, name, 7.5, '#065F46', anchor='middle', bold=True)
    txt(col_x(scol+1), b1['c']+14, gpio, 7, '#374151', anchor='middle')

    # Signal wire: button col → BB1 top rail → ESP32 col → row g
    # (row g is in the f-j group, electrically connected to ESP32 pin at row j,
    #  and is ABOVE the ESP32 body so the hole is accessible)
    sig_x = col_x(scol + 1)
    esp_x = pin_x[lpin_idx]
    dot(sig_x, b1['a'], 3.5, col, stroke='white', sw=1)
    wire([(sig_x, b1['a']), (sig_x, b1['top']),
          (esp_x, b1['top']), (esp_x, b1['g'])], col, w=1.8)
    dot(esp_x, b1['g'], 3.5, col, stroke='white', sw=1)

    # GND leg: button col → BB1 bottom rail (−)
    # For cols under the ESP32 (≥ ESP_COL), reroute left to accessible rail
    dot(sig_x, b1['c'], 3.5, C['gnd'], stroke='white', sw=1)
    if scol + 1 >= ESP_COL:
        # NEXT button center col is under ESP32 — route left to col 9 then down
        wire([(sig_x, b1['c']), (col_x(9), b1['c']),
              (col_x(9), b1['bot'])], C['gnd'], w=1.8)
        dot(col_x(9), b1['bot'], 3.5, C['gnd'], stroke='white', sw=1)
    else:
        wire([(sig_x, b1['c']), (sig_x, b1['bot'])], C['gnd'], w=1.8)

# ESP32 GND pin (L_PINS[1]) → BB1 bottom rail
# Start at row g (accessible, in f-j group → connected to pin at row j)
# Route left to col 8 (outside ESP32), then down to bottom rail
gnd_x = pin_x[1]
wire([(gnd_x, b1['g']), (col_x(8), b1['g']),
      (col_x(8), b1['bot'])], C['gnd'], w=1.8)
dot(col_x(8), b1['bot'], 3.5, C['gnd'], stroke='white', sw=1)
txt(col_x(8) - 14, b1['bot'] + 14, 'GND rail', 7, C['gnd'], anchor='middle', bold=True)

# ── TFT Display (external — female-to-male jumper wires from BB2) ────────────
group('Display')
BB_RIGHT = BB_X + BB_W
DX  = BB_RIGHT + 30
DY0 = 60
DW  = 230
DISP = [
    ('VCC',      'pwr',  DY0+80),
    ('GND',      'gnd',  DY0+103),
    ('LCD_CS',   'cs',   DY0+126),
    ('LCD_RST',  'rst',  DY0+149),
    ('LCD_RS',   'dc',   DY0+172),
    ('SDI(MOSI)','mosi', DY0+195),
    ('SCK',      'sck',  DY0+218),
    ('LED',      'led',  DY0+241),
    ('SDO(MISO)','miso', DY0+264),
]
DH = DISP[-1][2] - DY0 + 36
rect(DX, DY0, DW, DH, fill='#EFF6FF', stroke='#3B82F6', sw=2, rx=8)
txt(DX+DW//2, DY0+22, '2.8\u2033 ILI9341', 13, '#1E40AF', anchor='middle', bold=True)
txt(DX+DW//2, DY0+39, 'TFT Display', 11, '#3B82F6', anchor='middle')
txt(DX+DW//2, DY0+54, '(female-to-male jumper wires)', 8.5, '#6B7280', anchor='middle', italic=True)
for pname, ck, yy in DISP:
    dot(DX-6, yy, 5, C[ck], stroke='white', sw=1)
    txt(DX+10, yy+4, pname, 10, C[ck], bold=True)

# ── Display wiring: BB2 → lanes → display ────────────────────────────────────
LANE_X_START = BB_RIGHT + 4
LANE_GAP     = 10

#  (R_PIN idx, lane#, DISP idx, dash)
RWIRES = [
    (0,  0, 0, ''),          # 3V3   → VCC
    (1,  1, 1, ''),          # GND   → GND
    (2,  2, 2, ''),          # D15   → LCD_CS
    (4,  3, 3, ''),          # D4    → LCD_RST   (was index 5, now 4)
    (3,  4, 4, ''),          # D2    → LCD_RS/DC
    (14, 5, 5, ''),          # D23   → MOSI      (was index 15, now 14)
    (8,  6, 6, ''),          # D18   → SCK       (was index 9, now 8)
    (9,  7, 8, '6,3'),       # D19   → MISO      (was index 10, now 9)
]
for pi, li, di, dash in RWIRES:
    ck  = R_PINS[pi][1]
    col = C[ck]
    px  = pin_x[pi]
    lx  = LANE_X_START + li * LANE_GAP
    dy  = DISP[di][2]
    # ESP32 pin is at BB2 row a; rows a-b are under the ESP32 body.
    # Start wire at row c (first accessible hole, still in a-e group → same net).
    wire([(px, b2['c']), (px, b2['e']),
          (lx, b2['e']), (lx, dy), (DX-6, dy)], col, dash=dash)
    dot(px, b2['c'], 3.5, col, stroke='white', sw=1)

# LED fork: branch off the 3V3 lane to LED pin
l0x   = LANE_X_START
vcc_y = DISP[0][2]
led_y = DISP[7][2]
fx    = l0x - 7
dot(l0x, vcc_y, 4, C['led'])
wire([(l0x, vcc_y), (fx, vcc_y), (fx, led_y), (DX-6, led_y)], C['led'], w=1.8, dash='5,3')

# ── VCC + LED callout bracket (right of display box) ─────────────────────────
# Explains that both pins share the same 3.3V source
BKX  = DX + DW + 8          # bracket x position
BKM  = (vcc_y + led_y) // 2 # midpoint between VCC and LED pins
_a(f'<line x1="{BKX}" y1="{vcc_y}" x2="{BKX}" y2="{led_y}" '
   f'stroke="{C["led"]}" stroke-width="1.5"/>')
_a(f'<line x1="{BKX}" y1="{vcc_y}" x2="{BKX+5}" y2="{vcc_y}" '
   f'stroke="{C["led"]}" stroke-width="1.5"/>')
_a(f'<line x1="{BKX}" y1="{led_y}" x2="{BKX+5}" y2="{led_y}" '
   f'stroke="{C["led"]}" stroke-width="1.5"/>')
txt(BKX+8, BKM-13, 'VCC and LED both need 3.3V.', 8, C['led'], bold=True)
txt(BKX+8, BKM+1,  'On the breadboard: plug both', 8, '#374151')
txt(BKX+8, BKM+13, 'wires into the same row as the', 8, '#374151')
txt(BKX+8, BKM+25, 'ESP32 3V3 pin (BB2 rows c\u2013e).', 8, '#374151')

# 3V3 pin → BB2 top power rail (for distribution)
# b2['top'] at col 10 is under the ESP32 body.
# Exit via row c (accessible a-e hole), route RIGHT to col 29 (just outside ESP32),
# then UP to the top rail at col 29.
RAIL3V3_X = col_x(29)
pwr_x = pin_x[0]
# Dashed — only needed for battery build (skip when testing via USB)
wire([(pwr_x, b2['c']), (RAIL3V3_X, b2['c']),
      (RAIL3V3_X, b2['top'])], C['pwr'], w=1.8, dash='5,3')
dot(RAIL3V3_X, b2['top'], 4, C['pwr'], stroke='white', sw=1)
txt(RAIL3V3_X + 6, b2['top'] - 8, '3V3 rail', 7, C['pwr'], bold=True)
txt(RAIL3V3_X + 6, b2['top'] + 4, '(battery build only)', 6, '#6B7280', italic=True)

# GND pin (R_PINS[1]) → BB2 bottom rail
# b2['a'] and b2['b'] are under the ESP32 body; b2['c'] is accessible.
gnd_r_x = pin_x[1]
wire([(gnd_r_x, b2['c']), (gnd_r_x, b2['bot'])], C['gnd'], w=1.8)
dot(gnd_r_x, b2['bot'], 4, C['gnd'], stroke='white', sw=1)
txt(gnd_r_x + 6, b2['bot'] + 14, 'GND rail', 7, C['gnd'], bold=True)

# ── Battery ADC: D35 → voltage divider stub ──────────────────────────────────
group('Battery ADC')
batt_pin_x = pin_x[10]  # D35
# Wire from D35 row g up to row e, right to col 30, then up to top rail area with label
# Row g is accessible (f-j group, connected to ESP32 at row j)
BATT_ROUTE_COL = 30
dot(batt_pin_x, b1['g'], 3.5, C['batt'], stroke='white', sw=1)
wire([(batt_pin_x, b1['g']), (batt_pin_x, b1['f']),
      (col_x(BATT_ROUTE_COL), b1['f']),
      (col_x(BATT_ROUTE_COL), b1['top'] - 14)],
     C['batt'], w=1.8)
dot(col_x(BATT_ROUTE_COL), b1['top'] - 14, 4, C['batt'], stroke='white', sw=1)
txt(col_x(BATT_ROUTE_COL) + 6, b1['top'] - 18,
    '\u2192 Voltage Divider midpoint', 7, C['batt'], bold=True)
txt(col_x(BATT_ROUTE_COL) + 6, b1['top'] - 8,
    '(see circuit below)', 6, '#6B7280', italic=True)

# ── 3.3V Buck-Boost Regulator ────────────────────────────────────────────────
group('Regulator')
RX  = DX
RY0 = DY0 + DH + 24
RW  = 230
RH  = 80
rect(RX, RY0, RW, RH, fill='#F5F3FF', stroke='#7C3AED', sw=2, rx=8)
txt(RX+RW//2, RY0+18, '3.3V Buck-Boost Regulator', 12, '#5B21B6', anchor='middle', bold=True)
txt(RX+RW//2, RY0+33, 'TPS63020 module', 9, '#7C3AED', anchor='middle')
txt(RX+RW//2, RY0+46, '(skip for USB-powered testing)', 8, '#6B7280', anchor='middle', italic=True)

# Regulator pins — dots ON the box edges with labels inside
# Bottom edge: VIN (left), GND (right) — coming from TP4056
REG_VIN_X = RX + 50
REG_GND_X = RX + RW - 50
REG_BOT_Y = RY0 + RH
dot(REG_VIN_X, REG_BOT_Y, 5, C['vin'], stroke='white', sw=1.5)
txt(REG_VIN_X, REG_BOT_Y - 10, 'VIN', 8, C['vin'], anchor='middle', bold=True)
dot(REG_GND_X, REG_BOT_Y, 5, C['gnd'], stroke='white', sw=1.5)
txt(REG_GND_X, REG_BOT_Y - 10, 'GND', 8, C['gnd'], anchor='middle', bold=True)

# Left edge: VOUT — going to ESP32 3V3
REG_VOUT_Y = RY0 + RH - 20
dot(RX, REG_VOUT_Y, 5, C['reg'], stroke='white', sw=1.5)
txt(RX + 12, REG_VOUT_Y + 4, 'VOUT', 8, C['reg'], bold=True)

# Regulator VOUT → BB2 3V3 rail at col 29 (accessible, outside ESP32 body)
REG_LANE = LANE_X_START + 8 * LANE_GAP
wire([(RX, REG_VOUT_Y), (REG_LANE, REG_VOUT_Y),
      (REG_LANE, b2['top']), (RAIL3V3_X, b2['top'])],
     C['reg'], w=1.8, dash='6,3')

# ── TP4056 ───────────────────────────────────────────────────────────────────
group('TP4056')
TX  = RX
TY0 = RY0 + RH + 40
TW  = RW
TH  = 100
rect(TX, TY0, TW, TH, fill='#ECFDF5', stroke='#10B981', sw=2, rx=8)
txt(TX+TW//2, TY0+18, 'TP4056', 13, '#065F46', anchor='middle', bold=True)
txt(TX+TW//2, TY0+33, 'Charge Module', 9, '#10B981', anchor='middle')
txt(TX+TW//2, TY0+50, 'USB IN \u2014 plug cable', 8, '#6B7280', anchor='middle', italic=True)
txt(TX+TW//2, TY0+62, 'in directly to charge', 8, '#6B7280', anchor='middle', italic=True)

# Top edge: OUT+ (left), OUT- (right) — going UP to regulator
TP_OUTP_X = TX + 50
TP_OUTM_X = TX + TW - 50
TP_TOP_Y  = TY0
dot(TP_OUTP_X, TP_TOP_Y, 5, C['vin'], stroke='white', sw=1.5)
txt(TP_OUTP_X, TP_TOP_Y + 16, 'OUT+', 8, C['vin'], anchor='middle', bold=True)
dot(TP_OUTM_X, TP_TOP_Y, 5, C['gnd'], stroke='white', sw=1.5)
txt(TP_OUTM_X, TP_TOP_Y + 16, 'OUT\u2212', 8, C['gnd'], anchor='middle', bold=True)

# Bottom edge: B+ (left), B- (right) — going DOWN to battery
TP_BP_X = TX + 50
TP_BM_X = TX + TW - 50
TP_BOT_Y = TY0 + TH
dot(TP_BP_X, TP_BOT_Y, 5, '#DC2626', stroke='white', sw=1.5)
txt(TP_BP_X, TP_BOT_Y - 10, 'B+', 8, '#DC2626', anchor='middle', bold=True)
dot(TP_BM_X, TP_BOT_Y, 5, C['gnd'], stroke='white', sw=1.5)
txt(TP_BM_X, TP_BOT_Y - 10, 'B\u2212', 8, C['gnd'], anchor='middle', bold=True)

# Wires from TP4056 OUT pins → Regulator VIN/GND pins
wire([(TP_OUTP_X, TP_TOP_Y), (TP_OUTP_X, (TP_TOP_Y + REG_BOT_Y)//2),
      (REG_VIN_X, (TP_TOP_Y + REG_BOT_Y)//2), (REG_VIN_X, REG_BOT_Y)],
     C['vin'], w=2)
wire([(TP_OUTM_X, TP_TOP_Y), (TP_OUTM_X, (TP_TOP_Y + REG_BOT_Y)//2),
      (REG_GND_X, (TP_TOP_Y + REG_BOT_Y)//2), (REG_GND_X, REG_BOT_Y)],
     C['gnd'], w=2)

# ── Resettable Fuse (PTC) ────────────────────────────────────────────────────
group('Resettable Fuse')
FX  = TX
FY0 = TY0 + TH + 30
FW  = TW
FH  = 56
rect(FX, FY0, FW, FH, fill='#FFF1F2', stroke='#FB7185', sw=2, rx=8)
txt(FX+FW//2, FY0+16, 'Resettable Fuse (PTC)', 11, '#BE123C', anchor='middle', bold=True)
txt(FX+FW//2, FY0+30, '500mA polyfuse - auto-resets', 8, '#FB7185', anchor='middle')
txt(FX+FW//2, FY0+42, 'In series on BAT+ wire', 8, '#6B7280', anchor='middle', italic=True)

# Top edge: wire coming from TP4056 B+
FUSE_IN_X  = FX + 50
FUSE_OUT_X = FX + FW - 50
dot(FUSE_IN_X, FY0, 5, C['vin'], stroke='white', sw=1.5)
txt(FUSE_IN_X, FY0 + 14, 'IN', 7, C['vin'], anchor='middle', bold=True)
txt(FUSE_IN_X - 28, FY0 + 4, '\u2191 TP4056', 7, '#6B7280', anchor='end')

# Bottom edge: wire going to Battery B+
dot(FUSE_IN_X, FY0 + FH, 5, '#DC2626', stroke='white', sw=1.5)
txt(FUSE_IN_X, FY0 + FH - 10, 'OUT', 7, '#DC2626', anchor='middle', bold=True)
txt(FUSE_IN_X - 28, FY0 + FH - 4, '\u2193 BAT+', 7, '#6B7280', anchor='end')

# Wire from TP4056 B+ down to fuse IN
wire([(TP_BP_X, TP_BOT_Y), (TP_BP_X, (TP_BOT_Y + FY0)//2),
      (FUSE_IN_X, (TP_BOT_Y + FY0)//2), (FUSE_IN_X, FY0)],
     C['vin'], w=2, dash='4,3')

# GND pass-through: TP4056 B- straight down past the fuse to battery
# (fuse only goes on the positive wire)
FUSE_GND_X = FX + FW - 50
dot(FUSE_GND_X, FY0 + FH//2, 3, C['gnd'])
wire([(TP_BM_X, TP_BOT_Y), (TP_BM_X, FY0 + FH//2),
      (FUSE_GND_X, FY0 + FH//2)],
     C['gnd'], w=1.5, dash='4,3')

# ── Battery ──────────────────────────────────────────────────────────────────
group('Battery')
BX  = TX
BY0 = FY0 + FH + 30
BW  = TW
BH  = 90
rect(BX, BY0, BW, BH, fill='#FEF3C7', stroke='#F59E0B', sw=2, rx=8)
txt(BX+BW//2, BY0+18, 'LiPo Battery 3.7V', 12, '#92400E', anchor='middle', bold=True)
txt(BX+BW//2, BY0+36, '\u26A0  Check polarity before connecting', 9, '#DC2626', anchor='middle', bold=True)
txt(BX+BW//2, BY0+52, '(test JST leads with multimeter first)', 8, '#6B7280', anchor='middle', italic=True)

# Top edge: red (+) and black (-) wires from JST
BAT_P_X = BX + 50
BAT_M_X = BX + BW - 50
dot(BAT_P_X, BY0, 5, '#DC2626', stroke='white', sw=1.5)
txt(BAT_P_X, BY0 + 14, 'RED +', 7, '#DC2626', anchor='middle', bold=True)
dot(BAT_M_X, BY0, 5, C['gnd'], stroke='white', sw=1.5)
txt(BAT_M_X, BY0 + 14, 'BLK \u2212', 7, C['gnd'], anchor='middle', bold=True)

# Wire from fuse OUT down to Battery B+
wire([(FUSE_IN_X, FY0 + FH), (FUSE_IN_X, (FY0 + FH + BY0)//2),
      (BAT_P_X, (FY0 + FH + BY0)//2), (BAT_P_X, BY0)],
     '#DC2626', w=2, dash='4,3')

# Wire from GND pass-through down to Battery B-
wire([(FUSE_GND_X, FY0 + FH//2), (FUSE_GND_X, (FY0 + FH + BY0)//2 + 8),
      (BAT_M_X, (FY0 + FH + BY0)//2 + 8), (BAT_M_X, BY0)],
     C['gnd'], w=2, dash='4,3')

# ── Voltage Divider (battery monitoring) ──────────────────────────────────────
group('Voltage Divider')
VDX  = BX
VDY0 = BY0 + BH + 24
VDW  = BW
VDH  = 120
rect(VDX, VDY0, VDW, VDH, fill='#FFFBEB', stroke='#F59E0B', sw=2, rx=8)
txt(VDX+VDW//2, VDY0+18, 'Voltage Divider (Battery Monitor)', 11, '#92400E', anchor='middle', bold=True)
txt(VDX+VDW//2, VDY0+33, '2\u00d7 100K\u03A9 resistors', 9, '#F59E0B', anchor='middle')

# Schematic inside the box: BAT+ ──[R1 100K]──┬──[R2 100K]── GND
#                                               └── GPIO 35
SCH_Y  = VDY0 + 55
SCH_LX = VDX + 20
SCH_RX = VDX + VDW - 20
SCH_MX = VDX + VDW // 2  # midpoint

# BAT+ label and dot on left
txt(SCH_LX, SCH_Y + 4, 'BAT+', 8, '#DC2626', bold=True)
dot(SCH_LX + 28, SCH_Y, 3, '#DC2626')

# R1 resistor (left half)
R1X1 = SCH_LX + 34
R1X2 = SCH_MX - 10
wire([(R1X1, SCH_Y), (R1X2, SCH_Y)], '#F59E0B', w=2)
rect(R1X1 + 8, SCH_Y - 6, R1X2 - R1X1 - 16, 12, fill='#FEF3C7', stroke='#F59E0B', sw=1.5, rx=2)
txt((R1X1 + R1X2) // 2, SCH_Y + 3.5, '100K', 7, '#92400E', anchor='middle', bold=True)

# Midpoint junction
dot(SCH_MX, SCH_Y, 5, C['batt'], stroke='white', sw=1.5)

# R2 resistor (right half)
R2X1 = SCH_MX + 10
R2X2 = SCH_RX - 34
wire([(SCH_MX, SCH_Y), (R2X1, SCH_Y)], '#F59E0B', w=2)
wire([(R2X2, SCH_Y), (SCH_RX - 28, SCH_Y)], '#F59E0B', w=2)
rect(R2X1 + 8, SCH_Y - 6, R2X2 - R2X1 - 16, 12, fill='#FEF3C7', stroke='#F59E0B', sw=1.5, rx=2)
txt((R2X1 + R2X2) // 2, SCH_Y + 3.5, '100K', 7, '#92400E', anchor='middle', bold=True)

# GND label on right
dot(SCH_RX - 28, SCH_Y, 3, C['gnd'])
txt(SCH_RX - 22, SCH_Y + 4, 'GND', 8, C['gnd'], bold=True)

# GPIO 35 line going down from midpoint
GPIO_Y = SCH_Y + 30
wire([(SCH_MX, SCH_Y), (SCH_MX, GPIO_Y)], C['batt'], w=2)
dot(SCH_MX, GPIO_Y, 4, C['batt'], stroke='white', sw=1.5)
txt(SCH_MX + 8, GPIO_Y + 4, '\u2192 GPIO 35 (D35)', 9, C['batt'], bold=True)

# Wire from BAT+ terminal up to voltage divider input
wire([(BAT_P_X, BY0), (BAT_P_X, BY0 - 6),
      (VDX + 8, BY0 - 6), (VDX + 8, SCH_Y),
      (SCH_LX + 28, SCH_Y)], '#DC2626', w=1.5, dash='4,3')

# Wire from divider GND to TP4056/battery GND path
wire([(SCH_RX - 28, SCH_Y), (SCH_RX + 4, SCH_Y),
      (SCH_RX + 4, BY0 - 6), (BAT_M_X, BY0 - 6),
      (BAT_M_X, BY0)], C['gnd'], w=1.5, dash='4,3')

# ── Setup note ───────────────────────────────────────────────────────────────
group('Setup note')
SNY = BB2_Y + BB_H2 + 16
rect(BB_X, SNY, BB_W, 48, fill='#F0F9FF', stroke='#7DD3FC', sw=1.5, rx=6)
txt(BB_X+10, SNY+18,
    'Short sides touching. ESP32 spans join (BB1 row j / BB2 row a).',
    8.5, '#0369A1')
txt(BB_X+10, SNY+35,
    'Power: Battery \u2192 PTC Fuse \u2192 TP4056 \u2192 3.3V Regulator \u2192 ESP32 3V3 pin.',
    8.5, '#0369A1')

# ── Legend ────────────────────────────────────────────────────────────────────
group('Legend')
LGX = BB_X
LGY = SNY + 62
LGW = BB_W
LGH = 230
rect(LGX, LGY, LGW, LGH, fill='#F8FAFC', stroke='#CBD5E1', sw=1.5, rx=8)
txt(LGX+14, LGY+22, 'Wire Colour Legend', 12, '#1E293B', bold=True)
LEGEND = [
    ('pwr',  '3.3V \u2192 Display VCC + LED'),
    ('gnd',  'GND'),
    ('cs',   'LCD_CS \u2192 GPIO 15'),
    ('dc',   'LCD_RS(DC) \u2192 GPIO 2'),
    ('rst',  'LCD_RST \u2192 GPIO 4'),
    ('mosi', 'SDI(MOSI) \u2192 GPIO 23'),
    ('sck',  'SCK \u2192 GPIO 18'),
    ('miso', 'SDO(MISO) \u2192 GPIO 19 (dashed)'),
    ('led',  'LED backlight \u2192 3.3V (dashed)'),
    ('btn',  'Buttons \u2192 GPIO 13/27/14'),
    ('reg',  'Regulator VOUT \u2192 ESP32 3V3'),
    ('vin',  'TP4056 OUT+ \u2192 Reg VIN'),
    ('batt', 'Battery V-divider \u2192 GPIO 35'),
]
COL_W = LGW // 2 - 20
for idx, (ck, label) in enumerate(LEGEND):
    cn = idx // 7; rn = idx % 7
    ix = LGX + 16 + cn * COL_W
    iy = LGY + 44 + rn * 24
    rect(ix, iy-8, 26, 9, fill=C[ck], rx=2)
    txt(ix+32, iy, label, 9, '#1E293B')

# ── Notes ─────────────────────────────────────────────────────────────────────
group('Notes')
NX  = BB_X
NY0 = LGY + LGH + 8
NW  = BB_W
NH  = 182
rect(NX, NY0, NW, NH, fill='#FFFBEB', stroke='#F59E0B', sw=1.5, rx=8)
txt(NX+14, NY0+22, 'Testing Tips', 12, '#92400E', bold=True)
NOTES = [
    '1.  Power ESP32 via USB \u2014 skip battery/TP4056 until code works.',
    '2.  Use Upload (\u2192) in Arduino IDE. NOT the Debug button.',
    '3.  Display VCC + LED both go to 3.3V \u2014 plug both into the same BB2 row as the 3V3 pin.',
    '4.  Serial Monitor at 115200 baud to watch WiFi + Spotify.',
    '5.  Long-press PLAY/D27 (2s) = deep sleep; press PLAY to wake.',
    '6.  Battery monitor: BAT+ \u2192 100K\u03A9 \u2192 D35 \u2192 100K\u03A9 \u2192 GND  (see schematic right).',
    '7.  Resettable fuse (500mA PTC) goes in series on B+ wire between TP4056 and battery.',
    '8.  OTA updates: upload wirelessly via Arduino IDE \u2192 Port \u2192 shower-music.local.',
]
for i, note in enumerate(NOTES):
    txt(NX+14, NY0+44+i*17, note, 9, '#374151')

# ── Title ─────────────────────────────────────────────────────────────────────
group('Title')
txt(CW//2, 25, 'Breadboard Wiring Diagram  \u00b7  Shower Music Controller',
    17, '#1E293B', anchor='middle', bold=True)
txt(CW//2, 45,
    'Two breadboards end-to-end (short sides touching) \u2014 ESP32 spans the join, pins directly across.',
    10, '#64748B', anchor='middle', italic=True)

# ── Export JPEG via cairosvg ──────────────────────────────────────────────────
# Builds the SVG string in-memory (no .svg file written to disk), converts to
# JPEG and saves to docs/breadboard_wiring.jpg.
# cairosvg on macOS needs the system cairo dylib; the subprocess trick sets
# DYLD_LIBRARY_PATH so it can find /opt/homebrew/lib before the first import.
import subprocess, sys, tempfile

SVG_STR = (
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}">'
    + '\n'.join(_els)
    + '</svg>'
)

CAIRO_PATH = '/opt/homebrew/lib'
env  = os.environ.copy()
dyld = env.get('DYLD_LIBRARY_PATH', '')

os.makedirs(os.path.dirname(JPG_OUT), exist_ok=True)

if CAIRO_PATH not in dyld:
    # Re-run self with the library path set so cairosvg can load cairo.
    env['DYLD_LIBRARY_PATH'] = f"{CAIRO_PATH}:{dyld}" if dyld else CAIRO_PATH
    r = subprocess.run([sys.executable, __file__, '--jpeg-only'],
                       env=env, capture_output=True, text=True)
    print(f"JPEG saved:  {JPG_OUT}" if r.returncode == 0
          else f"JPEG failed: {r.stderr.strip()}")
elif '--jpeg-only' in sys.argv:
    import cairosvg
    from PIL import Image
    with tempfile.NamedTemporaryFile(suffix='.svg', mode='w',
                                     delete=False, encoding='utf-8') as tf:
        tf.write(SVG_STR)
        tmp_svg = tf.name
    try:
        tmp_png = tmp_svg.replace('.svg', '.png')
        cairosvg.svg2png(url=tmp_svg, write_to=tmp_png, scale=1)
        Image.open(tmp_png).convert('RGB').save(JPG_OUT, 'JPEG', quality=95)
        os.remove(tmp_png)
        print(f"JPEG saved: {JPG_OUT}")
    finally:
        os.remove(tmp_svg)
