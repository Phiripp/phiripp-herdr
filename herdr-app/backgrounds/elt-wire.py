#!/usr/bin/env python3
"""Blueprint-style wallpaper: a 3D wireframe of the Extremely Large Telescope.

Builds the dome, its open doors, the telescope and the site plan as 3D geometry, projects it
with a perspective camera and writes an SVG. Convert with:
  python3 elt-wire.py elt-wire.svg && sips -s format png elt-wire.svg --out elt-blueprint-2.png
"""
import math
import random
import sys

W, H = 2880, 2160  # 4:3, so a 'cover' fit crops little on wide and on narrow windows
BG = (7, 8, 13)
ACC = (130, 170, 255)   # panels and plan lines
CY = (134, 225, 252)    # telescope structure
LASER = "#ff966c"
random.seed(798)        # the main mirror has 798 segments

# --- Vector helpers -------------------------------------------------------------


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def mix(c, t):
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(int(round(BG[i] + (c[i] - BG[i]) * t)) for i in range(3))


def hexc(c):
    return "#%02x%02x%02x" % c


# --- Camera -----------------------------------------------------------------
AZ, EL, DIST, FOCAL = math.radians(-25), math.radians(22), 8.2, 3050.0
SCREEN = (1700.0, 1160.0)  # the dome stays inside the middle of the sheet
MIRROR = True  # flip left-right: the slit and the lasers face the left
TARGET = (0.0, 0.0, 0.62)
CAM = add(TARGET, mul((math.cos(EL) * math.sin(AZ), -math.cos(EL) * math.cos(AZ), math.sin(EL)), DIST))
FWD = norm(sub(TARGET, CAM))
RIGHT = norm(cross(FWD, (0, 0, 1)))
UP = cross(RIGHT, FWD)
LIGHT = norm((-0.55, -0.5, 0.67))
NEAR = 0.35


def view(p):
    q = sub(p, CAM)
    return (dot(q, RIGHT), dot(q, UP), dot(q, FWD))


def screen(v):
    x = FOCAL * v[0] / v[2]
    return (SCREEN[0] - x if MIRROR else SCREEN[0] + x, SCREEN[1] - FOCAL * v[1] / v[2])


def clip_segment(a, b):
    """Clips a view-space segment to the near plane; None when it is all behind."""
    if a[2] < NEAR and b[2] < NEAR:
        return None
    if a[2] < NEAR or b[2] < NEAR:
        t = (NEAR - a[2]) / (b[2] - a[2])
        m = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
        a, b = (m, b) if a[2] < NEAR else (a, m)
    return a, b


prims = []   # (depth, svg) for the solid model, painted far to near
ground = []  # plan lines, painted first
top = []     # lasers and labels, painted last


def line3(store, a, b, color, width, opacity, dash=None, depth_bias=0.0):
    seg = clip_segment(view(a), view(b))
    if not seg:
        return
    (x1, y1), (x2, y2) = screen(seg[0]), screen(seg[1])
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    s = '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.2f" stroke-opacity="%.2f"%s/>' % (
        x1, y1, x2, y2, color, width, opacity, d)
    depth = (seg[0][2] + seg[1][2]) / 2 + depth_bias
    store.append((depth, s) if store is prims else s)


def poly3(pts, fill, stroke, width, opacity, depth_bias=0.0):
    vs = [view(p) for p in pts]
    if min(v[2] for v in vs) < NEAR:
        return
    d = " ".join("%.1f,%.1f" % screen(v) for v in vs)
    prims.append((sum(v[2] for v in vs) / len(vs) + depth_bias,
                  '<polygon points="%s" fill="%s" stroke="%s" stroke-width="%.2f" stroke-opacity="%.2f" stroke-linejoin="round"/>' % (
                      d, fill, stroke, width, opacity)))


