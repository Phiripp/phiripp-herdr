#!/usr/bin/env python3
"""Pixel-art wallpaper: the Extremely Large Telescope on Cerro Armazones at night.

Draws a 480x300 scene and writes it scaled 6x (2880x1800) as a PNG, no dependencies.
Usage: python3 elt-8bit.py [out.png]
"""
import math
import random
import struct
import sys
import zlib

W, H, SCALE = 480, 300, 6
random.seed(39)  # the ELT's main mirror is 39 m

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def dither(x, y, frac):
    return frac > (BAYER[y & 3][x & 3] + 0.5) / 16


SKY = [rgb(c) for c in ("#04050a", "#06070d", "#080a12", "#0a0c17", "#0d101d", "#101325", "#14172d", "#191c36", "#1f2240")]
px = [[SKY[0]] * W for _ in range(H)]


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[y][x] = c


def noise(x, y, s):
    """Smooth value noise in 0..1 with cell size s."""
    def h(i, j):
        n = (i * 374761393 + j * 668265263) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 0xFFFF
    gx, gy = x / s, y / s
    i, j = int(math.floor(gx)), int(math.floor(gy))
    fx, fy = gx - i, gy - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = h(i, j) + (h(i + 1, j) - h(i, j)) * fx
    b = h(i, j + 1) + (h(i + 1, j + 1) - h(i, j + 1)) * fx
    return a + (b - a) * fy


# --- Sky: banded gradient towards the horizon, plus the Milky Way --------------------
HORIZON = 236
MW_A, MW_B = (-30.0, 214.0), (318.0, -30.0)  # the Milky Way runs along this line
mw_len = math.hypot(MW_B[0] - MW_A[0], MW_B[1] - MW_A[1])


def mw_dist(x, y):
    return ((MW_B[0] - MW_A[0]) * (MW_A[1] - y) - (MW_A[0] - x) * (MW_B[1] - MW_A[1])) / mw_len


def mw_glow(x, y):
    d = mw_dist(x, y)
    cloud = 0.45 + 0.55 * noise(x, y, 26) * (0.6 + 0.8 * noise(x + 90, y, 9))
    glow = math.exp(-(d / 25.0) ** 2) * cloud
    # The dust lane down the middle, broken up so it reads as clouds.
    lane = math.exp(-((d - 3) / 6.0) ** 2) * (0.35 + 0.65 * noise(x, y + 40, 17))
    return max(0.0, glow - 0.75 * lane)


for y in range(H):
    for x in range(W):
        t = min(1.0, y / HORIZON)
        level = (t ** 1.7) * 6.2 + mw_glow(x, y) * 2.3
        i = min(len(SKY) - 2, int(level))
        px[y][x] = SKY[i + 1] if dither(x, y, level - i) else SKY[i]

# --- Magellanic Clouds ------------------------------------------------------------
for cx, cy, r in ((226, 118, 13), (176, 163, 7)):
    for y in range(cy - r * 2, cy + r * 2):
        for x in range(cx - r * 2, cx + r * 2):
            d = math.hypot((x - cx) * 0.8, y - cy) / r
            v = math.exp(-d * d) * (0.5 + 0.7 * noise(x, y, 5))
            if dither(x, y, v * 0.9):
                put(x, y, rgb("#2a2f4d") if v > 0.75 else rgb("#1d2140"))

# --- Stars --------------------------------------------------------------------
DIM = [rgb(c) for c in ("#2a2f4a", "#3b4261", "#565f89")]
MID = [rgb(c) for c in ("#737aa2", "#828bb8", "#7a88cf")]
BRIGHT = [rgb(c) for c in ("#a9b1d6", "#c0caf5", "#b4f9f8", "#e0af68", "#ff9e64")]


def big_star(x, y, c, arm):
    put(x, y, c)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        put(x + dx, y + dy, arm)