def panel(pts, normal, base=0.10, gain=0.50, edge=0.55, width=1.3, jitter=True, depth_bias=0.0):
    """A shaded panel: lit by LIGHT when it faces the camera, dim when seen from behind."""
    centre = mul((sum(p[0] for p in pts), sum(p[1] for p in pts), sum(p[2] for p in pts)), 1.0 / len(pts))
    facing = dot(normal, sub(CAM, centre)) > 0
    if facing:
        k = base + gain * max(0.0, dot(normal, LIGHT))
        if jitter:
            k += random.uniform(-0.07, 0.10) + (0.30 if random.random() < 0.07 else 0.0)
        poly3(pts, mix(ACC, k * 0.60), hexc(ACC), width, edge, depth_bias)
    else:
        k = 0.11 + 0.10 * max(0.0, -dot(normal, LIGHT)) + (random.uniform(0.0, 0.06) if jitter else 0.0)
        poly3(pts, mix(ACC, k * 0.60), hexc(ACC), width * 0.8, edge * 0.60, depth_bias)


def ring(centre, radius, e1, e2, n=72):
    return [add(centre, add(mul(e1, radius * math.cos(2 * math.pi * i / n)), mul(e2, radius * math.sin(2 * math.pi * i / n))))
            for i in range(n)]


def polyline(store, pts, color, width, opacity, closed=False, dash=None, depth_bias=0.0):
    for i in range(len(pts) - (0 if closed else 1)):
        line3(store, pts[i], pts[(i + 1) % len(pts)], color, width, opacity, dash, depth_bias)


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
PLAN = hexc(ACC)

# --- Site plan on the ground ----------------------------------------------------
for k in range(-14, 15):  # a faint survey grid running to the horizon
    line3(ground, (k * 1.5, -9, 0), (k * 1.5, 30, 0), PLAN, 1.0, 0.045)
    line3(ground, (-21, k * 1.5 + 9, 0), (21, k * 1.5 + 9, 0), PLAN, 1.0, 0.045)

platform = [(-3.6, -2.5, 0), (3.1, -2.5, 0), (3.1, 2.7, 0), (-3.6, 2.7, 0)]
polyline(ground, platform, PLAN, 1.6, 0.50, closed=True)
polyline(ground, [(-3.75, -2.65, 0), (3.25, -2.65, 0), (3.25, 2.85, 0), (-3.75, 2.85, 0)], PLAN, 1.0, 0.16, closed=True)
polyline(ground, ring((0, 0, 0), 1.52, X, Y, 96), PLAN, 1.5, 0.50, closed=True)
polyline(ground, ring((0, 0, 0), 1.86, X, Y, 96), PLAN, 1.3, 0.48, closed=True, dash="14 10")
polyline(ground, ring((0, 0, 0), 2.34, X, Y, 120), PLAN, 1.1, 0.32, closed=True, dash="4 12")
for i in range(48):
    a = 2 * math.pi * i / 48
    r0, r1 = (1.86, 2.02) if i % 4 else (1.86, 2.16)
    line3(ground, (r0 * math.cos(a), r0 * math.sin(a), 0), (r1 * math.cos(a), r1 * math.sin(a), 0), PLAN, 1.1, 0.30)
for a in (0, 90, 180, 270):  # axes through the dome
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    line3(ground, (1.52 * ca, 1.52 * sa, 0), (3.0 * ca, 3.0 * sa, 0), PLAN, 1.0, 0.20, dash="22 8 4 8")

for i in range(13):  # parking bays
    x = -3.3 + i * 0.13
    line3(ground, (x, -2.2, 0), (x + 0.12, -1.75, 0), PLAN, 1.0, 0.30)
polyline(ground, [(-3.35, -2.25, 0), (-1.6, -2.25, 0), (-1.6, -1.7, 0), (-3.35, -1.7, 0)], PLAN, 1.0, 0.24, closed=True)

for off in (0.0, 0.34):  # the access road leaving the platform
    polyline(ground, [(-3.6, -1.2 + off, 0), (-5.2, -1.5 + off, 0), (-7.4, -2.6 + off, 0), (-10.5, -3.0 + off, 0), (-16, -5.2 + off, 0)],
             PLAN, 1.2, 0.24)


def wire_box(x0, y0, x1, y1, h, opacity=0.48):
    lo = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
    hi = [(p[0], p[1], h) for p in lo]
    polyline(ground, lo, PLAN, 1.1, opacity, closed=True)
    polyline(ground, hi, PLAN, 1.1, opacity, closed=True)
    for a, b in zip(lo, hi):
        line3(ground, a, b, PLAN, 1.1, opacity)


wire_box(2.0, -2.1, 2.75, -1.5, 0.22)
wire_box(1.9, 1.5, 2.8, 2.3, 0.16)
wire_box(-3.3, 1.6, -2.5, 2.3, 0.26)
wire_box(-2.3, 1.9, -1.9, 2.3, 0.12, 0.24)

# --- Stepped base ---------------------------------------------------------------
BASE_Z = 0.44
TIERS = ((1.34, 0.00, 0.12), (1.22, 0.12, 0.27), (1.10, 0.27, BASE_Z))
N = 60
for t, (r, z0, z1) in enumerate(TIERS):
    r_in = TIERS[t + 1][0] if t + 1 < len(TIERS) else 0.0
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        am = (a0 + a1) / 2
        panel([(r * c0, r * s0, z0), (r * c1, r * s1, z0), (r * c1, r * s1, z1), (r * c0, r * s0, z1)],
              (math.cos(am), math.sin(am), 0), base=0.14, gain=0.55)
        if r_in > 0:
            panel([(r * c0, r * s0, z1), (r * c1, r * s1, z1), (r_in * c1, r_in * s1, z1), (r_in * c0, r_in * s0, z1)],
                  Z, base=0.10, gain=0.45, jitter=False)
        else:  # the observing floor, in rings so it sorts well against what stands on it
            for q0, q1 in ((0.0, 0.4), (0.4, 0.75), (0.75, 1.10)):
                pts = [(r * q1 * c0, r * q1 * s0, z1), (r * q1 * c1, r * q1 * s1, z1), (r * q0 * c1, r * q0 * s1, z1)]
                if q0 > 0:
                    pts.append((r * q0 * c0, r * q0 * s0, z1))
                panel(pts, Z, base=0.02, gain=0.10, edge=0.16, jitter=False, depth_bias=0.25)

# Service building attached to the base.


def box(x0, y0, z0, x1, y1, z1):
    faces = (
        ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
        ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
        ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)),
        ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
        ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], Z),
    )
    for pts, n in faces:
        if dot(n, sub(CAM, pts[0])) > 0:
            panel(pts, n, base=0.08, gain=0.38, jitter=False)


for i in range(4):
    box(-2.14 + i * 0.21, -0.24, 0.0, -1.93 + i * 0.21, 0.24, 0.25)

# --- Dome -------------------------------------------------------------------
DC = (0.0, 0.0, BASE_Z)   # centre of the hemisphere
SLIT = math.radians(60)    # the fixed shell covers alpha in [0, SLIT] on each side


def dome_point(alpha, beta, radius, side):
    """side=+1 is the +x half. alpha is measured from the x axis, beta sweeps front to back."""
    return add(DC, (side * radius * math.cos(alpha), radius * math.sin(alpha) * math.cos(beta), radius * math.sin(alpha) * math.sin(beta)))


def dome_normal(alpha, beta, side):
    return (side * math.cos(alpha), math.sin(alpha) * math.cos(beta), math.sin(alpha) * math.sin(beta))


def shell(a_from, a_to, a_steps, b_from, b_to, b_steps, radius, side, **kw):
    for i in range(a_steps):
        a0 = a_from + (a_to - a_from) * i / a_steps
        a1 = a_from + (a_to - a_from) * (i + 1) / a_steps
        for j in range(b_steps):
            b0 = b_from + (b_to - b_from) * j / b_steps
            b1 = b_from + (b_to - b_from) * (j + 1) / b_steps
            pts = [dome_point(a0, b0, radius, side), dome_point(a1, b0, radius, side),
                   dome_point(a1, b1, radius, side), dome_point(a0, b1, radius, side)]
            panel(pts, dome_normal((a0 + a1) / 2, (b0 + b1) / 2, side), **kw)