for _ in range(2600):
    x, y = random.randrange(W), random.randrange(HORIZON)
    keep = 0.2 + 0.8 * min(1.0, mw_glow(x, y) * 1.6)  # crowded along the Milky Way
    if random.random() > keep:
        continue
    r = random.random()
    if r < 0.74:
        put(x, y, random.choice(DIM))
    elif r < 0.965:
        put(x, y, random.choice(MID))
    elif r < 0.992:
        put(x, y, random.choice(BRIGHT))
    else:
        big_star(x, y, random.choice(BRIGHT[:3]), rgb("#565f89"))

# The Southern Cross and the two Pointers, sitting in the Milky Way.
CRUX = (118, 96)
for dx, dy, c in ((0, -13, "#ff9e64"), (2, 14, "#c0caf5"), (-9, 2, "#b4f9f8"), (8, -2, "#c0caf5")):
    big_star(CRUX[0] + dx, CRUX[1] + dy, rgb(c), rgb("#565f89"))
put(CRUX[0] + 5, CRUX[1] + 6, rgb("#737aa2"))
big_star(CRUX[0] - 34, CRUX[1] + 21, rgb("#e0af68"), rgb("#565f89"))
big_star(CRUX[0] - 23, CRUX[1] + 13, rgb("#b4f9f8"), rgb("#565f89"))