def rim(alpha, b_from, b_to, b_steps, r_out, r_in, side, facing_slit):
    """The thickness of a shell edge, a bright strip running front to back."""
    n = (-side if facing_slit else side, 0, 0)
    for j in range(b_steps):
        b0 = b_from + (b_to - b_from) * j / b_steps
        b1 = b_from + (b_to - b_from) * (j + 1) / b_steps
        panel([dome_point(alpha, b0, r_out, side), dome_point(alpha, b1, r_out, side),
               dome_point(alpha, b1, r_in, side), dome_point(alpha, b0, r_in, side)],
              n, base=0.50, gain=0.40, edge=0.9, jitter=False)


DOOR_A0, DOOR_A1 = math.radians(22), math.radians(57)
DOOR_B0, DOOR_B1 = math.radians(13), math.radians(167)
for side in (1, -1):
    shell(math.radians(4), SLIT, 10, 0.0, math.pi, 22, 1.0, side)
    rim(SLIT, 0.0, math.pi, 22, 1.0, 0.94, side, True)
    # The door, slid sideways off the slit and riding outside the fixed shell.
    shell(DOOR_A0, DOOR_A1, 7, DOOR_B0, DOOR_B1, 20, 1.10, side, base=0.16, gain=0.60, edge=0.7)
    shell(DOOR_A0, DOOR_A1, 7, DOOR_B0, DOOR_B1, 20, 1.04, side, base=0.06, gain=0.10, edge=0.3)
    rim(DOOR_A1, DOOR_B0, DOOR_B1, 20, 1.10, 1.04, side, True)
    rim(DOOR_A0, DOOR_B0, DOOR_B1, 20, 1.10, 1.04, side, False)

# --- Telescope ----------------------------------------------------------------
TEL = hexc(CY)
ALT = math.radians(44)
AXIS = (0.0, -math.cos(ALT), math.sin(ALT))  # where the telescope points, out through the slit
E1 = X
E2 = cross(AXIS, E1)
PIVOT = add(DC, (0, 0.04, 0.30))
M1_R = 0.50


def tel(u, v, w):
    """Telescope coordinates: u along E1, v along E2, w up the optical axis."""
    return add(PIVOT, add(mul(E1, u), add(mul(E2, v), mul(AXIS, w))))


# Segmented primary mirror: hexagons on the mirror plane.
S = 0.040
for q in range(-16, 17):
    for r in range(-16, 17):
        hx, hy = S * 1.5 * q, S * math.sqrt(3) * (r + q / 2.0)
        d = math.hypot(hx, hy)
        if d > M1_R or d < 0.11:
            continue
        pts = [tel(hx + S * 0.94 * math.cos(math.radians(60 * k)), hy + S * 0.94 * math.sin(math.radians(60 * k)), 0) for k in range(6)]
        vs = [view(p) for p in pts]
        prims.append((sum(v[2] for v in vs) / 6 - 0.02,
                      '<polygon points="%s" fill="%s" stroke="%s" stroke-width="0.9" stroke-opacity="0.75"/>' % (
                          " ".join("%.1f,%.1f" % screen(v) for v in vs), mix(CY, random.uniform(0.10, 0.24)), TEL)))


def tline(a, b, width=1.3, opacity=0.8):
    line3(prims, a, b, TEL, width, opacity, depth_bias=-0.03)


def tring(radius, w, n=48, **kw):
    pts = [tel(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), w) for i in range(n)]
    for i in range(n):
        tline(pts[i], pts[(i + 1) % n], **kw)
    return pts