# A meteor.
for i in range(15):
    c = ("#c0caf5", "#a9b1d6", "#737aa2", "#565f89", "#3b4261")[min(4, i // 3)]
    put(432 - i, 44 - i // 2, rgb(c))

# --- Mountains ----------------------------------------------------------------


def ridge(base, amp, seed, rough):
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    out, jit = [], 0
    for x in range(W):
        y = base
        y -= amp * 0.55 * math.sin(x / 61.0 + ph[0])
        y -= amp * 0.30 * math.sin(x / 23.0 + ph[1])
        y -= amp * 0.15 * math.sin(x / 9.0 + ph[2])
        if x % rough == 0:
            jit = rnd.choice((-1, 0, 0, 1))
        out.append(int(round(y)) + jit)
    return out


def fill(line, color, shade=None):
    for x in range(W):
        for y in range(max(0, line[x]), H):
            c = color
            if shade and y - line[x] < 2 and dither(x, y, 0.5):
                c = shade
            px[y][x] = c


fill(ridge(226, 9, 7, 5), rgb("#111322"), rgb("#171a2e"))

# Cerro Armazones: a peak whose summit was levelled to carry the telescope.
PLATEAU_Y, P_L, P_R = 198, 306, 398
mid = ridge(243, 7, 21, 3)
for x in range(W):
    if P_L <= x <= P_R:
        y = PLATEAU_Y
    elif x < P_L:
        y = PLATEAU_Y + int((P_L - x) * 0.62 + 2 * math.sin(x / 5.0))
    else:
        y = PLATEAU_Y + int((x - P_R) * 0.78 + 2 * math.sin(x / 4.0))
    mid[x] = min(mid[x], y)
fill(mid, rgb("#0b0c16"), rgb("#121422"))

# The access road: a few lamps zig-zagging down the slope.
for i, (x, y) in enumerate(((298, 207), (286, 216), (296, 223), (279, 231), (290, 238), (268, 244))):
    put(x, y, rgb("#e0af68") if i % 2 == 0 else rgb("#8a6a3a"))

# --- The ELT ------------------------------------------------------------------
CX, R = 352, 33
BASE_TOP = PLATEAU_Y - 13
DOME = [rgb(c) for c in ("#171a2b", "#1f2335", "#292e42", "#3b4261", "#565f89")]
LX, LY, LZ = -0.52, -0.58, 0.63  # light from the upper left

# Cylindrical base.
for y in range(BASE_TOP, PLATEAU_Y):
    for x in range(CX - R, CX + R + 1):
        nx = (x - CX) / R
        lit = max(0.0, nx * LX + math.sqrt(max(0.0, 1 - nx * nx)) * LZ) * 2.6
        i = min(len(DOME) - 3, int(lit))
        c = DOME[i + 1] if dither(x, y, lit - i) else DOME[i]
        if y == BASE_TOP:
            c = DOME[3] if nx < 0.3 else DOME[2]
        px[y][x] = c
for x in range(CX - R + 5, CX + R - 3, 7):  # ventilation louvres
    for y in range(BASE_TOP + 3, BASE_TOP + 7):
        put(x, y, DOME[0])
put(CX - 20, PLATEAU_Y - 2, rgb("#e0af68"))
put(CX - 20, PLATEAU_Y - 3, rgb("#e0af68"))
put(CX + 13, PLATEAU_Y - 5, rgb("#7dcfff"))

# Hemispherical dome with its slit open.
SLIT = 9
for y in range(BASE_TOP - R, BASE_TOP):
    for x in range(CX - R, CX + R + 1):
        nx, ny = (x - CX) / R, (y - BASE_TOP) / R
        d2 = nx * nx + ny * ny
        if d2 > 1:
            continue
        nz = math.sqrt(1 - d2)
        lit = max(0.0, nx * LX + ny * LY + nz * LZ) * 3.9
        if (BASE_TOP - y) % 8 == 0:  # panel rings
            lit *= 0.55
        i = min(len(DOME) - 2, int(lit))
        c = DOME[i + 1] if dither(x, y, lit - i) else DOME[i]
        if abs(x - CX) <= SLIT and y < BASE_TOP - 3:
            c = rgb("#05060b")
        elif abs(x - CX) == SLIT + 1 and y < BASE_TOP - 3:
            c = DOME[4] if x < CX else DOME[2]  # the edges of the sliding doors
        px[y][x] = c

# Inside the slit: the telescope's truss and the secondary mirror on top.
TRUSS, STEEL = rgb("#3b4261"), rgb("#565f89")
for i in range(18):
    put(CX - 7 + i * 5 // 18, BASE_TOP - 6 - i, TRUSS)
    put(CX + 7 - i * 5 // 18, BASE_TOP - 6 - i, TRUSS)
for x in range(CX - 2, CX + 3):
    put(x, BASE_TOP - 24, STEEL)
    put(x, BASE_TOP - 25, TRUSS)
for x in range(CX - 7, CX + 8):
    put(x, BASE_TOP - 5, STEEL if (x - CX) % 2 == 0 else rgb("#7a88cf"))  # mirror segments
put(CX, BASE_TOP - 14, rgb("#7dcfff"))

# Service building beside the dome.
for y in range(PLATEAU_Y - 6, PLATEAU_Y):
    for x in range(CX - R - 24, CX - R - 6):
        px[y][x] = DOME[2] if y == PLATEAU_Y - 6 else DOME[1]
put(CX - R - 19, PLATEAU_Y - 3, rgb("#e0af68"))
put(CX - R - 12, PLATEAU_Y - 3, rgb("#8a6a3a"))

# Four sodium laser guide stars, fading as they climb.
LASER = [rgb(c) for c in ("#ffb86c", "#ff9e64", "#d9814a", "#a8623c", "#6e4530")]
for k, off in enumerate((-6, -2, 2, 6)):
    x0, y0 = CX + off, BASE_TOP - 27
    x1, y1 = CX - 44 + off * 0.35, -4
    steps = y0 - int(y1)
    for s in range(steps):
        t = s / steps
        x, y = int(round(x0 + (x1 - x0) * t)), y0 - s
        if y < 0:
            break
        fade = t * 4.6
        i = min(len(LASER) - 1, int(fade))
        if t > 0.72 and not dither(x + k, y, 1.0 - (t - 0.72) / 0.36):
            continue
        put(x, y, LASER[i])

# --- Foreground ---------------------------------------------------------------
fill(ridge(274, 11, 3, 2), rgb("#06070c"), rgb("#0a0b13"))
for _ in range(60):
    x, y = random.randrange(W), random.randrange(282, H)
    put(x, y, rgb("#0b0c15"))
    put(x + 1, y, rgb("#0b0c15"))


# --- PNG out ------------------------------------------------------------------
def write_png(path):
    raw = bytearray()
    for row in px:
        line = b"\x00" + b"".join(bytes(c) * SCALE for c in row)
        raw += line * SCALE
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", W * SCALE, H * SCALE, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
        f.write(chunk(b"IEND", b""))


out = sys.argv[1] if len(sys.argv) > 1 else "elt-8bit.png"
write_png(out)
print(out)