tring(M1_R + 0.03, 0.0, width=1.6)
tring(M1_R + 0.03, -0.12, width=1.1, opacity=0.5)
for i in range(24):
    a = 2 * math.pi * i / 24
    b = 2 * math.pi * (i + 1) / 24
    r = M1_R + 0.03
    tline(tel(r * math.cos(a), r * math.sin(a), 0), tel(r * math.cos(a), r * math.sin(a), -0.12), 1.0, 0.5)
    tline(tel(r * math.cos(a), r * math.sin(a), 0), tel(r * math.cos(b), r * math.sin(b), -0.12), 0.8, 0.35)

# Central tower and the crown that carries the secondary mirror.
TOP_W, TOP_R = 0.74, 0.15
tring(0.10, 0.0, 24)
tring(0.10, 0.30, 24)
for i in range(8):
    a = 2 * math.pi * i / 8
    tline(tel(0.10 * math.cos(a), 0.10 * math.sin(a), 0), tel(0.10 * math.cos(a), 0.10 * math.sin(a), 0.30), 1.0, 0.6)
tring(TOP_R, TOP_W, 32, width=1.6)
tring(TOP_R * 0.55, TOP_W - 0.05, 24, width=1.1, opacity=0.6)
tring(0.34, 0.37, 48, width=1.0, opacity=0.55)
for i in range(6):
    a = math.radians(60 * i + 30)
    foot = tel((M1_R + 0.03) * math.cos(a), (M1_R + 0.03) * math.sin(a), 0)
    crown = tel(TOP_R * math.cos(a), TOP_R * math.sin(a), TOP_W)
    tline(foot, crown, 1.7, 0.9)
    for da in (-30, 30):  # bracing between neighbouring legs
        b = a + math.radians(da)
        tline(foot, tel(0.34 * math.cos(b), 0.34 * math.sin(b), 0.37), 0.9, 0.5)
        tline(tel(0.34 * math.cos(b), 0.34 * math.sin(b), 0.37), crown, 0.9, 0.5)

# Altitude bearings and the azimuth tracks on the floor.
FLOOR = BASE_Z + 0.01
for side in (1, -1):
    hub = add(PIVOT, (side * 0.60, 0, 0))
    arc = [add(hub, (0, 0.30 * math.cos(math.radians(t)), 0.30 * math.sin(math.radians(t)))) for t in range(-40, 221, 10)]
    for i in range(len(arc) - 1):
        tline(arc[i], arc[i + 1], 1.5, 0.75)
    for fy in (-0.38, 0.38):
        tline(hub, (side * 0.60, fy, FLOOR), 1.4, 0.7)
        tline((side * 0.60, fy, FLOOR), (side * 0.60, 0.0, FLOOR), 1.0, 0.5)
    tline(hub, add(PIVOT, (side * (M1_R + 0.03), 0, 0)), 1.6, 0.8)
for radius, n in ((0.66, 60), (0.86, 72)):
    pts = [(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), FLOOR) for i in range(n)]
    for i in range(n):
        tline(pts[i], pts[(i + 1) % n], 1.0, 0.45)
for i in range(36):
    a = 2 * math.pi * i / 36
    tline((0.66 * math.cos(a), 0.66 * math.sin(a), FLOOR), (0.86 * math.cos(a), 0.86 * math.sin(a), FLOOR), 0.8, 0.3)

# --- Laser guide stars ----------------------------------------------------------
beams = []
for a in (45, 135, 225, 315):
    r = M1_R + 0.05
    src = tel(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0.10)
    pts, t = [], 0.0
    while t < 9.5:
        v = view(add(src, mul(AXIS, t)))
        if v[2] < NEAR * 1.6:
            break
        pts.append((screen(v), v[2]))
        t += 0.12
    beams.append(pts)

# --- SVG out --------------------------------------------------------------------
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H)]
out.append('<defs>'
           '<radialGradient id="halo" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#82aaff" stop-opacity="0.16"/>'
           '<stop offset="1" stop-color="#82aaff" stop-opacity="0"/></radialGradient>'
           '<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#07080d" stop-opacity="0.85"/>'
           '<stop offset="1" stop-color="#07080d" stop-opacity="0"/></linearGradient>'
           '<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="9"/></filter>'
           '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.2"/></filter>'
           '</defs>')
out.append('<rect width="%d" height="%d" fill="%s"/>' % (W, H, hexc(BG)))

# Terrain contours drifting across the sheet.
for k in range(17):
    y0 = 120 + k * 122
    pts = []
    for x in range(-40, W + 41, 40):
        y = y0 + 70 * math.sin(x / 520.0 + k * 0.9) + 34 * math.sin(x / 190.0 + k * 2.1) + 0.06 * (x - W / 2)
        pts.append("%.0f,%.0f" % (x, y))
    out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="1" stroke-opacity="%.3f"/>' % (" ".join(pts), PLAN, 0.05 + 0.02 * (k % 3)))

# Stars, above the horizon only.
horizon = screen(view((0, 400, 0)))[1]
for _ in range(420):
    x, y = random.uniform(0, W), random.uniform(0, horizon - 20)
    r = random.choice((0.9, 0.9, 1.2, 1.2, 1.7, 2.3))
    out.append('<circle cx="%.0f" cy="%.0f" r="%.1f" fill="%s" fill-opacity="%.2f"/>' % (
        x, y, r, random.choice(("#c8d3f5", "#c8d3f5", "#82aaff", "#86e1fc", "#ffc777")), random.uniform(0.18, 0.6)))

out.extend(ground)
out.append('<rect x="0" y="%.0f" width="%d" height="260" fill="url(#fade)"/>' % (horizon - 30, W))  # haze at the horizon
out.append('<ellipse cx="%.0f" cy="%.0f" rx="760" ry="620" fill="url(#halo)"/>' % screen(view(add(DC, (0, 0, 0.4)))))
out.extend(s for _, s in sorted(prims, key=lambda p: -p[0]))

for pts in beams:
    for store, width_scale, opacity, filt in ((out, 8.0, 0.20, ' filter="url(#glow)"'), (out, 2.4, 0.45, ' filter="url(#soft)"'), (out, 1.0, 0.95, "")):
        for i in range(len(pts) - 1):
            (a, za), (b, zb) = pts[i], pts[i + 1]
            w = FOCAL * 0.0024 / ((za + zb) / 2) * width_scale
            fade = min(1.0, i / 3.0) * (1.0 - 0.55 * i / len(pts))
            store.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.2f" stroke-opacity="%.2f" stroke-linecap="round"%s/>' % (
                a[0], a[1], b[0], b[1], LASER, w, opacity * fade, filt))

# Drawing-sheet annotations.
ax, ay = 2470.0, 1690.0
out.append('<g font-family="Menlo, monospace" text-anchor="end" fill="%s">' % PLAN)
out.append('<text x="%.0f" y="%.0f" font-size="30" fill-opacity="0.62" letter-spacing="6">ELT</text>' % (ax, ay + 74))
out.append('<text x="%.0f" y="%.0f" font-size="17" fill-opacity="0.42" letter-spacing="3">CERRO ARMAZONES · 3046 m</text>' % (ax, ay + 106))
out.append('<text x="%.0f" y="%.0f" font-size="17" fill-opacity="0.42" letter-spacing="3">24°35′21″S  70°11′30″W</text>' % (ax, ay + 132))
out.append('<text x="%.0f" y="%.0f" font-size="17" fill-opacity="0.42" letter-spacing="3">M1 Ø 39.3 m · 798 SEG</text>' % (ax, ay + 158))
out.append('</g>')
out.append('<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="%s" stroke-width="1.2" stroke-opacity="0.4"/>' % (ax, ay + 6, ax, ay + 44, PLAN))
out.append('</svg>')

path = sys.argv[1] if len(sys.argv) > 1 else "elt-wire.svg"
with open(path, "w") as f:
    f.write("\n".join(out))
print(path, len(prims), "primitives")
