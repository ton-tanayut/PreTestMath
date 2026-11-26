# -*- coding: utf-8 -*-
"""
แบบฝึกหัดคณิตศาสตร์ ป.5 (เตรียมสอบ) — Flask single-file app
- โครงสร้างบทเรียนอ้างอิงจากไฟล์ Summary Match.drawio (12 หัวข้อใหญ่ + หัวข้อย่อย)
- รูปแบบโจทย์อ้างอิงแนวข้อสอบใน "ตัวอย่างข้อสอบ ME.docx" และ "ตัวอย่างข้อสอบ Pre-Test.docx"
- หัวข้อที่ใน Word อ้างอิงแค่หัวข้อใหญ่ → สร้างหัวข้อย่อยเพิ่ม (ติดป้าย "หัวข้อเพิ่มใหม่")
- หัวข้อย่อยที่ไม่มีตัวอย่างใน Word → generate ข้อสอบขึ้นมาเอง (ติดป้าย "สร้างข้อสอบเพิ่ม")
- ทุกหัวข้อย่อยมี 5 คำถาม พร้อมเฉลยทีละขั้นแบบเข้าใจง่าย และสุ่มชุดใหม่ได้ไม่จำกัด

รัน:  pip install flask   แล้ว   python app.py   → เปิด http://127.0.0.1:5000
"""
import html as _html
import math
import random
import itertools
from fractions import Fraction as Fr
from functools import reduce

from flask import Flask, render_template_string, request, abort, jsonify

app = Flask(__name__)

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
PI = Fr(22, 7)
DAYS = ["วันอาทิตย์", "วันจันทร์", "วันอังคาร", "วันพุธ", "วันพฤหัสบดี", "วันศุกร์", "วันเสาร์"]


def sup(n):
    return str(n).translate(SUP)


def gcd(*a):
    return reduce(math.gcd, a)


def lcm(*a):
    return reduce(lambda x, y: x * y // math.gcd(x, y), a)


def _terminating(f):
    d = f.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def F(x, frac=False):
    """แสดงตัวเลขแบบอ่านง่าย (มีคอมมา, ทศนิยมไม่เกินที่จำเป็น, ติดลบใช้ −)"""
    if isinstance(x, str):
        return x
    if isinstance(x, Fr):
        if x.denominator == 1:
            x = x.numerator
        elif frac or not _terminating(x):
            s = f"{abs(x.numerator)}/{x.denominator}"
            return ("−" if x < 0 else "") + s
        else:
            x = float(x)
    if isinstance(x, float):
        if abs(x - round(x)) < 1e-9:
            x = int(round(x))
        else:
            s = f"{abs(x):,.4f}".rstrip("0").rstrip(".")
            return ("−" if x < 0 else "") + s
    s = f"{abs(int(x)):,}"
    return ("−" if x < 0 else "") + s


def mixed(f):
    f = Fr(f)
    if f.denominator == 1 or abs(f) < 1:
        return F(f, True)
    w = f.numerator // f.denominator
    return f"{w} {F(f - w, True)}"


def _auto_wrong(ans):
    if isinstance(ans, Fr) and ans.denominator != 1:
        n, d = ans.numerator, ans.denominator
        c = [Fr(n + 1, d), Fr(n, d + 1), Fr(max(1, n - 1), d), Fr(d, n) if n else Fr(1),
             ans * 2, Fr(n + d, d), Fr(n, d * 2), Fr(n + 2, d)]
        return c
    a = ans
    if isinstance(a, Fr):
        a = a.numerator
    if isinstance(a, float) and abs(a - round(a)) > 1e-9:
        s = max(0.01, round(abs(a) * 0.1, 2))
        return [round(a + s, 2), round(a - s, 2), round(a + 2 * s, 2), round(a * 2, 2),
                round(a + 1, 2), round(a - 1, 2)]
    a = int(round(a))
    s = max(1, int(round(abs(a) * 0.1)))
    return [a + s, a - s, a + 2 * s, a - 2 * s, a + 1, a - 1, a * 2, a + 3 * s]


def mk(r, q, ans, steps, wrong=None, unit="", frac=False, tip="", fig=None, sol=None):
    """สร้างโจทย์ปรนัย 4 ตัวเลือก"""
    def show(v):
        t = F(v, frac)
        if unit == "%":
            return f"{t}%"
        return f"{t} {unit}".strip() if unit else t

    ans_s = show(ans)
    opts, seen = [ans_s], {ans_s}
    pool = list(wrong or [])
    if not isinstance(ans, str):
        pool += _auto_wrong(ans)
    for w in pool:
        if not isinstance(w, str) and not isinstance(ans, str):
            try:
                if ans >= 0 and w < 0:
                    continue
            except TypeError:
                pass
        ws = show(w)
        if ws not in seen:
            seen.add(ws)
            opts.append(ws)
        if len(opts) == 4:
            break
    r.shuffle(opts)
    return {"q": q, "choices": opts, "answer": opts.index(ans_s), "answer_text": ans_s,
            "steps": steps, "tip": tip, "fig": fig or "", "sol": sol or []}


# ---------------------------------------------------------------------------
# ภาพประกอบ (SVG) — วาดจากตัวเลขในโจทย์จริง จึงตรงกับโจทย์ทุกข้อแม้สุ่มชุดใหม่
# ---------------------------------------------------------------------------
INK, FILL, GRAY = "#334155", "#e0e7ff", "#e2e8f0"
HL, HLS = "#fde68a", "#d97706"          # เหลือง = ส่วนที่กำลังคิด
GOOD, GOODS = "#bbf7d0", "#16a34a"      # เขียว = ถูก/ได้
BAD, RED = "#fecaca", "#dc2626"         # แดง = ส่วนที่ตัดออก/ไม่ได้
BLUE, SKY, WATER, PINK = "#2563eb", "#bae6fd", "#7dd3fc", "#fbcfe8"
PALETTE = ["#c7d2fe", "#fde68a", "#bbf7d0", "#fbcfe8", "#bae6fd", "#fed7aa"]


def svg(w, h, body, mw=300):
    if isinstance(body, (list, tuple)):
        body = "".join(body)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" '
            f'style="max-width:{round(mw * 1.5)}px;height:auto" font-family="Sarabun, Mali, sans-serif">{body}</svg>')


def T(x, y, s, size=14, fill=INK, anchor="middle", bold=False):
    fw = ' font-weight="700"' if bold else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'dominant-baseline="central" stroke="#fff" stroke-width="3.5" paint-order="stroke"{fw}>'
            f'{_html.escape(str(s))}</text>')


def L(p, q, c=INK, w=2, dash=False):
    d = ' stroke-dasharray="6 4"' if dash else ""
    return (f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{q[0]:.1f}" y2="{q[1]:.1f}" stroke="{c}" '
            f'stroke-width="{w}"{d} stroke-linecap="round"/>')


def PG(pts, fill=FILL, stroke=INK, w=2, dash=False, op=1):
    d = ' stroke-dasharray="6 4"' if dash else ""
    s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (f'<polygon points="{s}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{w}"{d} '
            f'stroke-linejoin="round"/>')


def CI(c, r, fill=FILL, stroke=INK, w=2, dash=False, op=1):
    d = ' stroke-dasharray="6 4"' if dash else ""
    return (f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r:.1f}" fill="{fill}" fill-opacity="{op}" '
            f'stroke="{stroke}" stroke-width="{w}"{d}/>')


def cen(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def unit(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1
    return dx / n, dy / n


def wedge(v, p1, p2, r=20, fill=HL, stroke=HLS, label=None, lr=None, size=13):
    """แรเงามุมที่จุด v ระหว่างแขน v→p1 กับ v→p2 (มุมที่เล็กกว่า 180°)"""
    a1 = math.atan2(p1[1] - v[1], p1[0] - v[0])
    a2 = math.atan2(p2[1] - v[1], p2[0] - v[0])
    d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    s1 = (v[0] + r * math.cos(a1), v[1] + r * math.sin(a1))
    s2 = (v[0] + r * math.cos(a1 + d), v[1] + r * math.sin(a1 + d))
    out = (f'<path d="M{v[0]:.1f},{v[1]:.1f} L{s1[0]:.1f},{s1[1]:.1f} A{r},{r} 0 0 {1 if d > 0 else 0} '
           f'{s2[0]:.1f},{s2[1]:.1f} Z" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
    if label is not None:
        m = a1 + d / 2
        rr = lr or r + 14
        out += T(v[0] + rr * math.cos(m), v[1] + rr * math.sin(m), label, size, HLS if fill != GRAY else INK, bold=True)
    return out


def cpt(c, deg, r):
    """จุดบนวงกลม แบบเข็มนาฬิกา (0° = เลข 12, หมุนตามเข็ม)"""
    a = math.radians(deg)
    return (c[0] + r * math.sin(a), c[1] - r * math.cos(a))


def wedge_cw(c, start, sweep, r, fill=HL, stroke=HLS, label=None, lr=None, size=13, op=1):
    if sweep >= 359.99:
        return CI(c, r, fill, stroke, 1.5, op=op)
    s, e = cpt(c, start, r), cpt(c, start + sweep, r)
    out = (f'<path d="M{c[0]:.1f},{c[1]:.1f} L{s[0]:.1f},{s[1]:.1f} A{r},{r} 0 {1 if sweep > 180 else 0} 1 '
           f'{e[0]:.1f},{e[1]:.1f} Z" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="1.5"/>')
    if label is not None:
        p = cpt(c, start + sweep / 2, lr or r + 14)
        out += T(p[0], p[1], label, size, stroke, bold=True)
    return out


def RM(v, p1, p2, s=11, c=INK):
    u1, u2 = unit(v, p1), unit(v, p2)
    a = (v[0] + s * u1[0], v[1] + s * u1[1])
    b = (a[0] + s * u2[0], a[1] + s * u2[1])
    d = (v[0] + s * u2[0], v[1] + s * u2[1])
    return (f'<polyline points="{a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f} {d[0]:.1f},{d[1]:.1f}" '
            f'fill="none" stroke="{c}" stroke-width="1.5"/>')


def SL(p, q, text, center, off=14, size=13, fill=INK, bold=False):
    """ป้ายความยาวด้าน วางนอกรูป"""
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    ex, ey = q[0] - p[0], q[1] - p[1]
    nx, ny = -ey, ex
    ln = math.hypot(nx, ny) or 1
    nx, ny = nx / ln, ny / ln
    if nx * (m[0] - center[0]) + ny * (m[1] - center[1]) < 0:
        nx, ny = -nx, -ny
    return T(m[0] + nx * off, m[1] + ny * off, text, size, fill, bold=bold)


def TICK(p, q, n=1):
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    ux, uy = unit(p, q)
    nx, ny = -uy, ux
    out = ""
    for k in range(n):
        o = (k - (n - 1) / 2) * 5
        c = (m[0] + ux * o, m[1] + uy * o)
        out += L((c[0] - nx * 6, c[1] - ny * 6), (c[0] + nx * 6, c[1] + ny * 6), INK, 2)
    return out


def VL(p, c, name, off=13):
    ux, uy = unit(c, p)
    return T(p[0] + ux * off, p[1] + uy * off, name, 14, INK, bold=True)


class Fit:
    """แปลงพิกัดคณิตศาสตร์ (y ขึ้นบน) ให้พอดีกรอบภาพ"""

    def __init__(self, pts, W, H, pad=30):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.x0, self.y1 = min(xs), max(ys)
        sw, sh = (max(xs) - min(xs)) or 1, (max(ys) - min(ys)) or 1
        self.s = min((W - 2 * pad) / sw, (H - 2 * pad) / sh)
        self.ox, self.oy = (W - sw * self.s) / 2, (H - sh * self.s) / 2

    def __call__(self, p):
        return (self.ox + (p[0] - self.x0) * self.s, self.oy + (self.y1 - p[1]) * self.s)


def clampv(a, b, mn=0.3):
    m = max(a, b)
    return max(a, m * mn), max(b, m * mn)


# ---------- รูปหลายเหลี่ยม ----------
def poly_pts(n, cx=120, cy=112, R=86):
    return [(cx + R * math.sin(2 * math.pi * k / n), cy - R * math.cos(2 * math.pi * k / n)) for k in range(n)]


def fig_poly(n, mode="plain", label=None, label2=None, center_text=None):
    P = poly_pts(n)
    c = (120, 112)
    b = []
    if mode == "tri":
        for k in range(1, n - 1):
            tri = [P[0], P[k], P[k + 1]]
            b.append(PG(tri, PALETTE[(k - 1) % len(PALETTE)], INK, 1.2))
            if n <= 12:
                cc = cen(tri)
                b.append(T(cc[0], cc[1], k, 12, bold=True))
        b.append(PG(P, "none", INK, 2.5))
    else:
        b.append(PG(P, FILL, INK, 2.5))
        if mode in ("all", "from0", "center"):
            for a in range(n):
                for e in range(a + 2, n):
                    if a == 0 and e == n - 1:
                        continue
                    through = n % 2 == 0 and e - a == n // 2
                    if mode == "from0":
                        if a == 0:
                            b.append(L(P[a], P[e], HLS, 2.5))
                        else:
                            b.append(L(P[a], P[e], "#c7d2fe", 1))
                    elif mode == "center":
                        b.append(L(P[a], P[e], RED if through else "#93c5fd", 2.5 if through else 1, dash=through))
                    else:
                        b.append(L(P[a], P[e], BLUE, 1))
        if mode in ("angle", "both"):
            b.append(wedge(P[0], P[-1], P[1], 22, HL, HLS, label, 38))
        if mode in ("ext", "both"):
            u = unit(P[-1], P[0])
            ex = (P[0][0] + 50 * u[0], P[0][1] + 50 * u[1])
            b.append(L(P[0], ex, INK, 2, dash=True))
            b.append(wedge(P[0], ex, P[1], 24, GOOD, GOODS, label2 if mode == "both" else label, 40))
    for p in P:
        b.append(CI(p, 3, INK, INK, 1))
    if center_text:
        b.append(T(c[0], c[1] + 8, center_text, 18, HLS, bold=True))
    return svg(240, 225, b, 240)


# ---------- มุมบนเส้นตรง (มุมรวม 180°) ----------
def fig_straight(vals, labels, hl=None, total="รวมกัน = 180°"):
    O, R = (140, 140), 90
    b = [L((20, O[1]), (260, O[1]), INK, 2.5)]
    phi = 180.0
    for k, v in enumerate(vals):
        p1 = (O[0] + R * math.cos(math.radians(phi)), O[1] - R * math.sin(math.radians(phi)))
        p2 = (O[0] + R * math.cos(math.radians(phi - v)), O[1] - R * math.sin(math.radians(phi - v)))
        on = hl == k
        b.append(wedge(O, p1, p2, 56 if on else 50, HL if on else PALETTE[k % len(PALETTE)], HLS if on else INK,
                       labels[k], 72, 13))
        b.append(L(O, p2, INK, 1.5))
        phi -= v
    b.append(CI(O, 3, INK, INK, 1))
    b.append(T(O[0], O[1] + 22, total, 14, INK, bold=True))
    return svg(280, 175, b, 280)


# ---------- สามเหลี่ยม ----------
def tri_pts(a, b):
    ra, rb = math.radians(a), math.radians(b)
    ac = math.sin(rb) / math.sin(ra + rb)
    return [(0, 0), (1, 0), (ac * math.cos(ra), ac * math.sin(ra))]


def fig_tri(pts, alabels=None, hl=(), slabels=None, ticks=(), names=("A", "B", "C"), fill=FILL, right=None,
            hlside=(), W=260, H=210, extra=None):
    if right is None and extra is None:
        # หมุนให้ด้านที่ยาวที่สุดเป็นฐาน → รูปกว้าง ป้ายไม่ทับกัน
        i0, j0 = max([(0, 1), (1, 2), (2, 0)], key=lambda s: math.dist(pts[s[0]], pts[s[1]]))
        k0 = 3 - i0 - j0
        p0, q0 = pts[i0], pts[j0]
        ang = math.atan2(q0[1] - p0[1], q0[0] - p0[0])
        ca, sa = math.cos(-ang), math.sin(-ang)
        rot = [((x - p0[0]) * ca - (y - p0[1]) * sa, (x - p0[0]) * sa + (y - p0[1]) * ca) for x, y in pts]
        if rot[k0][1] < 0:
            rot = [(x, -y) for x, y in rot]
        pts = rot
    f = Fit(pts, W, H, 38)
    P = [f(p) for p in pts]
    c = cen(P)
    b = [PG(P, fill)]
    for (i, j) in hlside:
        b.append(L(P[i], P[j], HLS, 5))
    if right is not None:
        b.append(RM(P[right], P[(right + 1) % 3], P[(right + 2) % 3]))
    if alabels:
        for i, lab in enumerate(alabels):
            if lab is None:
                continue
            on = i in hl
            room = min(math.dist(P[i], P[(i + 1) % 3]), math.dist(P[i], P[(i + 2) % 3]))
            rr = max(10, min(18, room * 0.22))
            lr = max(22, min(38, room * 0.45))
            b.append(wedge(P[i], P[(i + 1) % 3], P[(i + 2) % 3], rr, HL if on else GRAY,
                           HLS if on else "#64748b", lab, lr, 12 if len(str(lab)) > 4 else 13))
    if slabels:
        for (i, j), t in slabels.items():
            b.append(SL(P[i], P[j], t, c, 15, 13, HLS if (i, j) in hlside else INK, (i, j) in hlside))
    for (i, j) in ticks:
        b.append(TICK(P[i], P[j]))
    if names:
        for i, nm in enumerate(names):
            if nm:
                b.append(VL(P[i], c, nm))
    if extra:
        b.append(extra(f, P))
    return svg(W, H, b, W)


# ---------- แถบเทียบความยาว ----------
def fig_bars(rows, note=None, ok=None):
    """rows = [(ชื่อแถว, [(ความยาว, สี, ข้อความ), ...]), ...]"""
    mx = max(sum(s[0] for s in segs) for _n, segs in rows) or 1
    sc = 190 / mx
    b = []
    y = 22
    for name, segs in rows:
        b.append(T(8, y + 11, name, 12, anchor="start", bold=True))
        x = 80
        for ln, col, txt in segs:
            w = ln * sc
            b.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="22" rx="4" fill="{col}" stroke="{INK}" stroke-width="1.5"/>')
            b.append(T(x + w / 2, y + 11, txt, 12, bold=True))
            x += w
        y += 36
    if note:
        b.append(T(150, y + 6, note, 13, GOODS if ok else RED if ok is False else INK, bold=True))
        y += 20
    return svg(290, y + 8, b, 290)


# ---------- สี่เหลี่ยมคางหมู ----------
def trap_pts(top, bot, h):
    off = (bot - top) / 2
    return [(0, 0), (bot, 0), (off + top, h), (off, h)]


def fig_trap(top, bot, h, ltop, lbot, lh, mode="plain", hl_fill=False):
    """mode='double' → ต่อรูปที่กลับหัวเพิ่ม 1 รูป กลายเป็นสี่เหลี่ยมด้านขนาน"""
    vb, vt = clampv(bot, top, 0.35)
    if top > bot:
        vt, vb = clampv(top, bot, 0.35)[0], clampv(top, bot, 0.35)[1]
    vh = min(max(h, 0.3 * max(vb, vt)), 0.75 * max(vb, vt))
    P0 = trap_pts(vt, vb, vh)
    pts = list(P0)
    if mode == "double":
        M = ((P0[1][0] + P0[2][0]) / 2, (P0[1][1] + P0[2][1]) / 2)
        Q = [(2 * M[0] - p[0], 2 * M[1] - p[1]) for p in P0]
        pts += Q
    f = Fit(pts, 300 if mode == "double" else 260, 190, 34)
    P = [f(p) for p in P0]
    b = [PG(P, HL if hl_fill else FILL)]
    c = cen(P)
    if mode == "double":
        Qp = [f(p) for p in Q]
        b.append(PG(Qp, PINK, INK, 2, True))
        b.append(SL(P[0], Qp[0], f"{lbot} + {ltop}", (c[0], c[1] - 200), 14, 13, HLS, True))
    else:
        b.append(SL(P[0], P[1], lbot, c))
    b.append(SL(P[3], P[2], ltop, c))
    foot = (P[3][0], P[0][1])
    b.append(L(P[3], foot, RED, 2, dash=True))
    b.append(RM(foot, P[3], P[1], 9, RED))
    b.append(T(foot[0] - 12, (P[3][1] + foot[1]) / 2, lh, 13, RED, "end", True))
    return svg(300 if mode == "double" else 260, 190, b, 300 if mode == "double" else 260)


# ---------- กล่อง / ทรงสี่เหลี่ยม (มุมมองเฉียง) ----------
def obl(d):
    return d * 0.55, -d * 0.4


def box(x, y, w, h, d, front=FILL, top="#eef2ff", side="#c7d2fe", stroke=INK, sw=2, dash=False, op=1):
    dx, dy = obl(d)
    Fr_ = [(x, y), (x + w, y), (x + w, y - h), (x, y - h)]
    Tp = [(x, y - h), (x + w, y - h), (x + w + dx, y - h + dy), (x + dx, y - h + dy)]
    Rt = [(x + w, y), (x + w + dx, y + dy), (x + w + dx, y - h + dy), (x + w, y - h)]
    return [PG(Fr_, front, stroke, sw, dash, op), PG(Tp, top, stroke, sw, dash, op), PG(Rt, side, stroke, sw, dash, op)]


def box_lab(x, y, w, h, d, lw=None, lh=None, ld=None, col=INK):
    dx, dy = obl(d)
    out = []
    if lw:
        out.append(T(x + w / 2, y + 14, lw, 13, col, bold=True))
    if lh:
        out.append(T(x - 6, y - h / 2, lh, 13, col, "end", True))
    if ld:
        out.append(T(x + w + dx / 2 + 6, y + dy / 2 + 9, ld, 13, col, "start", True))
    return out


def dims3(a, b, c, M=120, mn=0.3):
    m = max(a, b, c)
    return [max(v / m, mn) * M for v in (a, b, c)]


HLBOX = dict(front=HL, top="#fef3c7", side="#fcd34d")
REDBOX = dict(front=BAD, top="#fee2e2", side="#fca5a5")
WATERBOX = dict(front=SKY, top="#e0f2fe", side=WATER)


def fig_box(L_, W_, H_, ll, lw, lh, style=None, W=300, H=235):
    """กล่อง ยาว(หน้า) × กว้าง(ลึก) × สูง"""
    w, d, h = dims3(L_, W_, H_)
    x, y = 45, H - 30
    b = box(x, y, w, h, d, **(style or {})) + box_lab(x, y, w, h, d, ll, lh, lw)
    return svg(W, H, b, W)


def fig_layers(L_, W_, H_, ll, lw, lh):
    """ขั้นที่ 1: พื้นที่ฐาน (1 ชั้น) ขั้นที่ 2: วางซ้อนจนสูงเท่ากล่อง"""
    w, d, h = dims3(L_, W_, H_)
    x, y = 45, 205
    b1 = box(x, y, w, max(8, h / max(2, min(H_, 6))), d, **HLBOX) + box_lab(x, y, w, 0, d, ll, None, lw)
    b1.append(T(150, 30, "พื้นที่ฐาน = ยาว × กว้าง", 14, HLS, bold=True))
    b2 = box(x, y, w, h, d, front="#eef2ff", top="#eef2ff", side="#e0e7ff", dash=True)
    n = max(2, min(int(H_) if H_ == int(H_) else 4, 6))
    for k in range(n):
        yy = y - k * h / n
        b2 += box(x, yy, w, h / n, d, **(HLBOX if k == 0 else {}))
    b2 += box_lab(x, y, w, h, d, None, lh, None)
    b2.append(T(150, 22, "ซ้อนขึ้นไปจนสูงเท่ากล่อง", 14, HLS, bold=True))
    return svg(300, 235, b1, 300), svg(300, 235, b2, 300)


def fig_cyl(rl, hl, fill_frac=None, mode="plain", top_label=None):
    cx, rx, top, hp = 130, 70, 45, 130
    ry = rx * 0.3
    bot = top + hp
    b = []
    side_fill = FILL
    b.append(f'<path d="M{cx - rx},{top} L{cx - rx},{bot} A{rx},{ry} 0 0 0 {cx + rx},{bot} L{cx + rx},{top}" '
             f'fill="{side_fill}" stroke="{INK}" stroke-width="2"/>')
    if fill_frac:
        lv = bot - hp * fill_frac
        b.append(f'<path d="M{cx - rx},{lv} L{cx - rx},{bot} A{rx},{ry} 0 0 0 {cx + rx},{bot} L{cx + rx},{lv}" '
                 f'fill="{HL}" stroke="{HLS}" stroke-width="1.5"/>')
        b.append(f'<ellipse cx="{cx}" cy="{lv}" rx="{rx}" ry="{ry}" fill="#fef3c7" stroke="{HLS}" stroke-width="1.5"/>')
    if mode == "stack":
        for k in range(1, 5):
            yy = bot - hp * k / 5
            b.append(f'<path d="M{cx - rx},{yy} A{rx},{ry} 0 0 0 {cx + rx},{yy}" fill="none" stroke="{HLS}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    b.append(f'<path d="M{cx - rx},{bot} A{rx},{ry} 0 0 1 {cx + rx},{bot}" fill="none" stroke="{INK}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    topfill = HL if mode in ("base", "stack") else "#eef2ff"
    b.append(f'<ellipse cx="{cx}" cy="{top}" rx="{rx}" ry="{ry}" fill="{topfill}" stroke="{HLS if mode in ("base", "stack") else INK}" stroke-width="2"/>')
    b.append(L((cx, top), (cx + rx, top), RED, 2.5))
    b.append(CI((cx, top), 3, INK, INK, 1))
    if rl:
        b.append(T(cx + rx / 2, top - 12, rl, 13, RED, bold=True))
    if hl:
        b.append(L((cx + rx + 14, top), (cx + rx + 14, bot), INK, 1.5))
        b.append(T(cx + rx + 20, (top + bot) / 2, hl, 13, INK, "start", True))
    if top_label:
        b.append(T(cx, 12, top_label, 13, HLS, bold=True))
    return svg(260, 215, b, 260)


# ---------- วงกลม ----------
def fig_circle(rl=None, mode="plain", sector=None, caption=None, dl=None):
    c, R = (120, 110), 80
    b = []
    if mode == "area":
        b.append(CI(c, R, HL, HLS, 2))
    elif mode == "circ":
        b.append(CI(c, R, "#fff", HLS, 6))
    else:
        b.append(CI(c, R, FILL, INK, 2))
    if sector:
        b.append(wedge_cw(c, 90, sector, R, HL, HLS))
        s, e = cpt(c, 90, R), cpt(c, 90 + sector, R)
        b.append(f'<path d="M{s[0]:.1f},{s[1]:.1f} A{R},{R} 0 {1 if sector > 180 else 0} 1 {e[0]:.1f},{e[1]:.1f}" '
                 f'fill="none" stroke="{RED}" stroke-width="6" stroke-linecap="round"/>')
        b.append(wedge_cw(c, 90, sector, 22, "#fff", HLS, f"{sector}°", 36))
    if rl:
        b.append(L(c, (c[0] + R, c[1]), RED, 2.5))
        b.append(T(c[0] + R / 2, c[1] - 11, rl, 13, RED, bold=True))
    if dl:
        b.append(L((c[0] - R, c[1]), (c[0] + R, c[1]), RED, 2.5))
        b.append(T(c[0], c[1] - 12, dl, 13, RED, bold=True))
    b.append(CI(c, 3, INK, INK, 1))
    if caption:
        b.append(T(c[0], c[1] + R + 18, caption, 13, HLS, bold=True))
    return svg(240, 225 if caption else 205, b, 240)


# ---------- กราฟวงกลม ----------
def fig_pie(degs, cats, hl=None, money=None, show_deg=True):
    c, R = (115, 115), 95
    b = []
    st = 0
    for k, d in enumerate(degs):
        on = hl is not None and k in (hl if isinstance(hl, (list, tuple, set)) else [hl])
        col = PALETTE[k % len(PALETTE)]
        b.append(wedge_cw(c, st, d, R, col, INK, None))
        p = cpt(c, st + d / 2, R * 0.6)
        txt = f"{d}°" if show_deg else ""
        if money and k in money:
            txt = money[k]
        if txt:
            b.append(T(p[0], p[1], txt, 13, HLS if on else INK, bold=True))
        st += d
    if hl is not None:
        for k in (hl if isinstance(hl, (list, tuple, set)) else [hl]):
            s0 = sum(degs[:k])
            b.append(wedge_cw(c, s0, degs[k], R + 4, "none", HLS).replace('stroke-width="1.5"', 'stroke-width="4"'))
    for k, name in enumerate(cats):
        y = 40 + k * 30
        b.append(f'<rect x="232" y="{y - 9}" width="18" height="18" rx="3" fill="{PALETTE[k % len(PALETTE)]}" stroke="{INK}"/>')
        b.append(T(256, y, name, 13, anchor="start"))
    return svg(345, 235, b, 345)


# ---------------------------------------------------------------------------
# โครงสร้างบทเรียน (จาก Summary Match.drawio)
# ---------------------------------------------------------------------------
TOPICS = [
    ("1", "ตัวเลข", "🔢", "from-sky-400 to-blue-500"),
    ("2", "ทศนิยม", "💱", "from-cyan-400 to-teal-500"),
    ("3", "เศษส่วน", "🍕", "from-orange-400 to-amber-500"),
    ("4", "ร้อยละ", "💯", "from-rose-400 to-pink-500"),
    ("5", "แบบรูป (Pattern) และสมการ", "🧩", "from-violet-400 to-purple-500"),
    ("6", "มุมและรูปเรขาคณิต (ตรีโกณมิติ)", "📐", "from-emerald-400 to-green-500"),
    ("7", "พื้นที่ และเส้นรอบรูปเรขาคณิต", "⬛", "from-lime-400 to-green-500"),
    ("8", "ปริมาตร และการแปลงหน่วย", "🧊", "from-indigo-400 to-blue-600"),
    ("9", "ห.ร.ม. และ ค.ร.น.", "🔗", "from-fuchsia-400 to-pink-500"),
    ("10", "อัตราส่วน (Ratio)", "⚖️", "from-yellow-400 to-orange-500"),
    ("11", "ค่าเฉลี่ย ช่วงข้อมูล และอัตรา (Range)", "📊", "from-red-400 to-rose-500"),
    ("12", "บัญญัติไตรยางศ์", "🔁", "from-teal-400 to-cyan-600"),
]
TOPIC_MAP = {t[0]: t for t in TOPICS}

# จำนวนตัวอย่างในไฟล์ Word ที่ติดป้าย "ตัวอย่างของ x.y"
WORD_EXAMPLES = {
    "1.3": 2, "1.4": 4, "1.5": 1, "1.6": 1, "2.1": 8, "2.2": 3, "3.1": 3, "3.2": 3, "3.3": 1,
    "3.4": 2, "3.5": 2, "4.1": 1, "4.2": 2, "4.3": 1, "4.4": 2, "4.5": 1, "4.6": 1, "4.10": 1,
    "4.11": 3, "5.1": 7, "5.2": 3, "5.3": 3, "5.4": 6, "5.5": 1, "5.6": 3, "5.7": 2, "5.10": 1,
    "6.1": 6, "6.2": 2, "6.3": 1, "6.4": 1, "6.5": 3, "6.6": 3, "6.7": 2, "7.1": 1, "7.2": 8,
    "7.3": 3, "7.4": 3, "7.5": 2, "7.7": 1, "7.8": 9, "7.9": 5, "7.10": 7, "7.11": 1, "7.12": 1,
    "8.1": 4, "8.3": 7, "8.4": 1, "8.5": 2, "8.6": 1, "8.7": 1, "8.8": 2, "8.9": 3, "8.11": 3,
    "9.1": 4, "9.2": 10, "9.3": 2, "9.4": 1, "10.1": 7, "10.2": 1, "11.2": 2, "12.1": 3, "12.2": 6,
}
# ตัวอย่างใน Word ที่อ้างแค่หัวข้อใหญ่ (นำมาสร้างหัวข้อย่อยเพิ่ม)
WORD_MAIN_ONLY = {"1": 7, "3": 12, "4": 13, "5": 29, "7": 8, "9": 6, "10": 2, "11": 1, "12": 2}

SUBS = {}  # sid -> dict


def sub(tid, sid, title, note="", added=False):
    def deco(fn):
        SUBS[sid] = {"tid": tid, "sid": sid, "title": title, "note": note, "added": added,
                     "gen": fn, "word": WORD_EXAMPLES.get(sid, 0), "label": sid, "other": False}
        return fn
    return deco


def subs_of(tid):
    return sorted([s for s in SUBS.values() if s["tid"] == tid],
                  key=lambda s: [int(p) for p in s["sid"].split(".")])


# ===========================================================================
# 1. ตัวเลข
# ===========================================================================
@sub("1", "1.1", "หาร คูณ บวก ลบ (ลำดับการคำนวณ)", "ทำ ( ) ก่อน → × ÷ → + − จากซ้ายไปขวา")
def _(r, i):
    if i % 2 == 0:
        a, b, c, e, k = r.randint(10, 60), r.randint(3, 12), r.randint(3, 12), r.randint(2, 9), r.randint(2, 12)
        d = e * k
        ans = a + b * c - k
        return mk(r, f"{a} + {b} × {c} − {d} ÷ {e} มีค่าเท่าไร", ans, [
            "กติกา: ทำเครื่องหมาย × และ ÷ ก่อน แล้วค่อยทำ + และ −",
            f"{b} × {c} = {b * c}", f"{d} ÷ {e} = {k}",
            f"จะได้ {a} + {b * c} − {k} = {ans}"], wrong=[(a + b) * c - k, a + b * c - d + e])
    x, y, c, e, k = r.randint(5, 30), r.randint(5, 30), r.randint(2, 9), r.randint(2, 9), r.randint(2, 15)
    z = e * k
    ans = (x + y) * c - k
    return mk(r, f"({x} + {y}) × {c} − {z} ÷ {e} มีค่าเท่าไร", ans, [
        "ทำในวงเล็บก่อนเสมอ", f"({x} + {y}) = {x + y}",
        f"ต่อด้วย × และ ÷ : {x + y} × {c} = {(x + y) * c} และ {z} ÷ {e} = {k}",
        f"สุดท้าย {(x + y) * c} − {k} = {ans}"], wrong=[x + y * c - k, ((x + y) * c - z) // e])


@sub("1", "1.2", "เครื่องหมายบวก ลบ (จำนวนเต็มบวก/ลบ)", "+ เจอ − ได้ − | − เจอ + ได้ − | + เจอ + ได้ + | − เจอ − ได้ +")
def _(r, i):
    rule = "จำง่ายๆ: เครื่องหมายเหมือนกัน → ได้ + | เครื่องหมายต่างกัน → ได้ −"
    if i % 2 == 0:
        a, b, c, d = (r.randint(5, 40) for _ in range(4))
        ans = a + b - c - d
        return mk(r, f"{a} − (−{b}) + (−{c}) − (+{d}) มีค่าเท่าไร", ans, [
            rule, f"− เจอ − ได้ + : −(−{b}) = +{b}", f"+ เจอ − ได้ − : +(−{c}) = −{c}",
            f"− เจอ + ได้ − : −(+{d}) = −{d}",
            f"จะได้ {a} + {b} − {c} − {d} = {F(ans)}"], wrong=[a - b - c - d, a + b + c - d, -ans])
    a, b, c, d = (r.randint(2, 12) for _ in range(4))
    ans = a * b - c * d
    return mk(r, f"(−{a}) × (−{b}) + ({c}) × (−{d}) มีค่าเท่าไร", ans, [
        rule, f"(−{a}) × (−{b}) : ลบคูณลบ ได้บวก = {a * b}",
        f"({c}) × (−{d}) : บวกคูณลบ ได้ลบ = −{c * d}",
        f"จะได้ {a * b} + (−{c * d}) = {F(ans)}"], wrong=[-a * b - c * d, a * b + c * d, -ans])


def _factor(n):
    f, p = {}, 2
    while p * p <= n:
        while n % p == 0:
            f[p] = f.get(p, 0) + 1
            n //= p
        p += 1
    if n > 1:
        f[n] = f.get(n, 0) + 1
    return f


def _fstr(f):
    return " × ".join(f"{p}{sup(e) if e > 1 else ''}" for p, e in sorted(f.items()))


@sub("1", "1.3", "จำนวนตัวประกอบ", "แยกตัวประกอบ แล้วนำ (เลขชี้กำลัง+1) มาคูณกัน เช่น 2²×3² → (2+1)(2+1) = 9")
def _(r, i):
    while True:
        ps = r.sample([2, 3, 5, 7], r.choice([2, 2, 3]))
        f = {p: r.randint(1, 3) for p in ps}
        n = math.prod(p ** e for p, e in f.items())
        if 20 <= n <= 3000:
            break
    cnt = math.prod(e + 1 for e in f.values())
    return mk(r, f"จำนวน {n:,} มีตัวประกอบทั้งหมดกี่จำนวน", cnt, [
        f"แยกตัวประกอบ: {n:,} = {_fstr(f)}",
        "นำเลขชี้กำลังของแต่ละตัวมา +1 แล้วคูณกัน",
        " × ".join(f"({e}+1)" for e in f.values()) + f" = {cnt}",
        f"ดังนั้น {n:,} มีตัวประกอบ {cnt} จำนวน"],
        wrong=[sum(f.values()), sum(e + 1 for e in f.values()), cnt - 1, cnt + 2], unit="จำนวน")


@sub("1", "1.4", "แยกตัวประกอบ", "หารด้วยจำนวนเฉพาะไปเรื่อยๆ จนเหลือ 1")
def _(r, i):
    while True:
        ps = r.sample([2, 3, 5, 7, 11], r.choice([2, 3]))
        f = {p: r.randint(1, 3) for p in ps}
        n = math.prod(p ** e for p, e in f.items())
        if 30 <= n <= 5000:
            break
    ladder, m = [], n
    for p in sorted(f):
        for _k in range(f[p]):
            ladder.append(f"{m:,} ÷ {p} = {m // p:,}")
            m //= p
    steps = ["หารด้วยจำนวนเฉพาะที่น้อยที่สุดก่อน (2, 3, 5, 7, 11 …)"] + ladder
    if i % 2 == 0:
        ans = _fstr(f)
        wrongs = []
        for p in f:
            g = dict(f); g[p] += 1; wrongs.append(_fstr(g))
            if f[p] > 1:
                g = dict(f); g[p] -= 1; wrongs.append(_fstr(g))
        g = dict(f); g[4] = 1; wrongs.append(_fstr(g))
        return mk(r, f"ข้อใดคือการแยกตัวประกอบของ {n:,}", ans, steps + [f"จึงได้ {n:,} = {ans}"], wrong=wrongs)
    ans = sum(f)
    return mk(r, f"ผลบวกของตัวประกอบเฉพาะที่แตกต่างกันทั้งหมดของ {n:,} เท่ากับเท่าไร", ans,
              steps + [f"{n:,} = {_fstr(f)}", "ตัวประกอบเฉพาะที่ต่างกันคือ " + ", ".join(map(str, sorted(f))),
                       f"ผลบวก = {' + '.join(map(str, sorted(f)))} = {ans}"],
              wrong=[sum(p * e for p, e in f.items()), ans + 2, ans - 1])


PRIMES100 = [p for p in range(2, 101) if all(p % d for d in range(2, int(p ** .5) + 1))]


@sub("1", "1.5", "จำนวนเฉพาะ (2 – 100)", "จำนวนที่มีตัวประกอบแค่ 1 กับตัวมันเอง")
def _(r, i):
    if i % 2 == 0:
        a = r.randint(1, 60); b = a + r.randint(20, 40)
        b = min(b, 100)
        ps = [p for p in PRIMES100 if a <= p <= b]
        return mk(r, f"จำนวนเฉพาะตั้งแต่ {a} ถึง {b} มีทั้งหมดกี่จำนวน", len(ps), [
            "จำนวนเฉพาะ คือ จำนวนนับที่มีตัวประกอบเพียง 2 ตัว คือ 1 และตัวมันเอง (1 ไม่ใช่จำนวนเฉพาะ)",
            "ตัดจำนวนคู่ (ยกเว้น 2) และจำนวนที่หารด้วย 3, 5, 7 ลงตัวออก",
            "จำนวนเฉพาะที่เหลือ: " + ", ".join(map(str, ps)),
            f"นับได้ {len(ps)} จำนวน"], unit="จำนวน")
    a = r.randint(1, 80); b = min(100, a + r.randint(10, 20))
    ps = [p for p in PRIMES100 if a <= p <= b]
    if not ps:
        a, b = 10, 30; ps = [p for p in PRIMES100 if a <= p <= b]
    return mk(r, f"ผลบวกของจำนวนเฉพาะทุกตัวที่อยู่ระหว่าง {a} ถึง {b} เท่ากับเท่าไร", sum(ps), [
        "หาจำนวนเฉพาะในช่วงนี้ก่อน: " + ", ".join(map(str, ps)),
        f"นำมาบวกกัน: {' + '.join(map(str, ps))} = {sum(ps)}"])


@sub("1", "1.6", "เลขโดด", "เลขโดด คือ 0–9 ใช้สร้างจำนวนต่างๆ")
def _(r, i):
    if i % 2 == 0:
        ds = r.sample(range(0, 10), 4)
        if 0 not in ds and r.random() < .5:
            ds[0] = 0
        big = int("".join(map(str, sorted(ds, reverse=True))))
        sm = sorted(ds)
        if sm[0] == 0:
            nz = next(d for d in sm if d)
            sm.remove(nz); sm = [nz] + sm
        small = int("".join(map(str, sm)))
        ans = big - small
        return mk(r, f"ใช้เลขโดด {', '.join(map(str, ds))} สร้างจำนวนสี่หลักโดยใช้เลขละ 1 ครั้ง "
                     f"ผลต่างของจำนวนที่มากที่สุดกับน้อยที่สุดเท่ากับเท่าไร", ans, [
            f"มากที่สุด: เรียงจากมากไปน้อย = {big:,}",
            f"น้อยที่สุด: เรียงจากน้อยไปมาก แต่หลักแรกห้ามเป็น 0 = {small:,}",
            f"ผลต่าง = {big:,} − {small:,} = {ans:,}"],
            wrong=[big - int("".join(map(str, sorted(ds)))), ans + 9, ans - 90])
    ds = r.sample(range(0, 10), 4)
    cnt = sum(1 for p in itertools.permutations(ds, 3) if p[0] != 0)
    has0 = 0 in ds
    steps = [f"สร้างจำนวน 3 หลักจากเลขโดด {', '.join(map(str, ds))} ไม่ใช้ซ้ำ"]
    if has0:
        steps += ["หลักร้อยห้ามเป็น 0 → เลือกได้ 3 ตัว", "หลักสิบ: เหลือ 3 ตัว (0 ใช้ได้แล้ว)", "หลักหน่วย: เหลือ 2 ตัว",
                  f"จำนวนทั้งหมด = 3 × 3 × 2 = {cnt}"]
    else:
        steps += ["หลักร้อยเลือกได้ 4 ตัว", "หลักสิบเหลือ 3 ตัว", "หลักหน่วยเหลือ 2 ตัว", f"จำนวนทั้งหมด = 4 × 3 × 2 = {cnt}"]
    return mk(r, f"ใช้เลขโดด {', '.join(map(str, ds))} สร้างจำนวนสามหลักที่ไม่มีเลขซ้ำกัน ได้ทั้งหมดกี่จำนวน",
              cnt, steps, wrong=[24 if cnt != 24 else 18, 64, 12, 48], unit="จำนวน")


@sub("1", "1.7", "เลขยกกำลัง", "aⁿ = a คูณกัน n ตัว")
def _(r, i):
    if i % 2 == 0:
        a, m = r.choice([(2, r.randint(3, 8)), (3, r.randint(2, 5)), (5, r.randint(2, 4)), (4, r.randint(2, 4))])
        b, n = r.choice([(2, r.randint(2, 6)), (3, r.randint(2, 4)), (6, 2), (7, 2), (10, 3)])
        ans = a ** m + b ** n
        return mk(r, f"{a}{sup(m)} + {b}{sup(n)} มีค่าเท่าไร", ans, [
            f"{a}{sup(m)} = " + " × ".join([str(a)] * m) + f" = {a ** m:,}",
            f"{b}{sup(n)} = " + " × ".join([str(b)] * n) + f" = {b ** n:,}",
            f"รวม = {a ** m:,} + {b ** n:,} = {ans:,}"], wrong=[a * m + b * n, (a + b) ** 2 if (a + b) ** 2 != ans else ans + 10])
    base = r.choice([2, 3, 7, 8, 9, 4])
    n = r.randint(20, 250)
    cyc = []
    x = base % 10
    while x not in cyc:
        cyc.append(x); x = (x * base) % 10
    L = len(cyc)
    pos = (n - 1) % L
    ans = cyc[pos]
    return mk(r, f"หลักหน่วยของ {base}{sup(n)} คือเลขใด", ans, [
        "ดูแค่หลักหน่วยของการคูณ จะเห็นว่าวนซ้ำเป็นรอบ",
        "หลักหน่วยของ " + ", ".join(f"{base}{sup(k + 1)}→{c}" for k, c in enumerate(cyc)) + f" แล้ววนซ้ำทุก {L} ตัว",
        f"{n} ÷ {L} เหลือเศษ {n % L}" + (f" (เศษ 0 หมายถึงตัวสุดท้ายของรอบ)" if n % L == 0 else ""),
        f"จึงตรงกับตัวที่ {pos + 1} ของรอบ คือ {ans}"],
        wrong=[d for d in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9] if d != ans][r.randint(0, 3):])


@sub("1", "1.8", "หาค่าตัวแปรจากการแยกตัวประกอบ",
     "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 1 แบบ 108 = A×A×B×B×B", added=True)
def _(r, i):
    a, b = r.sample([2, 3, 5, 7], 2)
    ea, eb = r.choice([(2, 3), (2, 1), (1, 3), (3, 2)])
    n = a ** ea * b ** eb
    qa = " × ".join(["A"] * ea + ["B"] * eb)
    ans = a + b if i % 2 == 0 else a * b
    word = "A + B" if i % 2 == 0 else "A × B"
    return mk(r, f"กำหนดให้ A และ B เป็นจำนวนเฉพาะที่ต่างกัน และ {n:,} = {qa}  ค่าของ {word} เท่ากับเท่าไร", ans, [
        f"แยกตัวประกอบ {n:,} = {_fstr({a: ea, b: eb})}",
        f"เทียบกับ {qa}: ตัวที่ซ้ำ {ea} ครั้งคือ A = {a} และตัวที่ซ้ำ {eb} ครั้งคือ B = {b}",
        f"{word} = {ans}"], wrong=[a * b if i % 2 == 0 else a + b, ans + 1, ans + 2])


# ===========================================================================
# 2. ทศนิยม
# ===========================================================================
CURR = [("ญี่ปุ่น", "เยน", ["0.355", "0.360", "0.370", "0.375", "0.380"], 1000),
        ("สหรัฐอเมริกา", "ดอลลาร์", ["34.80", "35.20", "35.60", "36.00", "33.50"], 10),
        ("เกาหลีใต้", "วอน", ["0.025", "0.026", "0.028"], 1000),
        ("สิงคโปร์", "ดอลลาร์สิงคโปร์", ["25.80", "26.20", "26.50", "27.00"], 10)]


@sub("2", "2.1", "อัตราแลกเปลี่ยนเงินตรา", "เงินไทย → ต่างประเทศ ใช้อัตรา 'ขาย' แล้ว ÷ | ต่างประเทศ → ไทย ใช้อัตรา 'ซื้อ' แล้ว ×")
def _(r, i):
    country, unit, rates, step = r.choice(CURR)
    rs = sorted(r.sample(rates, 2))
    buy, sell = Fr(rs[0]), Fr(rs[1])
    total = r.randint(5, 40) * step * (10 if step == 1000 else 10)
    baht = total * sell
    tbl = f"(อัตราแลกเปลี่ยน {unit}: ธนาคารรับซื้อ {rs[0]} บาท / ธนาคารขาย {rs[1]} บาท ต่อ 1 {unit})"
    if i % 2 == 0:
        spend = r.randint(1, 9) * total // 10
        left = total - spend
        ans = left * buy
        return mk(r, f"น้องเอไปเที่ยว{country} แลกเงินไป {F(baht)} บาท {tbl} ใช้เงินไป {spend:,} {unit} "
                     f"เมื่อกลับไทยนำ{unit}ที่เหลือไปแลกคืนในอัตราเดิม จะได้เงินไทยกี่บาท", ans, [
            "ตอนแลกเงินไทยเป็นเงินต่างประเทศ ธนาคาร 'ขาย' เงินให้เรา → ใช้อัตราขาย แล้วเอาไป ÷",
            f"{F(baht)} ÷ {rs[1]} = {total:,} {unit}",
            f"ใช้ไป {spend:,} {unit} เหลือ {total:,} − {spend:,} = {left:,} {unit}",
            "ตอนแลกคืน ธนาคาร 'ซื้อ' เงินจากเรา → ใช้อัตราซื้อ แล้ว ×",
            f"{left:,} × {rs[0]} = {F(ans)} บาท"], wrong=[left * sell, total * buy - spend * buy + buy * 100, ans + left * (sell - buy) * 2], unit="บาท")
    need = r.randint(2, 30) * step
    ans = need * sell
    return mk(r, f"ถ้าต้องการเงิน {need:,} {unit} เพื่อไปเที่ยว{country} {tbl} ต้องใช้เงินไทยกี่บาท", ans, [
        "เราเป็นคนซื้อเงินต่างประเทศ = ธนาคารขายให้เรา → ใช้อัตราขาย",
        f"{need:,} × {rs[1]} = {F(ans)} บาท"], wrong=[need * buy, need * buy + need * (sell - buy) * 2], unit="บาท")


DIVS = ["0.2", "0.5", "0.25", "0.4", "0.05", "0.08", "0.15", "0.125", "0.04"]


@sub("2", "2.2", "โจทย์หาค่ามากที่สุด / น้อยที่สุด / ผลรวม", "ทำตัวหารให้เป็นจำนวนเต็มก่อน (เลื่อนจุดทศนิยมไปทางขวาเท่ากัน)")
def _(r, i):
    tip = "การหารทศนิยม: เลื่อนจุดทศนิยมของตัวหารและตัวตั้งไปทางขวาเท่ากัน จนตัวหารเป็นจำนวนเต็ม"
    exprs = []
    while len(exprs) < 4:
        d = Fr(r.choice(DIVS)); v = Fr(r.randint(20, 900), 10)
        p = v * d
        if not _terminating(p) or v in [e[2] for e in exprs]:
            continue
        exprs.append((F(p), F(d), v))
    lines = [f"{e[0]} ÷ {e[1]} = {F(e[2])}" for e in exprs]
    if i % 2 == 0:
        best = max(exprs, key=lambda e: e[2])
        mode = "มากที่สุด"
        if r.random() < .5:
            best = min(exprs, key=lambda e: e[2]); mode = "น้อยที่สุด"
        return mk(r, f"ข้อใดมีค่า{mode}", f"{best[0]} ÷ {best[1]}", [tip] + lines +
                  [f"ค่า{mode} คือ {F(best[2])} จาก {best[0]} ÷ {best[1]}"],
                  wrong=[f"{e[0]} ÷ {e[1]}" for e in exprs if e is not best])
    A, B, C = exprs[0], exprs[1], exprs[2]
    target = Fr(r.randint(30, 300))
    X = target - C[2] + A[2] + B[2]
    if X <= 0:
        target += 1000; X = target - C[2] + A[2] + B[2]
    return mk(r, f"กำหนดให้ A = {A[0]} ÷ {A[1]}, B = {B[0]} ÷ {B[1]}, C = {C[0]} ÷ {C[1]} "
                 f"ถ้า C − B − A + X = {F(target)} แล้ว X มีค่าเท่าไร", X,
              [tip, f"A = {F(A[2])}", f"B = {F(B[2])}", f"C = {F(C[2])}",
               f"X = {F(target)} − C + B + A = {F(target)} − {F(C[2])} + {F(B[2])} + {F(A[2])} = {F(X)}"],
              wrong=[target - C[2] - A[2] - B[2] if target - C[2] - A[2] - B[2] > 0 else X + 1, X + Fr(1, 10), X - Fr(1, 10), X + 10])


# ===========================================================================
# 3. เศษส่วน
# ===========================================================================
def rfrac(r, lo=1, hi=9):
    while True:
        a, b = r.randint(lo, hi), r.randint(2, hi + 3)
        if a != b:
            return Fr(a, b)


def fs(f):
    return F(Fr(f), True)


@sub("3", "3.1", "การหารเศษส่วนหลายชั้น", "หารเศษส่วน = คูณด้วยส่วนกลับ (กลับเศษเป็นส่วน)")
def _(r, i):
    a, b, c = rfrac(r), rfrac(r), rfrac(r)
    if i % 2 == 0:
        ans = a / b / c
        return mk(r, f"{fs(a)} ÷ {fs(b)} ÷ {fs(c)} มีค่าเท่าไร", ans, [
            "การหารด้วยเศษส่วน = คูณด้วยส่วนกลับ (สลับบนกับล่าง)", "ทำจากซ้ายไปขวา",
            f"{fs(a)} ÷ {fs(b)} = {fs(a)} × {fs(1 / b)} = {fs(a / b)}",
            f"{fs(a / b)} ÷ {fs(c)} = {fs(a / b)} × {fs(1 / c)} = {fs(ans)}" + (f" (= {mixed(ans)})" if ans > 1 and ans.denominator > 1 else "")],
            wrong=[a * b * c, a / (b / c), a * b / c], frac=True)
    ans = (a / b) / (c / a)
    return mk(r, f"({fs(a)} ÷ {fs(b)}) ÷ ({fs(c)} ÷ {fs(a)}) มีค่าเท่าไร", ans, [
        "ทำในวงเล็บก่อน และการหารเศษส่วนคือการคูณส่วนกลับ",
        f"วงเล็บแรก = {fs(a)} × {fs(1 / b)} = {fs(a / b)}",
        f"วงเล็บหลัง = {fs(c)} × {fs(1 / a)} = {fs(c / a)}",
        f"{fs(a / b)} ÷ {fs(c / a)} = {fs(a / b)} × {fs(a / c)} = {fs(ans)}"],
        wrong=[(a / b) * (c / a), a / b / c, ans * 2], frac=True)


@sub("3", "3.2", "ลูกบอลกระดอน", "ตกจากโต๊ะ 1 ครั้ง + กระดอน 3 ครั้ง ⇒ คิดเป็น 4 ช่วงความสูง")
def _(r, i):
    p, q = r.choice([(4, 5), (1, 2), (2, 3), (3, 4), (3, 5)])
    t = r.randint(1, 4)
    H = q ** 3 * t
    heights = [H * Fr(p, q) ** k for k in range(4)]
    desc = f"กระดอนขึ้นได้ {p}/{q} ของความสูงครั้งก่อน" + (f" (คือลดลง {q - p}/{q})" if q - p == 1 else "")
    lines = [f"ครั้งที่ {k}: {F(heights[k - 1])} × {p}/{q} = {F(heights[k])} ซม." for k in (1, 2, 3)]
    if i % 2 == 0:
        return mk(r, f"ลูกบอลตกจากโต๊ะ แต่ละครั้งที่กระทบพื้น{desc} ถ้ากระดอนครั้งที่ 3 สูง {F(heights[3])} เซนติเมตร "
                     f"โต๊ะสูงกี่เซนติเมตร", H, [
            "คิดย้อนกลับ: ความสูงครั้งก่อน = ความสูงครั้งนี้ ÷ " + f"{p}/{q} = × {q}/{p}",
            f"ครั้งที่ 2 = {F(heights[3])} × {q}/{p} = {F(heights[2])}",
            f"ครั้งที่ 1 = {F(heights[2])} × {q}/{p} = {F(heights[1])}",
            f"ความสูงโต๊ะ = {F(heights[1])} × {q}/{p} = {F(H)} ซม."],
            wrong=[heights[1], heights[3] * q // p * 3 if p else H + 5, H + q * t * 2], unit="ซม.")
    return mk(r, f"ลูกบอลตกจากโต๊ะสูง {F(H)} เซนติเมตร แต่ละครั้งที่กระทบพื้น{desc} กระดอนครั้งที่ 3 จะสูงกี่เซนติเมตร",
              heights[3], ["คูณด้วย " + f"{p}/{q} ทีละครั้ง"] + lines,
              wrong=[heights[2], heights[3] + p * t, H - 3 * (q - p) * t * q], unit="ซม.")


def fig_land(a, b, c, step=4, vals=None, unit=""):
    S, x0, y0 = 200, 20, 12
    wa = S / a
    rw = S - wa
    hb = S / b
    rh = S - hb
    wc = rw / c
    parts = [("A", (x0, y0, wa, S)), ("B", (x0 + wa, y0, rw, hb)), ("C", (x0 + wa, y0 + hb, wc, rh)),
             ("?", (x0 + wa + wc, y0 + hb, rw - wc, rh))]
    out = []
    for k, (nm, (x, y, w, h)) in enumerate(parts):
        fill = "#fff"
        if k < step:
            fill = PALETTE[k] if k < 3 else HL
        if step == 0 and k == 3:
            fill = HL
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{INK}" stroke-width="2"/>')
        name = "คนเล็ก" if nm == "?" and vals else nm
        out.append(T(x + w / 2, y + h / 2 - (9 if vals and k < step else 0), name, 15 if w > 40 else 12, HLS if nm == "?" else INK, bold=True))
        if vals and k < step:
            out.append(T(x + w / 2, y + h / 2 + 11, f"{vals[k]}", 11 if w < 60 else 12, INK))
    return svg(240, 225, out, 240)


@sub("3", "3.3", "แบ่งมรดก (เศษส่วนของส่วนที่เหลือ)", "แบ่งทีละคน คิดจาก 'ส่วนที่เหลือ' ทุกครั้ง")
def _(r, i):
    a, b, c = (r.choice([2, 3, 4, 5]) for _ in range(3))
    if i % 2 == 0:
        T_ = a * b * c * r.choice([1000, 2000, 5000, 10000])
        unit, who = "บาท", "พ่อมีเงิน"
    else:
        T_ = a * b * c * r.choice([1, 2, 3])
        unit, who = "ไร่", "ลุงป้อมมีที่ดินรูปสี่เหลี่ยมจัตุรัส"
    A = T_ // a
    rem1 = T_ - A
    B = rem1 // b
    rem2 = rem1 - B
    C = rem2 // c
    D = rem2 - C
    vals = [f"{A:,}", f"{B:,}", f"{C:,}", f"{D:,}"]
    steps = [f"คนแรก (A): {T_:,} × 1/{a} = {A:,} เหลือ {rem1:,}",
             f"คนที่สอง (B): {rem1:,} × 1/{b} = {B:,} เหลือ {rem2:,}",
             f"คนที่สาม (C): {rem2:,} × 1/{c} = {C:,} เหลือ {D:,}",
             f"คนเล็กได้ {D:,} {unit}"]
    sol = [(f"A ได้ 1/{a} ของทั้งหมด = {A:,} {unit}", fig_land(a, b, c, 1, vals)),
           (f"เหลือ {rem1:,} → B ได้ 1/{b} ของที่เหลือ = {B:,}", fig_land(a, b, c, 2, vals)),
           (f"เหลือ {rem2:,} → C ได้ 1/{c} ของที่เหลือ = {C:,}", fig_land(a, b, c, 3, vals)),
           (f"ส่วนสุดท้าย (สีเหลือง) = {rem2:,} − {C:,} = {D:,} {unit}", fig_land(a, b, c, 4, vals))]
    wrong = [C, T_ - T_ // a - T_ // b - T_ // c if T_ - T_ // a - T_ // b - T_ // c > 0 else D + max(1, T_ // 20), D + B]
    if i % 2 == 0:
        return mk(r, f"{who} {T_:,} บาท แบ่งให้ลูกคนแรก (A) 1/{a} ของทั้งหมด ลูกคนที่สอง (B) ได้ 1/{b} ของเงินที่เหลือ "
                     f"ลูกคนที่สาม (C) ได้ 1/{c} ของเงินที่เหลืออีก ที่เหลือทั้งหมดเป็นของลูกคนเล็ก ลูกคนเล็กได้เงินกี่บาท",
                  D, steps, wrong=wrong, unit=unit, sol=sol)
    return mk(r, f"{who} {T_:,} ไร่ แบ่งให้ลูกชาย A ได้ 1/{a} ของทั้งหมด B ได้ 1/{b} ของที่เหลือ และ C ได้ 1/{c} ของที่เหลืออีก ดังรูป "
                 f"ส่วนที่เหลือ (?) ให้ลูกคนเล็ก ลูกคนเล็กได้ที่ดินกี่ไร่", D, steps, wrong=wrong, unit=unit,
              fig=fig_land(a, b, c, 0), sol=sol)


@sub("3", "3.4", "เข้าสูตรแยกเศษส่วน (1/3 − 1/4)", "1/(n×(n+1)) = 1/n − 1/(n+1) ตัดกันเป็นทอดๆ")
def _(r, i):
    a = r.randint(2, 9); n = r.randint(4, 12)
    terms = [Fr(1, k * (k + 1)) for k in range(a, a + n)]
    show = " + ".join(fs(t) for t in terms[:3]) + " + … + " + fs(terms[-1])
    ans = Fr(1, a) - Fr(1, a + n)
    return mk(r, f"{show} มีค่าเท่าไร (มีทั้งหมด {n} พจน์)", ans, [
        f"สังเกตตัวส่วน: {a * (a + 1)} = {a}×{a + 1}, {(a + 1) * (a + 2)} = {a + 1}×{a + 2}, …",
        f"ใช้สูตร 1/(n×(n+1)) = 1/n − 1/(n+1) เช่น {fs(terms[0])} = 1/{a} − 1/{a + 1}",
        f"เมื่อบวกกัน ตัวกลางจะหักล้างกันหมด เหลือ 1/{a} − 1/{a + n}",
        f"= {fs(ans)}"], wrong=[Fr(1, a) - Fr(1, a + n + 1), Fr(1, a) - Fr(1, a + n - 1), Fr(n, a * (a + n + 1))], frac=True)


@sub("3", "3.5", "เข้าสูตรผลคูณเศษส่วนต่อเนื่อง", "เช่น (3/2)(4/3)(5/4)… ตัดกันเหลือตัวหัวกับตัวท้าย")
def _(r, i):
    a = r.choice([2, 3, 4]); n = r.randint(9, 40)
    if i % 2 == 0:
        ans = Fr(n + 1, a)
        return mk(r, f"(1 + 1/{a})(1 + 1/{a + 1})(1 + 1/{a + 2}) … (1 + 1/{n}) มีค่าเท่าไร", ans, [
            f"เขียนแต่ละวงเล็บใหม่: 1 + 1/{a} = {a + 1}/{a}, 1 + 1/{a + 1} = {a + 2}/{a + 1}, …, 1 + 1/{n} = {n + 1}/{n}",
            f"คูณกัน: ({a + 1}/{a}) × ({a + 2}/{a + 1}) × … × ({n + 1}/{n})",
            "ตัวบนของวงเล็บหนึ่ง ตัดกับตัวล่างของวงเล็บถัดไปได้หมด",
            f"เหลือ {n + 1}/{a} = {F(ans, True)}" + (f" = {mixed(ans)}" if ans.denominator > 1 else "")],
            wrong=[Fr(n, a), Fr(n + 1, a + 1), Fr(n + 2, a)], frac=True)
    ans = Fr(a - 1, n)
    return mk(r, f"(1 − 1/{a})(1 − 1/{a + 1})(1 − 1/{a + 2}) … (1 − 1/{n}) มีค่าเท่าไร", ans, [
        f"เขียนใหม่: 1 − 1/{a} = {a - 1}/{a}, 1 − 1/{a + 1} = {a}/{a + 1}, …, 1 − 1/{n} = {n - 1}/{n}",
        "คูณกัน ตัวล่างของวงเล็บหนึ่ง ตัดกับตัวบนของวงเล็บถัดไป",
        f"เหลือ {a - 1}/{n} = {F(ans, True)}"], wrong=[Fr(a, n), Fr(a - 1, n + 1), Fr(1, n - 1)], frac=True)


@sub("3", "3.6", "เปรียบเทียบ / เรียงลำดับเศษส่วน",
     "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 3 เรื่องเรียงเศษส่วนและแปลงเป็นทศนิยม", added=True)
def _(r, i):
    fr = set()
    while len(fr) < 4:
        fr.add(rfrac(r, 1, 11) if True else 0)
    fr = list(fr)
    s = sorted(fr)
    dec = [f"{fs(f)} ≈ {float(f):.3f}" for f in fr]
    if i % 2 == 0:
        ans = " < ".join(fs(f) for f in s)
        wrongs = []
        for _k in range(10):
            p = fr[:]; r.shuffle(p)
            if p != s:
                wrongs.append(" < ".join(fs(f) for f in p))
        return mk(r, f"ข้อใดเรียงเศษส่วน {', '.join(fs(f) for f in fr)} จากน้อยไปมากได้ถูกต้อง", ans,
                  ["วิธีง่าย: แปลงเป็นทศนิยม (เอาตัวบน ÷ ตัวล่าง) แล้วเทียบกัน"] + dec + [f"จึงเรียงได้ {ans}"], wrong=wrongs)
    big = s[-1]
    return mk(r, "เศษส่วนใดมีค่ามากที่สุด", fs(big), ["แปลงเป็นทศนิยมแล้วเทียบ"] + dec + [f"มากที่สุดคือ {fs(big)}"],
              wrong=[fs(f) for f in fr if f != big])


# ===========================================================================
# 4. ร้อยละ
# ===========================================================================
@sub("4", "4.1", "ค่าใช้จ่ายจากเงินเดือน (หักไปเรื่อยๆ)", "คิด % จากเงินที่ 'เหลือ' ในแต่ละขั้น")
def _(r, i):
    while True:
        S = r.randint(15, 45) * 1000
        a, b, c = r.choice([10, 15, 20, 25, 30]), r.choice([20, 25, 30, 40, 50]), r.choice([10, 20, 25, 50])
        x1 = Fr(S * a, 100); left1 = S - x1
        x2 = left1 * b / 100; left2 = left1 - x2
        x3 = left2 * c / 100; left3 = left2 - x3
        if all(v.denominator == 1 for v in (x1, x2, x3)):
            break
    return mk(r, f"พี่บีมีเงินเดือน {S:,} บาท จ่ายค่าเช่าห้อง {a}% ของเงินเดือน ใช้เป็นค่าอาหาร {b}% ของเงินที่เหลือ "
                 f"และให้แม่ {c}% ของเงินที่เหลืออีก พี่บีเหลือเงินกี่บาท", left3, [
        f"ค่าเช่า = {S:,} × {a}/100 = {F(x1)} เหลือ {F(left1)}",
        f"ค่าอาหาร = {F(left1)} × {b}/100 = {F(x2)} เหลือ {F(left2)}",
        f"ให้แม่ = {F(left2)} × {c}/100 = {F(x3)} เหลือ {F(left3)} บาท"],
        wrong=[S * (100 - a - b - c) / 100 if a + b + c < 100 else left3 + 500, left2, left3 + x3 // 2], unit="บาท")


@sub("4", "4.2", "ขาดทุนครั้งแรก แล้วตั้งราคาใหม่ให้กำไร", "หา 'ต้นทุน' ก่อนเสมอ แล้วค่อยคิดกำไร")
def _(r, i):
    while True:
        C = r.randint(10, 200) * 100
        x, y = r.choice([10, 12, 15, 16, 20, 25]), r.choice([5, 10, 15, 20, 25])
        P1 = Fr(C * (100 - x), 100); P2 = Fr(C * (100 + y), 100)
        if P1.denominator == 1 and P2.denominator == 1:
            break
    if i % 2 == 0:
        return mk(r, f"แม่ค้าขายกระเป๋าใบหนึ่งได้ {F(P1)} บาท ขาดทุน {x}% ถ้าต้องการกำไร {y}% ต้องขายราคาเท่าไร", P2, [
            f"ขาดทุน {x}% แปลว่าขายได้ {100 - x}% ของต้นทุน",
            f"ต้นทุน = {F(P1)} × 100/{100 - x} = {C:,} บาท",
            f"อยากได้กำไร {y}% → ขาย {100 + y}% ของทุน = {C:,} × {100 + y}/100 = {F(P2)} บาท"],
            wrong=[P1 * (100 + y) / 100, P1 + P1 * (x + y) / 100, P2 + C * x // 100], unit="บาท")
    return mk(r, f"ขายของได้ {F(P1)} บาท ขาดทุน {x}% ถ้าจะให้ได้กำไร {y}% ต้องขึ้นราคาอีกกี่บาท", P2 - P1, [
        f"ต้นทุน = {F(P1)} × 100/{100 - x} = {C:,}", f"ราคาที่ได้กำไร {y}% = {F(P2)}",
        f"ต้องขึ้นราคา = {F(P2)} − {F(P1)} = {F(P2 - P1)} บาท",
        f"(ทางลัด: ต่างกัน {x}% + {y}% = {x + y}% ของทุน = {F(P2 - P1)})"],
        wrong=[P1 * (x + y) / 100, C * y // 100, C * x // 100], unit="บาท")


@sub("4", "4.3", "ชอบนม ชอบชา ชอบทั้งสองอย่าง (หาส่วนต่าง)", "คนชอบอย่างน้อย 1 อย่าง = นม + ชา − ชอบทั้งคู่")
def _(r, i):
    while True:
        N = r.choice([40, 50, 60, 80, 100, 120, 200, 250])
        a, b = r.choice(range(30, 75, 5)), r.choice(range(25, 70, 5))
        c = r.choice(range(5, min(a, b), 5))
        if a + b - c <= 95 and all((N * p) % 100 == 0 for p in (a, b, c)):
            break
    A, B, Cc = N * a // 100, N * b // 100, N * c // 100
    either = A + B - Cc
    if i % 2 == 0:
        ans = N - either
        return mk(r, f"นักเรียน {N} คน ชอบดื่มนม {a}% ชอบดื่มชา {b}% และชอบทั้งสองอย่าง {c}% มีนักเรียนที่ไม่ชอบทั้งสองอย่างกี่คน", ans, [
            f"ชอบนม = {A} คน, ชอบชา = {B} คน, ชอบทั้งสอง = {Cc} คน",
            f"ชอบอย่างน้อย 1 อย่าง = {A} + {B} − {Cc} = {either} คน (ลบคนที่ถูกนับซ้ำ)",
            f"ไม่ชอบเลย = {N} − {either} = {ans} คน"], wrong=[N - A - B if N - A - B > 0 else ans + 3, ans + Cc, Cc], unit="คน")
    ans = A - Cc
    return mk(r, f"นักเรียน {N} คน ชอบดื่มนม {a}% ชอบดื่มชา {b}% และชอบทั้งสองอย่าง {c}% มีนักเรียนที่ชอบนมอย่างเดียวกี่คน", ans, [
        f"ชอบนม = {N} × {a}/100 = {A} คน (รวมคนที่ชอบทั้งสองด้วย)",
        f"ชอบทั้งสอง = {Cc} คน", f"ชอบนมอย่างเดียว = {A} − {Cc} = {ans} คน"], wrong=[A, B - Cc, A + Cc], unit="คน")


@sub("4", "4.4", "ร้อยละที่เพิ่มขึ้น / ลดลง", "% ที่เปลี่ยน = (ส่วนต่าง ÷ ราคาเดิม) × 100")
def _(r, i):
    p = r.choice([5, 10, 12, 15, 20, 25, 30, 40, 50])
    old = r.randint(2, 50) * 20
    up = i % 2 == 0
    new = old * (100 + p) // 100 if up else old * (100 - p) // 100
    if (old * p) % 100:
        old = 100 * r.randint(2, 30); new = old * (100 + p) // 100 if up else old * (100 - p) // 100
    word = "เพิ่มขึ้น" if up else "ลดลง"
    diff = abs(new - old)
    return mk(r, f"ราคาสินค้าเดิม {old:,} บาท ตอนนี้ราคา {new:,} บาท ราคา{word}กี่เปอร์เซ็นต์", p, [
        f"ส่วนต่าง = {max(new, old):,} − {min(new, old):,} = {diff:,} บาท",
        "ต้องเทียบกับ 'ราคาเดิม' เสมอ",
        f"% ที่{word} = {diff:,} ÷ {old:,} × 100 = {p}%"],
        wrong=[round(diff / new * 100, 2), p + 5, p * 2], unit="%")


@sub("4", "4.5", "ขึ้นราคา x% แล้วลดราคา x%", "ขึ้น 15% แล้วลด 15% ไม่ได้กลับมาเท่าเดิม! (ลดจากราคาที่ขึ้นแล้ว)")
def _(r, i):
    while True:
        x = r.choice([10, 15, 20, 25, 30])
        C = r.randint(5, 80) * 100
        up = Fr(C * (100 + x), 100); fin = up * (100 - x) / 100
        if fin.denominator == 1 and up.denominator == 1:
            break
    loss = C - fin
    ans = f"ขาดทุน {F(loss)} บาท"
    return mk(r, f"ร้านค้าซื้อพัดลมมา {C:,} บาท ติดราคาสูงกว่าทุน {x}% แล้วลดราคาให้ลูกค้า {x}% จากราคาที่ติดไว้ ร้านนี้กำไรหรือขาดทุนเท่าไร", ans, [
        f"ราคาติดป้าย = {C:,} × {100 + x}/100 = {F(up)}",
        f"ลดราคา {x}% ของ {F(up)} → ขายได้ {F(up)} × {100 - x}/100 = {F(fin)}",
        f"ขายได้ {F(fin)} น้อยกว่าทุน {C:,} → ขาดทุน {F(loss)} บาท",
        "เพราะ % ที่ลด คิดจากราคาที่สูงขึ้นแล้ว จึงลดได้มากกว่าที่ขึ้น"],
        wrong=["ไม่กำไรไม่ขาดทุน", f"กำไร {F(loss)} บาท", f"ขาดทุน {F(loss * 2)} บาท"])


@sub("4", "4.6", "ซื้อ n แถม 1 คิดเป็นส่วนลดกี่ %", "ซื้อ 10 แถม 1 → ได้ 11 ชิ้น จ่าย 10 → ลด 1/11 × 100")
def _(r, i):
    n = r.choice([1, 2, 3, 4, 5, 7, 9, 10, 19, 24])
    ans = round(100 / (n + 1), 2)
    return mk(r, f"ร้านขนมจัดโปร 'ซื้อ {n} แถม 1' คิดเป็นส่วนลดประมาณกี่เปอร์เซ็นต์ (ทศนิยม 2 ตำแหน่ง)", ans, [
        f"ได้ของทั้งหมด {n} + 1 = {n + 1} ชิ้น แต่จ่ายเงินแค่ {n} ชิ้น",
        f"ของฟรี 1 ชิ้น จากทั้งหมด {n + 1} ชิ้น = 1/{n + 1}",
        f"เป็นเปอร์เซ็นต์ = 1/{n + 1} × 100 ≈ {F(ans)}%"],
        wrong=[round(100 / n, 2), round(100 / (n + 2), 2), round(100 / (n + 1) + 1, 2)], unit="%")


@sub("4", "4.7", "ขายได้ราคาเท่ากัน กำไร x% ชิ้นหนึ่ง ขาดทุน x% อีกชิ้น", "ต้นทุนไม่เท่ากัน! ผลรวมจึงขาดทุนเสมอ")
def _(r, i):
    while True:
        x = r.choice([10, 20, 25, 50])
        P = r.randint(1, 60) * 30
        c1, c2 = Fr(P * 100, 100 + x), Fr(P * 100, 100 - x)
        if c1.denominator == 1 and c2.denominator == 1:
            break
    tot = c1 + c2; sell = 2 * P
    res = sell - tot
    ans = f"ขาดทุน {F(-res)} บาท" if res < 0 else ("ไม่กำไรไม่ขาดทุน" if res == 0 else f"กำไร {F(res)} บาท")
    return mk(r, f"ขายนาฬิกา 2 เรือน ราคาเรือนละ {P:,} บาท เรือนแรกได้กำไร {x}% เรือนที่สองขาดทุน {x}% รวมแล้วกำไรหรือขาดทุนเท่าไร", ans, [
        f"เรือนแรก ขาย = {100 + x}% ของทุน → ทุน = {P:,} × 100/{100 + x} = {F(c1)}",
        f"เรือนสอง ขาย = {100 - x}% ของทุน → ทุน = {P:,} × 100/{100 - x} = {F(c2)}",
        f"ทุนรวม = {F(tot)} แต่ขายได้รวม {F(sell)}", f"สรุป {ans}"],
        wrong=["ไม่กำไรไม่ขาดทุน", f"กำไร {F(abs(res))} บาท", f"ขาดทุน {F(P * x // 100)} บาท"])


@sub("4", "4.8", "ยอดขายเพิ่มขึ้นจากเดิมทุกไตรมาส", "เพิ่ม 20% = คูณ 1.2 ทุกครั้ง (คิดจากยอดล่าสุด)")
def _(r, i):
    p = r.choice([10, 20, 50])
    base = {10: 1000, 20: 125, 50: 8}[p]
    s = base * r.randint(2, 40)
    if p == 10:
        s = 1000 * r.randint(2, 30)
    qs = [Fr(s)]
    for _k in range(3):
        qs.append(qs[-1] * (100 + p) / 100)
    lines = [f"ไตรมาส {k + 2} = ไตรมาส {k + 1} × {100 + p}/100 = {F(qs[k])} × {100 + p}/100 = {F(qs[k + 1])}" for k in range(3)]
    if i % 2 == 0:
        return mk(r, f"ร้านขายยอดไตรมาสแรกได้ {s:,} บาท และยอดขายเพิ่มขึ้น {p}% จากไตรมาสก่อนหน้าทุกไตรมาส ไตรมาสที่ 4 ขายได้กี่บาท",
                  qs[3], lines, wrong=[s + s * 3 * p // 100, qs[2], qs[3] + s * p // 100], unit="บาท")
    tot = sum(qs)
    return mk(r, f"ร้านขายยอดไตรมาสแรกได้ {s:,} บาท และยอดขายเพิ่มขึ้น {p}% จากไตรมาสก่อนทุกไตรมาส ทั้งปี (4 ไตรมาส) ขายได้รวมกี่บาท",
              tot, lines + [f"รวม = {' + '.join(F(q) for q in qs)} = {F(tot)} บาท"], wrong=[tot - qs[3], 4 * s, tot + s // 10], unit="บาท")


@sub("4", "4.9", "ขายต่อกันหลายทอด หาต้นทุน", "ย้อนกลับทีละทอด: ราคาขาย ÷ (100+กำไร)/100")
def _(r, i):
    while True:
        c = r.randint(5, 100) * 100
        a, b = r.choice([100, 50, 25, 20]), r.choice([10, 20, 25, 50])
        p1 = Fr(c * (100 + a), 100); p2 = p1 * (100 + b) / 100
        if p1.denominator == 1 and p2.denominator == 1:
            break
    return mk(r, f"ครูเอซื้อสร้อยคอมา แล้วขายต่อให้ครูบีได้กำไร {a}% ครูบีขายต่อให้ครูซีได้กำไร {b}% ครูซีจ่ายไป {F(p2)} บาท ครูเอซื้อสร้อยมากี่บาท", c, [
        "คิดย้อนกลับจากคนสุดท้าย",
        f"ครูบีขายได้กำไร {b}% → {F(p2)} = {100 + b}% ของทุนครูบี → ทุนครูบี = {F(p2)} × 100/{100 + b} = {F(p1)}",
        f"ครูเอขายได้กำไร {a}% → {F(p1)} = {100 + a}% ของทุนครูเอ → ทุน = {F(p1)} × 100/{100 + a} = {c:,} บาท"],
        wrong=[p2 * (100 - a - b) / 100 if a + b < 100 else c + 100, p1, c + c * b // 100], unit="บาท")


@sub("4", "4.10", "ราคาขายจริงจากส่วนลด / ราคาที่ต้องการกำไร", "ลด d% → จ่าย (100−d)% | กำไร p% → ขาย (100+p)% ของทุน")
def _(r, i):
    if i % 3 == 0:
        M = r.randint(5, 200) * 100; d = r.choice([5, 10, 15, 20, 25, 30, 40])
        ans = M * (100 - d) // 100
        return mk(r, f"เสื้อติดป้ายราคา {M:,} บาท ลดราคา {d}% ต้องจ่ายเงินกี่บาท", ans, [
            f"ลด {d}% คือจ่ายเพียง {100 - d}%", f"{M:,} × {100 - d}/100 = {ans:,} บาท"],
            wrong=[M * d // 100, M - d, ans - M * d // 100 // 2], unit="บาท")
    if i % 3 == 1:
        while True:
            pr = r.randint(10, 300) * 10; d = r.choice([10, 15, 20, 25])
            M = Fr(pr * 100, 100 - d)
            if M.denominator == 1:
                break
        return mk(r, f"พัดลมลดราคา {d}% เหลือ {pr:,} บาท ราคาเดิมก่อนลดคือกี่บาท", M, [
            f"ลด {d}% แปลว่า {pr:,} บาท คือ {100 - d}% ของราคาเดิม",
            f"ราคาเดิม = {pr:,} × 100/{100 - d} = {F(M)} บาท",
            f"(ระวัง: ห้ามเอา {pr:,} + {d}% ของ {pr:,} เพราะ % คิดจากราคาเดิม)"],
            wrong=[pr * (100 + d) // 100, pr + d * 10, M + 100], unit="บาท")
    while True:
        C = r.randint(10, 200) * 100; p = r.choice([10, 20, 25, 30, 50]); d = r.choice([10, 20, 25])
        M = Fr(C * (100 + p), 100 - d)
        if M.denominator == 1:
            break
    return mk(r, f"ร้านค้าซื้อทีวีมา {C:,} บาท ต้องการลดราคา {d}% จากป้าย แล้วยังได้กำไร {p}% ต้องติดป้ายราคากี่บาท", M, [
        f"ราคาที่ขายจริงต้องได้กำไร {p}% = {C:,} × {100 + p}/100 = {C * (100 + p) // 100:,}",
        f"ราคานี้คือ {100 - d}% ของราคาป้าย → ป้าย = {C * (100 + p) // 100:,} × 100/{100 - d} = {F(M)} บาท"],
        wrong=[C * (100 + p + d) // 100, C * (100 + p) // 100, M + C // 10], unit="บาท")


@sub("4", "4.11", "ดอกเบี้ยเงินฝาก / ดอกเบี้ยเงินกู้", "ดอกเบี้ย = เงินต้น × อัตรา% × จำนวนปี")
def _(r, i):
    if i % 2 == 0:
        P = r.randint(1, 50) * 1000; rt = r.choice([1, 1.5, 2, 2.5, 3, 4, 5]); t = r.randint(1, 5)
        it = Fr(P) * Fr(str(rt)) / 100 * t
        return mk(r, f"ฝากเงิน {P:,} บาท ได้ดอกเบี้ย {F(rt)}% ต่อปี (ดอกเบี้ยไม่ทบต้น) เมื่อครบ {t} ปี จะมีเงินรวมกี่บาท", P + it, [
            f"ดอกเบี้ย 1 ปี = {P:,} × {F(rt)}/100 = {F(it / t)} บาท",
            f"{t} ปี = {F(it / t)} × {t} = {F(it)} บาท",
            f"เงินรวม = {P:,} + {F(it)} = {F(P + it)} บาท"], wrong=[it, P + it / t, P + it * 2], unit="บาท")
    while True:
        P = r.randint(2, 60) * 1000; rt = r.choice([5, 6, 8, 10, 12]); t = r.choice([1, 2, 3])
        tot = Fr(P * (100 + rt * t), 100); m = tot / (12 * t)
        if m.denominator == 1:
            break
    return mk(r, f"กู้เงิน {P:,} บาท ดอกเบี้ย {rt}% ต่อปี (ไม่ทบต้น) ผ่อนคืนเท่าๆ กันทุกเดือนเป็นเวลา {t} ปี ต้องผ่อนเดือนละกี่บาท", m, [
        f"ดอกเบี้ยทั้งหมด = {P:,} × {rt}/100 × {t} = {F(P * rt * t // 100)} บาท",
        f"ต้องคืนทั้งหมด = {P:,} + {F(P * rt * t // 100)} = {F(tot)} บาท",
        f"{t} ปี = {12 * t} เดือน → เดือนละ {F(tot)} ÷ {12 * t} = {F(m)} บาท"],
        wrong=[Fr(P, 12 * t), m + 50, tot / 12], unit="บาท")


@sub("4", "4.12", "การผสม (เกลือ / สารละลาย) และหาราคาเฉลี่ย",
     "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 4 เรื่องผสมเกลือ 2 ราคา และผสมความเข้มข้น", added=True)
def _(r, i):
    if i % 2 == 0:
        while True:
            a, b = r.randint(10, 30), r.randint(31, 60); m, n = r.randint(1, 6), r.randint(1, 6)
            avg = Fr(a * m + b * n, m + n)
            if avg.denominator == 1 and m != n:
                break
        return mk(r, f"เกลือเม็ดใหญ่ราคากิโลกรัมละ {a} บาท ผสมกับเกลือเม็ดเล็กกิโลกรัมละ {b} บาท ในอัตรา {m} : {n} (โดยน้ำหนัก) "
                     f"เกลือผสมมีต้นทุนกิโลกรัมละกี่บาท", avg, [
            f"สมมติใช้เม็ดใหญ่ {m} กก. = {a * m} บาท และเม็ดเล็ก {n} กก. = {b * n} บาท",
            f"รวม {m + n} กก. ราคา {a * m + b * n} บาท",
            f"เฉลี่ยกิโลกรัมละ {a * m + b * n} ÷ {m + n} = {F(avg)} บาท"],
            wrong=[Fr(a + b, 2) if Fr(a + b, 2) != avg else avg + 2, avg + 3, avg - 2], unit="บาท")
    while True:
        x, y = r.randint(1, 8) * 100, r.randint(1, 8) * 100; a, b = r.choice([10, 20, 25, 30, 40]), r.choice([5, 15, 50, 60])
        c = Fr(x * a + y * b, x + y)
        if c.denominator == 1 and x != y:
            break
    return mk(r, f"น้ำเชื่อมเข้มข้น {a}% จำนวน {x} กรัม ผสมกับน้ำเชื่อมเข้มข้น {b}% จำนวน {y} กรัม จะได้น้ำเชื่อมเข้มข้นกี่ %", c, [
        f"น้ำตาลในถ้วยแรก = {x} × {a}/100 = {x * a // 100} กรัม",
        f"น้ำตาลในถ้วยสอง = {y} × {b}/100 = {y * b // 100} กรัม",
        f"น้ำตาลรวม {(x * a + y * b) // 100} กรัม ในน้ำเชื่อมรวม {x + y} กรัม",
        f"ความเข้มข้น = {(x * a + y * b) // 100} ÷ {x + y} × 100 = {F(c)}%"],
        wrong=[Fr(a + b, 2) if Fr(a + b, 2) != c else c + 5, c + 3, a + b], unit="%")


# ===========================================================================
# 5. Pattern / สมการ
# ===========================================================================
@sub("5", "5.1", "อนุกรม / ลำดับ", "ดูผลต่าง หรือดูการคูณ ระหว่างตัวที่ติดกัน")
def _(r, i):
    k = i % 4
    if k == 0:
        a, d, n = r.randint(1, 20), r.randint(2, 9), r.randint(20, 80)
        seq = [a + d * j for j in range(5)]
        ans = a + (n - 1) * d
        return mk(r, f"ลำดับ {', '.join(map(str, seq))}, … พจน์ที่ {n} คือจำนวนใด", ans, [
            f"ผลต่างระหว่างตัวติดกัน = {d} เท่ากันทุกตัว", "พจน์ที่ n = ตัวแรก + (n − 1) × ผลต่าง",
            f"= {a} + ({n} − 1) × {d} = {a} + {(n - 1) * d} = {ans}"], wrong=[a + n * d, n * d, ans - a])
    if k == 1:
        a, d0, dd = r.randint(1, 10), r.randint(1, 5), r.randint(1, 4)
        seq = [a]
        for j in range(6):
            seq.append(seq[-1] + d0 + dd * j)
        diffs = [seq[j + 1] - seq[j] for j in range(5)]
        return mk(r, f"ลำดับ {', '.join(map(str, seq[:5]))}, … จำนวนถัดไปคือจำนวนใด", seq[5], [
            "ดูผลต่าง: " + ", ".join(map(str, diffs[:4])), f"ผลต่างเพิ่มขึ้นทีละ {dd}",
            f"ผลต่างต่อไป = {diffs[4]} → {seq[4]} + {diffs[4]} = {seq[5]}"], wrong=[seq[4] + diffs[3], seq[5] + dd, seq[6]])
    if k == 2:
        a, b = r.randint(0, 3), r.randint(1, 4)
        seq = [a, b]
        while len(seq) < 10:
            seq.append(seq[-1] + seq[-2])
        return mk(r, f"ลำดับ {', '.join(map(str, seq[:7]))}, … จำนวนที่ 10 คือจำนวนใด", seq[9], [
            "แต่ละจำนวน = ผลบวกของ 2 จำนวนก่อนหน้า",
            f"ต่อไป: {seq[7]} = {seq[5]}+{seq[6]}, {seq[8]} = {seq[6]}+{seq[7]}, {seq[9]} = {seq[7]}+{seq[8]}"],
            wrong=[seq[8], seq[10] if len(seq) > 10 else seq[9] + seq[8], seq[9] + 1])
    m, c, a = r.choice([2, 3]), r.choice([1, -1, 2]), r.randint(1, 5)
    seq = [a]
    for _k in range(5):
        seq.append(seq[-1] * m + c)
    cs = f"+ {c}" if c > 0 else f"− {-c}"
    return mk(r, f"ลำดับ {', '.join(map(str, seq[:5]))}, … จำนวนถัดไปคือจำนวนใด", seq[5], [
        f"สังเกต: ตัวถัดไป = ตัวก่อน × {m} {cs}",
        f"{seq[1]} = {seq[0]}×{m} {cs}, {seq[2]} = {seq[1]}×{m} {cs}, …",
        f"ตัวถัดไป = {seq[4]} × {m} {cs} = {seq[5]}"], wrong=[seq[4] * m, seq[5] + 2, seq[4] + (seq[4] - seq[3])])


OPS = [
    ("A ★ B = A × B + A + B", lambda a, b: a * b + a + b, "แทนค่า A และ B ลงในสูตร"),
    ("A ★ B = 2A − B", lambda a, b: 2 * a - b, "แทนค่า A และ B ลงในสูตร"),
    ("A ★ B = B² + (B + A)(B − A) + A²", lambda a, b: 2 * b * b,
     "ทางลัด: (B+A)(B−A) = B² − A² ดังนั้นสูตร = B² + B² − A² + A² = 2B² (ไม่ขึ้นกับ A เลย!)"),
    ("A ★ B = (A + B) × (A − B)", lambda a, b: (a + b) * (a - b), "แทนค่า A และ B ลงในสูตร"),
]


@sub("5", "5.2", "สมการสัญลักษณ์ (กำหนดความหมายใหม่)", "เช่น A*B = B² + (B+A)(B−A) + A² → แทนค่าตามสูตรทีละวงเล็บ")
def _(r, i):
    txt, fn, hint = OPS[i % len(OPS)]
    while True:
        a, b, c = r.randint(1, 6), r.randint(1, 6), r.randint(1, 6)
        x = fn(a, b); ans = fn(x, c)
        if abs(ans) < 5000 and x > 0:
            break
    return mk(r, f"กำหนดให้ {txt}  ค่าของ ({a} ★ {b}) ★ {c} เท่ากับเท่าไร", ans, [
        hint, f"ทำในวงเล็บก่อน: {a} ★ {b} = {F(x)}", f"แล้ว {F(x)} ★ {c} = {F(ans)}"],
        wrong=[fn(a, fn(b, c)) if fn(a, fn(b, c)) != ans else ans + 4, x + c, ans * 2 if ans else 3])


ITEMS2 = [("ปากกา", "ด้าม", "สมุด", "เล่ม"), ("มังคุด", "กิโลกรัม", "มะม่วง", "กิโลกรัม"), ("ดินสอ", "แท่ง", "ยางลบ", "ก้อน"),
          ("ไอศกรีม", "ถ้วย", "ขนมปัง", "ชิ้น")]


@sub("5", "5.3", "สมการ 2 ตัวแปร (X และ Y) ตัดให้เหลือตัวเดียว", "บวก/ลบสมการ เพื่อกำจัดตัวแปรหนึ่งออก")
def _(r, i):
    n1, u1, n2, u2 = r.choice(ITEMS2)
    while True:
        x, y = r.randint(5, 60), r.randint(5, 60)
        a, b = r.randint(1, 6), r.randint(1, 6)
        if a > b and x > y:
            break
    P, Q = a * x + b * y, b * x + a * y
    s, d = x + y, x - y
    ask_y = i % 2 == 1
    ans = y if ask_y else x
    return mk(r, f"ซื้อ{n1} {a} {u1} กับ{n2} {b} {u2} จ่าย {P:,} บาท แต่ถ้าซื้อ{n1} {b} {u1} กับ{n2} {a} {u2} จ่าย {Q:,} บาท "
                 f"{n2 if ask_y else n1}ราคา{u2 if ask_y else u1}ละกี่บาท", ans, [
        f"ให้ {n1} = X บาท, {n2} = Y บาท → {a}X + {b}Y = {P:,} และ {b}X + {a}Y = {Q:,}",
        f"บวก 2 สมการ: {a + b}X + {a + b}Y = {P + Q:,} → X + Y = {s}",
        f"ลบ 2 สมการ: {a - b}X − {a - b}Y = {P - Q:,} → X − Y = {d}",
        f"X = ({s} + {d}) ÷ 2 = {x}, Y = ({s} − {d}) ÷ 2 = {y}",
        f"ตอบ {ans} บาท"], wrong=[x if ask_y else y, s, abs(d) if abs(d) else ans + 3], unit="บาท")


@sub("5", "5.4", "สมการตัวแปรเดียว (คนเข้าชม กับยอดเงินที่เก็บได้)", "สมมติให้ทุกคนเป็นแบบที่ถูกกว่า แล้วดูเงินที่เกินมา")
def _(r, i):
    a, b = r.choice([(200, 150), (120, 80), (100, 60), (250, 150), (50, 30)])
    A, K = r.randint(10, 120), r.randint(10, 120)
    N, R = A + K, a * A + b * K
    if i % 2 == 0:
        return mk(r, f"สวนน้ำเก็บค่าเข้าผู้ใหญ่คนละ {a} บาท เด็กคนละ {b} บาท วันหนึ่งมีคนเข้า {N} คน เก็บเงินได้ {R:,} บาท มีผู้ใหญ่กี่คน", A, [
            f"สมมติทุกคนเป็นเด็ก: {N} × {b} = {N * b:,} บาท",
            f"เงินจริงมากกว่า {R:,} − {N * b:,} = {R - N * b:,} บาท",
            f"ผู้ใหญ่ 1 คน จ่ายมากกว่าเด็ก {a - b} บาท",
            f"จำนวนผู้ใหญ่ = {R - N * b:,} ÷ {a - b} = {A} คน"], wrong=[K, A + 5, N // 2], unit="คน")
    diff = abs(A - K)
    word = "มากกว่า" if A > K else "น้อยกว่า"
    ans = f"{word} {diff} คน" if diff else "เท่ากัน"
    return mk(r, f"สวนน้ำเก็บค่าเข้าผู้ใหญ่คนละ {a} บาท เด็กคนละ {b} บาท วันหนึ่งมีคนเข้า {N} คน เก็บเงินได้ {R:,} บาท "
                 f"ผู้ใหญ่มากกว่าหรือน้อยกว่าเด็กกี่คน", ans, [
        f"สมมติทุกคนเป็นเด็ก: {N} × {b} = {N * b:,} บาท → ขาดไป {R - N * b:,} บาท",
        f"ผู้ใหญ่ = {R - N * b:,} ÷ {a - b} = {A} คน, เด็ก = {N} − {A} = {K} คน",
        f"ผู้ใหญ่{word}เด็ก {diff} คน"],
        wrong=[f"{'น้อยกว่า' if A > K else 'มากกว่า'} {diff} คน", f"{word} {diff + 4} คน", f"{word} {diff * 2 + 2} คน",
               f"{word} {diff + 10} คน", "เท่ากัน"])


@sub("5", "5.5", "สมการตัวแปรเดียว (จำนวนสัตว์ที่เลี้ยง)", "สมมติทุกตัวมี 2 ขา แล้วดูขาที่เกินมา")
def _(r, i):
    pair = r.choice([("ไก่", 2, "วัว", 4), ("เป็ด", 2, "หมู", 4), ("ไก่", 2, "กระต่าย", 4)])
    n1, l1, n2, l2 = pair
    x, y = r.randint(5, 60), r.randint(5, 60)
    H, L = x + y, l1 * x + l2 * y
    ans = y if i % 2 == 0 else x
    ask = n2 if i % 2 == 0 else n1
    return mk(r, f"ฟาร์มหนึ่งเลี้ยง{n1}กับ{n2} นับหัวได้ {H} หัว นับขาได้ {L} ขา มี{ask}กี่ตัว", ans, [
        f"สมมติทุกตัวเป็น{n1} (มี {l1} ขา): {H} × {l1} = {H * l1} ขา",
        f"ขาเกินมา {L} − {H * l1} = {L - H * l1} ขา เพราะ{n2}มีขามากกว่า {l2 - l1} ขา",
        f"{n2} = {L - H * l1} ÷ {l2 - l1} = {y} ตัว, {n1} = {H} − {y} = {x} ตัว",
        f"ตอบ {ans} ตัว"], wrong=[x if i % 2 == 0 else y, H // 2 if H // 2 != ans else ans + 2, L // 4], unit="ตัว")


@sub("5", "5.6", "นับจำนวนเลขโดดที่ใช้ (เช่น เลข 5 ใช้กี่ตัว)", "นับแยกทีละหลัก: หลักหน่วย หลักสิบ หลักร้อย")
def _(r, i):
    d = r.randint(1, 9); N = r.randint(10, 99) * 10 + r.choice([0, 0, 5])
    places = []
    for p, name in [(1, "หลักหน่วย"), (10, "หลักสิบ"), (100, "หลักร้อย")]:
        c = sum(1 for k in range(1, N + 1) if (k // p) % 10 == d and k >= p)
        if c:
            places.append((name, c))
    ans = sum(c for _n, c in places)
    return mk(r, f"เขียนจำนวนนับตั้งแต่ 1 ถึง {N:,} ต้องเขียนเลข {d} ทั้งหมดกี่ตัว", ans,
              [f"นับว่าเลข {d} ไปอยู่ในแต่ละหลักกี่ครั้ง"] + [f"{n}: {c} ครั้ง" for n, c in places] +
              [f"รวม = {' + '.join(str(c) for _n, c in places)} = {ans} ตัว"],
              wrong=[N // 10, ans - places[-1][1] if len(places) > 1 else ans + 10, ans + 10], unit="ตัว")


@sub("5", "5.7", "จำนวนเลข 0 ลงท้าย (N!)", "นับจำนวนตัว 5 : N÷5 + N÷25 + N÷125 … (ปัดเศษทิ้ง)")
def _(r, i):
    N = r.randint(30, 900)
    parts, p = [], 5
    while p <= N:
        parts.append((p, N // p)); p *= 5
    ans = sum(v for _p, v in parts)
    return mk(r, f"ถ้า N! = 1 × 2 × 3 × … × N แล้ว {N}! มีเลข 0 ลงท้ายกี่ตัว", ans, [
        "เลข 0 ท้ายเกิดจาก 2 × 5 = 10 และตัว 2 มีเยอะกว่าเสมอ จึงนับแค่จำนวนตัว 5",
        *[f"{N} ÷ {p} = {v} (ปัดเศษทิ้ง)" for p, v in parts],
        f"รวม = {' + '.join(str(v) for _p, v in parts)} = {ans} ตัว"],
        wrong=[N // 5, N // 10, ans + 1], unit="ตัว")


@sub("5", "5.8", "หา pattern ว่าตัวที่ N คืออะไร", "ลำดับวนซ้ำ → ใช้เศษจากการหาร | ลำดับ 1,2,2,3,3,3 → ใช้ผลบวกสะสม")
def _(r, i):
    if i % 2 == 0:
        cyc = r.choice([["แดง", "เหลือง", "เขียว", "ฟ้า"], ["A", "B", "C", "D", "E"], ["○", "△", "□"],
                        ["แมว", "หมา", "ไก่", "ปลา", "นก", "เป็ด"]])
        k = r.randint(100, 999)
        L = len(cyc); rem = k % L
        ans = cyc[rem - 1]
        return mk(r, f"เรียงของวนซ้ำแบบนี้ {', '.join(cyc)}, {', '.join(cyc)}, … ตัวที่ {k} คืออะไร", ans, [
            f"รูปแบบวนซ้ำทุก {L} ตัว", f"{k} ÷ {L} = {k // L} เศษ {rem}",
            ("เศษ 0 หมายถึงเป็นตัวสุดท้ายของรอบ" if rem == 0 else f"เศษ {rem} หมายถึงตัวที่ {rem} ของรอบ") + f" → {ans}"],
            wrong=[c for c in cyc if c != ans] + ["ม่วง", "Z", "☆", "ช้าง"])
    k = r.randint(50, 700)
    n = 1
    while n * (n + 1) // 2 < k:
        n += 1
    return mk(r, f"ลำดับ 1, 2, 2, 3, 3, 3, 4, 4, 4, 4, … (เลข n เขียนซ้ำ n ครั้ง) ตัวที่ {k} คือจำนวนใด", n, [
        "เลข 1 ถึง n ใช้ไปทั้งหมด 1 + 2 + … + n = n(n+1)/2 ตัว",
        f"n = {n - 1}: ใช้ไป {(n - 1) * n // 2} ตัว (ยังไม่ถึง {k})",
        f"n = {n}: ใช้ไป {n * (n + 1) // 2} ตัว (เลยหรือถึง {k} แล้ว)",
        f"ดังนั้นตัวที่ {k} คือ {n}"], wrong=[n - 1, n + 1, k // n])


@sub("5", "5.9", "สูตรผลบวก 1 + 2 + … + N", "ผลบวก = N × (N + 1) ÷ 2")
def _(r, i):
    if i % 2 == 0:
        N = r.randint(20, 300)
        ans = N * (N + 1) // 2
        return mk(r, f"1 + 2 + 3 + … + {N} มีค่าเท่าไร", ans, [
            "จับคู่หัว-ท้าย: 1+N, 2+(N−1), … ได้คู่ละ N+1 เท่ากันหมด",
            f"สูตร = N × (N + 1) ÷ 2 = {N} × {N + 1} ÷ 2 = {ans:,}"], wrong=[N * N // 2, N * (N - 1) // 2, ans + N])
    a, b = r.randint(10, 100), r.randint(120, 400)
    ans = b * (b + 1) // 2 - (a - 1) * a // 2
    return mk(r, f"{a} + {a + 1} + {a + 2} + … + {b} มีค่าเท่าไร", ans, [
        f"ผลบวก 1 ถึง {b} = {b} × {b + 1} ÷ 2 = {b * (b + 1) // 2:,}",
        f"ลบผลบวก 1 ถึง {a - 1} = {a - 1} × {a} ÷ 2 = {(a - 1) * a // 2:,}",
        f"ตอบ {b * (b + 1) // 2:,} − {(a - 1) * a // 2:,} = {ans:,}"],
        wrong=[b * (b + 1) // 2 - a * (a + 1) // 2, ans + a, (a + b) * (b - a) // 2])


@sub("5", "5.10", "ผลรวมของจำนวน (อนุกรมเลขคณิต)", "จำนวนพจน์ = (ตัวท้าย − ตัวแรก) ÷ ผลต่าง + 1")
def _(r, i):
    a, d = r.randint(1, 20), r.randint(2, 9); n = r.randint(15, 60)
    last = a + (n - 1) * d
    if i % 2 == 0:
        S = (a + last) * n // 2
        return mk(r, f"{a} + {a + d} + {a + 2 * d} + … + {last} มีค่าเท่าไร", S, [
            f"จำนวนพจน์ = ({last} − {a}) ÷ {d} + 1 = {n} ตัว",
            f"ผลบวก = (ตัวแรก + ตัวท้าย) × จำนวนพจน์ ÷ 2 = ({a} + {last}) × {n} ÷ 2 = {S:,}"],
            wrong=[(a + last) * (n - 1) // 2, S + last, (a + last) * n])
    return mk(r, f"ลำดับ {a}, {a + d}, {a + 2 * d}, …, {last} มีทั้งหมดกี่จำนวน", n, [
        f"จำนวนพจน์ = (ตัวท้าย − ตัวแรก) ÷ ผลต่าง + 1",
        f"= ({last} − {a}) ÷ {d} + 1 = {n - 1} + 1 = {n}"], wrong=[n - 1, n + 1, last // d], unit="จำนวน")


@sub("5", "5.11", "ลำดับ 1, 2, 2, 3, 3, 3 = N(N+1)/2", "เลข 1 ถึง N เขียนซ้ำตามค่าตัวเอง มีทั้งหมด N(N+1)/2 ตัว")
def _(r, i):
    N = r.randint(8, 40) if i % 2 == 0 else r.randint(4, 10)
    if i % 2 == 0:
        ans = N * (N + 1) // 2
        return mk(r, f"เขียนลำดับ 1, 2, 2, 3, 3, 3, … ไปจนเลข {N} ครบ {N} ตัว จะมีทั้งหมดกี่ตัว", ans, [
            f"มีเลข 1 หนึ่งตัว, เลข 2 สองตัว, …, เลข {N} อีก {N} ตัว",
            f"รวม = 1 + 2 + … + {N} = {N} × {N + 1} ÷ 2 = {ans}"], wrong=[N * N, ans - N, ans + N + 1], unit="ตัว")
    ans = N * (N + 1) * (2 * N + 1) // 6
    return mk(r, f"ผลบวกของทุกตัวในลำดับ 1, 2, 2, 3, 3, 3, … จนเลข {N} ครบ {N} ตัว เท่ากับเท่าไร", ans, [
        "เลข k เขียน k ครั้ง → รวมได้ k × k",
        f"ผลรวม = 1×1 + 2×2 + … + {N}×{N} = " + " + ".join(str(k * k) for k in range(1, N + 1)),
        f"= {ans}"], wrong=[N * (N + 1) // 2, ans - N * N, ans + N])


@sub("5", "5.12", "โจทย์อายุ", "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 5 เรื่องอายุพ่อ-ลูก", added=True)
def _(r, i):
    while True:
        m = r.choice([2, 3, 4]); y = r.randint(2, 12); child_future = r.randint(6, 20)
        father_future = m * child_future; D = father_future - child_future
        c = child_future - y
        if c > 0 and D >= 18:
            break
    return mk(r, f"ปัจจุบันพ่ออายุมากกว่ากัปตัน {D} ปี อีก {y} ปีข้างหน้า พ่อจะมีอายุเป็น {m} เท่าของกัปตัน ปัจจุบันกัปตันอายุกี่ปี", c, [
        "อายุของ 2 คนต่างกันเท่าเดิมเสมอ",
        f"ตอนนั้นพ่อ = {m} ส่วน กัปตัน = 1 ส่วน → ต่างกัน {m - 1} ส่วน = {D} ปี",
        f"1 ส่วน = {D} ÷ {m - 1} = {child_future} ปี (อายุกัปตันอีก {y} ปีข้างหน้า)",
        f"ปัจจุบันกัปตันอายุ {child_future} − {y} = {c} ปี"],
        wrong=[child_future, c + y + 1, D // m], unit="ปี")


@sub("5", "5.13", "วันในปฏิทิน (วนรอบ 7 วัน)", "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 5 เรื่องวันในสัปดาห์", added=True)
def _(r, i):
    d0 = r.randint(0, 6)
    if i % 2 == 0:
        a = r.randint(1, 10); b = r.randint(a + 5, 31)
        diff = b - a; ans = DAYS[(d0 + diff) % 7]
        return mk(r, f"ถ้าวันที่ {a} ของเดือนหนึ่งเป็น{DAYS[d0]} แล้ววันที่ {b} ของเดือนเดียวกันเป็นวันอะไร", ans, [
            f"ห่างกัน {b} − {a} = {diff} วัน", f"1 สัปดาห์มี 7 วัน: {diff} ÷ 7 = {diff // 7} เศษ {diff % 7}",
            f"นับต่อจาก{DAYS[d0]} ไปอีก {diff % 7} วัน → {ans}"], wrong=[DAYS[(d0 + diff + 1) % 7], DAYS[(d0 + diff - 1) % 7], DAYS[d0]] + [DAYS[(d0 + diff + k) % 7] for k in (2, 3, 4)])
    n = r.randint(30, 400); ans = DAYS[(d0 + n) % 7]
    return mk(r, f"วันนี้เป็น{DAYS[d0]} อีก {n} วันข้างหน้าจะเป็นวันอะไร", ans, [
        f"ทุก 7 วันจะกลับมาเป็นวันเดิม", f"{n} ÷ 7 = {n // 7} เศษ {n % 7}",
        f"นับต่อจาก{DAYS[d0]} ไปอีก {n % 7} วัน → {ans}"], wrong=[DAYS[(d0 + n + 1) % 7], DAYS[(d0 + n - 1) % 7], DAYS[(d0 + n + 3) % 7], DAYS[(d0 + n + 2) % 7]])


# ===========================================================================
# 6. มุม / เรขาคณิต
# ===========================================================================
POLY = {3: "สามเหลี่ยม", 4: "สี่เหลี่ยม", 5: "ห้าเหลี่ยม", 6: "หกเหลี่ยม", 7: "เจ็ดเหลี่ยม", 8: "แปดเหลี่ยม", 9: "เก้าเหลี่ยม",
        10: "สิบเหลี่ยม", 12: "สิบสองเหลี่ยม", 15: "สิบห้าเหลี่ยม", 18: "สิบแปดเหลี่ยม", 20: "ยี่สิบเหลี่ยม"}


def _sum180_panel():
    return ("สามเหลี่ยม 1 รูป มีมุม 3 มุม ต่อกันได้เส้นตรงพอดี = 180°",
            fig_straight([55, 70, 55], ["a", "b", "c"], total="a + b + c = 180°"))


@sub("6", "6.1", "ผลรวมมุมภายในรูปหลายเหลี่ยม", "ผลรวมมุมภายใน = (n − 2) × 180°")
def _(r, i):
    n = r.choice([5, 6, 7, 8, 9, 10, 12])
    S = (n - 2) * 180
    sol = [(f"ลากเส้นทแยงมุมจากมุมเดียว แบ่งรูปได้สามเหลี่ยม {n} − 2 = {n - 2} รูป", fig_poly(n, "tri")),
           _sum180_panel(),
           (f"สามเหลี่ยม {n - 2} รูป × 180° = {S:,}°", fig_poly(n, "tri", center_text=f"{S:,}°"))]
    if i % 2 == 0:
        return mk(r, f"รูป{POLY[n]} ({n} เหลี่ยม) ดังรูป มีผลรวมของมุมภายในกี่องศา", S, [
            f"ลากเส้นจากมุมหนึ่ง แบ่งเป็นสามเหลี่ยมได้ n − 2 = {n - 2} รูป",
            "สามเหลี่ยม 1 รูป มีมุมรวม 180°", f"รวม = {n - 2} × 180 = {S:,}°"],
            wrong=[n * 180, (n - 1) * 180, (n - 3) * 180], unit="องศา", fig=fig_poly(n), sol=sol)
    return mk(r, f"รูปหลายเหลี่ยมรูปหนึ่งมีผลรวมของมุมภายใน {S:,} องศา รูปนี้มีกี่ด้าน", n, [
        f"(n − 2) × 180 = {S:,}", f"n − 2 = {S:,} ÷ 180 = {n - 2}", f"n = {n}"],
        wrong=[n - 2, n + 1, n - 1], unit="ด้าน",
        sol=[(f"{S:,} ÷ 180 = {n - 2} → มีสามเหลี่ยม {n - 2} รูป", fig_poly(n, "tri")),
             (f"สามเหลี่ยม {n - 2} รูป ต้องใช้รูปที่มี {n} ด้าน", fig_poly(n, "plain", center_text=f"{n} ด้าน"))])


@sub("6", "6.2", "จำนวนเส้นทแยงมุม", "เส้นทแยงมุม = N(N − 3) ÷ 2")
def _(r, i):
    n = r.choice([5, 6, 7, 8, 9, 10, 12])
    D = n * (n - 3) // 2
    sol = [(f"จากมุมเดียว ลากไปมุมอื่นได้ {n} − 3 = {n - 3} เส้น (ไม่นับตัวเองและ 2 มุมข้างๆ)", fig_poly(n, "from0")),
           (f"ทำทุกมุม: {n} × {n - 3} = {n * (n - 3)} แต่ 1 เส้นถูกนับ 2 ครั้ง → ÷ 2 = {D} เส้น", fig_poly(n, "all"))]
    if i % 2 == 0:
        return mk(r, f"รูป{POLY[n]} ({n} เหลี่ยม) ดังรูป มีเส้นทแยงมุมทั้งหมดกี่เส้น", D, [
            f"จากแต่ละมุม ลากไปมุมอื่นได้ n − 3 = {n - 3} เส้น",
            f"{n} มุม × {n - 3} = {n * (n - 3)} แต่นับซ้ำ 2 รอบ จึง ÷ 2",
            f"= {n} × {n - 3} ÷ 2 = {D} เส้น"], wrong=[n * (n - 3), n * (n - 1) // 2, D + n], unit="เส้น",
            fig=fig_poly(n), sol=sol)
    return mk(r, f"รูปหลายเหลี่ยมรูปหนึ่งมีเส้นทแยงมุม {D} เส้น รูปนี้มีกี่ด้าน", n, [
        f"N(N − 3) ÷ 2 = {D} → N(N − 3) = {2 * D}", f"ลองหาเลขที่คูณกับ (ตัวมัน − 3) แล้วได้ {2 * D}: {n} × {n - 3} = {2 * D}",
        f"N = {n}"], wrong=[n + 1, n - 1, n + 3], unit="ด้าน", sol=sol)


@sub("6", "6.3", "เส้นทแยงมุมที่ไม่ผ่านจุดศูนย์กลาง", "รูปหลายเหลี่ยมด้านเท่า (จำนวนด้านคู่) มีเส้นผ่านศูนย์กลาง N/2 เส้น")
def _(r, i):
    n = r.choice([6, 8, 10, 12, 14, 16])
    D = n * (n - 3) // 2
    c = n // 2
    return mk(r, f"รูป {n} เหลี่ยมด้านเท่ามุมเท่า ดังรูป มีเส้นทแยงมุมที่ 'ไม่ผ่าน' จุดศูนย์กลางกี่เส้น", D - c, [
        f"เส้นทแยงมุมทั้งหมด = {n} × {n - 3} ÷ 2 = {D} เส้น",
        f"เส้นที่ผ่านจุดศูนย์กลาง = เชื่อมมุมตรงข้ามกัน = {n} ÷ 2 = {c} เส้น",
        f"ไม่ผ่านจุดศูนย์กลาง = {D} − {c} = {D - c} เส้น"], wrong=[D, D - n, c], unit="เส้น", fig=fig_poly(n),
        sol=[(f"เส้นทแยงมุมทั้งหมด {D} เส้น", fig_poly(n, "all")),
             (f"เส้นสีแดงผ่านจุดศูนย์กลาง (มุมตรงข้ามกัน) มี {c} เส้น → เหลือ {D} − {c} = {D - c} เส้น", fig_poly(n, "center"))])


@sub("6", "6.4", "ขนาดของแต่ละมุมในรูปหลายเหลี่ยมด้านเท่า", "แต่ละมุม = (n − 2) × 180 ÷ n")
def _(r, i):
    n = r.choice([3, 4, 5, 6, 8, 9, 10, 12, 15, 18, 20])
    each = Fr((n - 2) * 180, n)
    ext = Fr(360, n)
    if i % 2 == 0:
        return mk(r, f"รูป {n} เหลี่ยมด้านเท่ามุมเท่า ดังรูป มุมที่แรเงามีขนาดกี่องศา", each, [
            f"ผลรวมมุมภายใน = ({n} − 2) × 180 = {(n - 2) * 180:,}°", f"มีมุมเท่ากัน {n} มุม",
            f"แต่ละมุม = {(n - 2) * 180:,} ÷ {n} = {F(each)}°"], wrong=[Fr(360, n), Fr(180 * n, n + 2), each + 10],
            unit="องศา", fig=fig_poly(n, "angle", "?"),
            sol=[(f"ผลรวมมุมภายใน = ({n} − 2) × 180 = {(n - 2) * 180:,}°", fig_poly(n, "tri", center_text=f"{(n - 2) * 180:,}°")),
                 (f"แบ่งเท่าๆ กัน {n} มุม → มุมละ {F(each)}°", fig_poly(n, "angle", f"{F(each)}°"))])
    return mk(r, f"รูป {n} เหลี่ยมด้านเท่ามุมเท่า ดังรูป มุมภายนอก (สีเขียว) มีขนาดกี่องศา", ext, [
        "ผลรวมมุมภายนอกของทุกรูปหลายเหลี่ยม = 360° เสมอ", f"แต่ละมุมภายนอก = 360 ÷ {n} = {F(ext)}°",
        f"(ตรวจ: มุมภายใน {F(each)} + มุมภายนอก {F(ext)} = 180°)"], wrong=[each, Fr(180, n), ext * 2], unit="องศา",
        fig=fig_poly(n, "ext", "?"),
        sol=[("เดินรอบรูป 1 รอบ หมุนตัวรวมกัน 360° = มุมภายนอกทุกมุมรวมกัน", fig_poly(n, "ext", "?", center_text="360°")),
             (f"มุมภายนอก = 360 ÷ {n} = {F(ext)}° และ มุมใน + มุมนอก = 180°", fig_poly(n, "both", f"{F(each)}°", f"{F(ext)}°"))])


def fig_clock(H, M, mode="plain"):
    c, R = (110, 110), 92
    b = [CI(c, R, "#fff", INK, 3)]
    for k in range(60):
        b.append(L(cpt(c, k * 6, R - 2), cpt(c, k * 6, R - (10 if k % 5 == 0 else 5)), INK, 2 if k % 5 == 0 else 1))
    for k in range(1, 13):
        p = cpt(c, k * 30, R - 22)
        b.append(T(p[0], p[1], k, 14, bold=True))
    ha, ma = 30 * (H % 12) + M / 2, 6 * M
    if mode == "min" and ma:
        b.append(wedge_cw(c, 0, ma, 66, SKY, BLUE, f"{F(ma)}°", 40, op=.85))
    if mode == "hour" and ha:
        b.append(wedge_cw(c, 0, ha, 60, HL, HLS, f"{F(ha)}°", 38, op=.85))
    if mode == "between":
        lo, hi = sorted([ha, ma])
        d = hi - lo
        if d > 180:
            lo, d = hi, 360 - d
        if d:
            b.append(wedge_cw(c, lo, d, 66, GOOD, GOODS, f"{F(d)}°", 42 if d > 40 else 82, op=.9))
    b.append(L(c, cpt(c, ha, 50), INK, 6))
    b.append(L(c, cpt(c, ma, 76), BLUE, 3))
    b.append(CI(c, 5, INK, INK, 1))
    return svg(220, 220, b, 220)


@sub("6", "6.5", "มุมระหว่างเข็มสั้นกับเข็มยาว", "เข็มยาว 6°/นาที | เข็มสั้น 30°/ชม. + 0.5°/นาที")
def _(r, i):
    H, M = r.randint(1, 12), r.choice(range(5, 60, 5))
    hour = Fr(30 * (H % 12)) + Fr(M, 2)
    mn = 6 * M
    ang = abs(hour - mn)
    ang = min(ang, 360 - ang)
    return mk(r, f"นาฬิกาบอกเวลา {H:02d}:{M:02d} น. ดังรูป เข็มสั้นกับเข็มยาวทำมุมกันกี่องศา (มุมที่เล็กกว่า)", ang, [
        f"เข็มยาวเดินนาทีละ 6° → {M} นาที = {mn}° (นับจากเลข 12)",
        f"เข็มสั้นเดินชั่วโมงละ 30° และนาทีละ 0.5° → {H % 12} × 30 + {M} × 0.5 = {F(hour)}°",
        f"มุมระหว่างเข็ม = |{F(hour)} − {mn}| = {F(abs(hour - mn))}°" + (f" → มุมเล็ก = 360 − {F(abs(hour - mn))} = {F(ang)}°" if abs(hour - mn) > 180 else "")],
        wrong=[abs(30 * (H % 12) - mn) if abs(30 * (H % 12) - mn) <= 180 else 360 - abs(30 * (H % 12) - mn), ang + 5, 360 - ang],
        unit="องศา", fig=fig_clock(H, M),
        sol=[(f"เข็มยาว (สีน้ำเงิน) {M} นาที × 6° = {mn}° นับจากเลข 12", fig_clock(H, M, "min")),
             (f"เข็มสั้น {H % 12} × 30° + {M} × 0.5° = {F(hour)}°", fig_clock(H, M, "hour")),
             (f"มุมระหว่างเข็ม = {F(ang)}°", fig_clock(H, M, "between"))])


@sub("6", "6.6", "มุมภายในสามเหลี่ยม", "มุมภายในสามเหลี่ยมรวมกัน = 180°")
def _(r, i):
    if i % 2 == 0:
        a, b = r.randint(25, 90), r.randint(25, 70)
        if a + b >= 165:
            b = 30
        c = 180 - a - b
        P = tri_pts(a, b)
        return mk(r, f"จากรูป สามเหลี่ยม ABC มีมุม A = {a}° และมุม B = {b}° มุม C มีขนาดกี่องศา", c, [
            "มุมภายในสามเหลี่ยมรวมกันได้ 180°", f"มุม C = 180 − {a} − {b} = {c}°"],
            wrong=[360 - a - b, 90 - b if 90 - b > 0 else c + 10, c + 10], unit="องศา",
            fig=fig_tri(P, [f"{a}°", f"{b}°", "?"], hl={2}),
            sol=[("ฉีกมุมทั้ง 3 มาต่อกัน จะได้เส้นตรง = 180°", fig_straight([a, b, c], [f"{a}°", f"{b}°", "?"], hl=2)),
                 (f"มุม C = 180 − {a} − {b} = {c}°", fig_tri(P, [f"{a}°", f"{b}°", f"{c}°"], hl={2}))])
    while True:
        a, b, c = r.randint(1, 9), r.randint(1, 9), r.randint(1, 9)
        if 180 % (a + b + c) == 0 and len({a, b, c}) == 3:
            break
    k = 180 // (a + b + c)
    big = max(a, b, c) * k
    P = tri_pts(a * k, b * k)
    bi = [a, b, c].index(max(a, b, c))
    return mk(r, f"สามเหลี่ยมดังรูป มีมุมเป็นอัตราส่วน {a} : {b} : {c} มุมที่ใหญ่ที่สุดมีขนาดกี่องศา", big, [
        f"รวม {a} + {b} + {c} = {a + b + c} ส่วน = 180°", f"1 ส่วน = 180 ÷ {a + b + c} = {k}°",
        f"มุมใหญ่สุด = {max(a, b, c)} × {k} = {big}°"], wrong=[min(a, b, c) * k, k, big + k], unit="องศา",
        fig=fig_tri(P, [f"{a} ส่วน", f"{b} ส่วน", f"{c} ส่วน"]),
        sol=[(f"มุมรวม {a + b + c} ส่วน = 180° → 1 ส่วน = {k}°", fig_straight([a * k, b * k, c * k], [f"{a}ส่วน", f"{b}ส่วน", f"{c}ส่วน"], hl=bi)),
             (f"มุมใหญ่สุด = {max(a, b, c)} × {k} = {big}°", fig_tri(P, [f"{a * k}°", f"{b * k}°", f"{c * k}°"], hl={bi}))])


@sub("6", "6.7", "ความยาวด้านสามเหลี่ยม (2 ด้านสั้นรวมกัน > ด้านยาว)", "ผลบวก 2 ด้านใดๆ ต้องมากกว่าด้านที่เหลือ")
def _(r, i):
    if i % 2 == 0:
        a, b = r.randint(3, 20), r.randint(3, 20)
        lo, hi = abs(a - b) + 1, a + b - 1
        cnt = hi - lo + 1
        pts = [(0, 0), (a, 0), (b * math.cos(math.radians(65)), b * math.sin(math.radians(65)))]
        return mk(r, f"สามเหลี่ยมดังรูป มีด้านยาว {a} ซม. และ {b} ซม. ด้านที่สามเป็นจำนวนเต็มได้กี่ค่า", cnt, [
            f"ด้านที่สามต้องน้อยกว่า {a} + {b} = {a + b}", f"และต้องมากกว่า |{a} − {b}| = {abs(a - b)}",
            f"จึงเป็น {lo} ถึง {hi} → {hi} − {lo} + 1 = {cnt} ค่า"], wrong=[cnt + 1, cnt - 1, a + b], unit="ค่า",
            fig=fig_tri(pts, slabels={(0, 1): f"{a}", (2, 0): f"{b}", (1, 2): "?"}, hlside=[(1, 2)], names=None),
            sol=[(f"ยาวที่สุด: ต้องสั้นกว่า {a} + {b} = {a + b} → มากสุด {hi}",
                  fig_bars([(f"{a}+{b}", [(a, PALETTE[0], a), (b, PALETTE[2], b)]), ("ด้าน ?", [(hi, HL, hi)])])),
                 (f"สั้นที่สุด: ต้องยาวกว่า {max(a, b)} − {min(a, b)} = {abs(a - b)} → น้อยสุด {lo}",
                  fig_bars([(f"{max(a, b)}", [(max(a, b), PALETTE[0], max(a, b))]),
                            (f"{min(a, b)}+?", [(min(a, b), PALETTE[2], min(a, b)), (lo, HL, lo)])]))])
    while True:
        sets, good = [], None
        while len(sets) < 4:
            s = sorted(r.sample(range(2, 20), 3))
            ok = s[0] + s[1] > s[2]
            if ok and good is None:
                good = s
                sets.append(s)
            elif not ok and s not in sets and len([x for x in sets if x is not good]) < 3:
                sets.append(s)
        if good:
            break
    bad = [x for x in sets if x is not good]
    fmt = lambda s: f"{s[0]}, {s[1]}, {s[2]}"
    panels = []
    for s in sets:
        ok = s[0] + s[1] > s[2]
        panels.append((f"{fmt(s)}: {s[0]} + {s[1]} = {s[0] + s[1]} {'>' if ok else '≤'} {s[2]} → {'สร้างได้ ✔' if ok else 'สร้างไม่ได้ ✘'}",
                       fig_bars([("2 ด้านสั้น", [(s[0], PALETTE[0], s[0]), (s[1], PALETTE[2], s[1])]),
                                 ("ด้านยาว", [(s[2], GOOD if ok else BAD, s[2])])])))
    return mk(r, "ความยาวด้านชุดใดสร้างเป็นรูปสามเหลี่ยมได้", fmt(good), [
        "ตรวจว่า 2 ด้านที่สั้นกว่ารวมกัน มากกว่าด้านที่ยาวที่สุดหรือไม่"] +
        [f"{fmt(s)}: {s[0]} + {s[1]} = {s[0] + s[1]} {'>' if s[0] + s[1] > s[2] else '≤'} {s[2]} → {'ได้' if s[0] + s[1] > s[2] else 'ไม่ได้'}" for s in sets],
        wrong=[fmt(s) for s in bad], sol=panels)


@sub("6", "6.8", "สามเหลี่ยมหน้าจั่ว (2 มุมฐานเท่ากัน)", "มุมฐาน 2 มุมเท่ากัน")
def _(r, i):
    if i % 2 == 0:
        v = r.choice(range(30, 150, 2))
        b = (180 - v) // 2
        P = tri_pts(b, b)
        return mk(r, f"สามเหลี่ยมหน้าจั่วดังรูป มีมุมยอด {v}° มุมฐานแต่ละมุมมีขนาดกี่องศา", b, [
            "สามเหลี่ยมหน้าจั่ว มุมฐาน 2 มุมเท่ากัน", f"มุมฐานรวม = 180 − {v} = {180 - v}°", f"แต่ละมุม = {180 - v} ÷ 2 = {b}°"],
            wrong=[180 - v, v // 2, b + 10], unit="องศา",
            fig=fig_tri(P, ["?", "?", f"{v}°"], hl={0, 1}, ticks=[(0, 2), (1, 2)]),
            sol=[(f"มุมฐาน 2 มุมรวมกัน = 180 − {v} = {180 - v}°", fig_straight([b, v, b], ["?", f"{v}°", "?"], hl=0)),
                 (f"ด้านเท่ากัน 2 ด้าน → มุมฐานเท่ากัน = {180 - v} ÷ 2 = {b}°",
                  fig_tri(P, [f"{b}°", f"{b}°", f"{v}°"], hl={0, 1}, ticks=[(0, 2), (1, 2)]))])
    b = r.randint(25, 80)
    v = 180 - 2 * b
    P = tri_pts(b, b)
    return mk(r, f"สามเหลี่ยมหน้าจั่วดังรูป มีมุมฐานมุมหนึ่ง {b}° มุมยอดมีขนาดกี่องศา", v, [
        f"มุมฐานอีกมุมก็เท่ากับ {b}°", f"มุมยอด = 180 − {b} − {b} = {v}°"], wrong=[180 - b, v + b, 2 * b], unit="องศา",
        fig=fig_tri(P, [f"{b}°", None, "?"], hl={2}, ticks=[(0, 2), (1, 2)]),
        sol=[(f"ด้านเท่ากัน 2 ด้าน → มุมฐานอีกมุมก็ = {b}°", fig_tri(P, [f"{b}°", f"{b}°", "?"], hl={0, 1}, ticks=[(0, 2), (1, 2)])),
             (f"มุมยอด = 180 − {b} − {b} = {v}°", fig_straight([b, v, b], [f"{b}°", f"{v}°", f"{b}°"], hl=1))])


def fig_strip(k, s_lab, hl=False):
    h = math.sqrt(3) / 2
    tris = []
    for t in range(k):
        m = t // 2
        if t % 2 == 0:
            tris.append([(m, 0), (m + 1, 0), (m + .5, h)])
        else:
            tris.append([(m + .5, h), (m + 1.5, h), (m + 1, 0)])
    pts = [p for tr in tris for p in tr]
    f = Fit(pts, 320, 150, 26)
    b = []
    for t, tr in enumerate(tris):
        b.append(PG([f(p) for p in tr], PALETTE[t % 2], INK, 1.5))
    if hl:
        nb, nt = (k + 1) // 2, k // 2
        b.append(L(f((0, 0)), f((nb, 0)), HLS, 5))
        if nt:
            b.append(L(f((.5, h)), f((.5 + nt, h)), HLS, 5))
        b.append(L(f((0, 0)), f((.5, h)), HLS, 5))
        last = tris[-1]
        if k % 2 == 1:
            b.append(L(f(last[1]), f(last[2]), HLS, 5))
        else:
            b.append(L(f(last[1]), f(last[2]), HLS, 5))
        b.append(T(160, 140, f"ล่าง {nb} + บน {nt} + หัวท้าย 2 = {k + 2} ด้าน", 13, HLS, bold=True))
    else:
        p, q = f((0, 0)), f((1, 0))
        b.append(T((p[0] + q[0]) / 2, p[1] + 13, s_lab, 12, bold=True))
    return svg(320, 155, b, 320)


@sub("6", "6.9", "สามเหลี่ยมด้านเท่า (มุมละ 60°)", "ด้านเท่ากันทั้ง 3 ด้าน มุมละ 60°")
def _(r, i):
    s = r.randint(3, 25)
    P = tri_pts(60, 60)
    if i % 2 == 0:
        Pm = 3 * s
        return mk(r, f"สามเหลี่ยมด้านเท่าดังรูป มีเส้นรอบรูป {Pm} ซม. แต่ละด้านยาวกี่ซม.", s, [
            "สามเหลี่ยมด้านเท่า มี 3 ด้านยาวเท่ากัน", f"ด้านละ {Pm} ÷ 3 = {s} ซม."], wrong=[Pm // 2, s + 3, Pm - s], unit="ซม.",
            fig=fig_tri(P, ["60°", "60°", "60°"], ticks=[(0, 1), (1, 2), (2, 0)], slabels={(0, 1): "?", (1, 2): "?", (2, 0): "?"}),
            sol=[(f"3 ด้านยาวเท่ากัน รวมกัน {Pm} ซม. → ด้านละ {Pm} ÷ 3 = {s} ซม.",
                  fig_tri(P, ["60°", "60°", "60°"], ticks=[(0, 1), (1, 2), (2, 0)], hlside=[(0, 1), (1, 2), (2, 0)],
                          slabels={(0, 1): f"{s}", (1, 2): f"{s}", (2, 0): f"{s}"}))])
    k = r.randint(2, 9)
    Pm = (k + 2) * s
    return mk(r, f"นำสามเหลี่ยมด้านเท่าด้านละ {s} ซม. จำนวน {k} รูป มาต่อเรียงเป็นแถบดังรูป เส้นรอบรูปของแถบนี้ยาวกี่ซม.", Pm, [
        "ด้านที่ติดกันอยู่ข้างใน ไม่นับเป็นเส้นรอบรูป",
        f"ขอบบน + ขอบล่าง รวมได้ {k} ด้าน และด้านเฉียงหัว-ท้ายอีก 2 ด้าน",
        f"รวม ({k} + 2) × {s} = {Pm} ซม."], wrong=[3 * k * s, (k + 1) * s, 2 * k * s], unit="ซม.",
        fig=fig_strip(k, f"{s} ซม."),
        sol=[(f"นับเฉพาะขอบนอก (สีส้ม) ได้ {k + 2} ด้าน", fig_strip(k, "", True)),
             (f"เส้นรอบรูป = {k + 2} × {s} = {Pm} ซม.", fig_strip(k, f"ด้านละ {s} ซม."))])


TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (6, 8, 10), (7, 24, 25), (9, 12, 15), (20, 21, 29)]


@sub("6", "6.10", "ความยาวด้านสามเหลี่ยมมุมฉาก (A² + B² = C²)", "ด้านตรงข้ามมุมฉาก² = ผลบวกกำลังสองของอีก 2 ด้าน")
def _(r, i):
    a, b, c = r.choice(TRIPLES)
    k = r.randint(1, 4)
    a, b, c = a * k, b * k, c * k
    pts = [(0, 0), (a, 0), (0, b)]
    if i % 2 == 0:
        return mk(r, f"สามเหลี่ยมมุมฉากดังรูป มีด้านประกอบมุมฉากยาว {a} ซม. และ {b} ซม. ด้านตรงข้ามมุมฉากยาวกี่ซม.", c, [
            "ใช้ A² + B² = C²", f"{a}² + {b}² = {a * a} + {b * b} = {c * c}", f"C = √{c * c} = {c} ซม."],
            wrong=[a + b, c + 1, c * c // 10], unit="ซม.",
            fig=fig_tri(pts, slabels={(0, 1): f"{a}", (2, 0): f"{b}", (1, 2): "?"}, right=0, hlside=[(1, 2)], names=None),
            sol=[(f"ยกกำลังสองด้านประกอบมุมฉาก: {a}² = {a * a}, {b}² = {b * b}",
                  fig_tri(pts, slabels={(0, 1): f"{a}² = {a * a}", (2, 0): f"{b}² = {b * b}", (1, 2): "C²"}, right=0, names=None)),
                 (f"C² = {a * a} + {b * b} = {c * c} → C = {c} ซม.",
                  fig_tri(pts, slabels={(0, 1): f"{a}", (2, 0): f"{b}", (1, 2): f"{c}"}, right=0, hlside=[(1, 2)], names=None))])
    return mk(r, f"สามเหลี่ยมมุมฉากดังรูป มีด้านตรงข้ามมุมฉาก {c} ซม. และด้านประกอบมุมฉากด้านหนึ่ง {a} ซม. อีกด้านยาวกี่ซม.", b, [
        "ใช้ B² = C² − A²", f"{c}² − {a}² = {c * c} − {a * a} = {b * b}", f"B = √{b * b} = {b} ซม."],
        wrong=[c - a, b + 2, c + a], unit="ซม.",
        fig=fig_tri(pts, slabels={(0, 1): f"{a}", (2, 0): "?", (1, 2): f"{c}"}, right=0, hlside=[(2, 0)], names=None),
        sol=[(f"B² = {c}² − {a}² = {c * c} − {a * a} = {b * b}",
              fig_tri(pts, slabels={(0, 1): f"{a}² = {a * a}", (2, 0): "B²", (1, 2): f"{c}² = {c * c}"}, right=0, names=None)),
             (f"B = √{b * b} = {b} ซม.", fig_tri(pts, slabels={(0, 1): f"{a}", (2, 0): f"{b}", (1, 2): f"{c}"}, right=0, hlside=[(2, 0)], names=None))])


def _trap_sol(a, b, h, la, lb, lh, area_txt):
    return [("ต่อรูปเดิมกับรูปที่กลับหัว (สีชมพู) ได้สี่เหลี่ยมด้านขนาน ฐาน = ด้านคู่ขนานรวมกัน", fig_trap(a, b, h, la, lb, lh, "double")),
            ("คางหมู 1 รูป = ครึ่งหนึ่งของสี่เหลี่ยมด้านขนาน → ½ × (ผลบวกด้านคู่ขนาน) × สูง  ·  " + area_txt,
             fig_trap(a, b, h, la, lb, lh, hl_fill=True))]


@sub("6", "6.11", "พื้นที่สี่เหลี่ยมคางหมู", "พื้นที่ = ½ × (ผลบวกด้านคู่ขนาน) × สูง")
def _(r, i):
    a, b, h = r.randint(3, 30), r.randint(3, 30), r.randint(2, 20)
    A = Fr((a + b) * h, 2)
    if i % 2 == 0:
        return mk(r, f"สี่เหลี่ยมคางหมูดังรูป มีด้านคู่ขนานยาว {a} ซม. และ {b} ซม. สูง {h} ซม. มีพื้นที่กี่ตารางเซนติเมตร", A, [
            "พื้นที่ = ½ × (ด้านคู่ขนานบวกกัน) × สูง", f"= ½ × ({a} + {b}) × {h} = ½ × {a + b} × {h} = {F(A)} ตร.ซม."],
            wrong=[(a + b) * h, a * b * h // 2, A + h], unit="ตร.ซม.", fig=fig_trap(a, b, h, f"{a}", f"{b}", f"{h}"),
            sol=_trap_sol(a, b, h, f"{a}", f"{b}", f"{h}", f"พื้นที่ = ½ × {a + b} × {h} = {F(A)} ตร.ซม."))
    return mk(r, f"สี่เหลี่ยมคางหมูดังรูป มีพื้นที่ {F(A)} ตร.ซม. ด้านคู่ขนานยาว {a} และ {b} ซม. สูงกี่ซม.", h, [
        f"½ × ({a} + {b}) × สูง = {F(A)}", f"{F(Fr(a + b, 2))} × สูง = {F(A)}", f"สูง = {F(A)} ÷ {F(Fr(a + b, 2))} = {h} ซม."],
        wrong=[h * 2, h + 1, Fr(A, a + b)], unit="ซม.", fig=fig_trap(a, b, h, f"{a}", f"{b}", "?"),
        sol=_trap_sol(a, b, h, f"{a}", f"{b}", "สูง", f"½ × {a + b} × สูง = {F(A)} → สูง = {h} ซม."))


# ===========================================================================
# 7. พื้นที่ / เส้นรอบรูป
# ===========================================================================
PI_TIP = "ใช้ π = 22/7 (เลือกรัศมีที่เป็นพหุคูณของ 7 จะตัดกันง่าย)"


def fig_rect(l, w, ll, lw, fill=FILL, hl_edges=(), grid=None, center=None, names=None, extra=None, W=280, H=195):
    """สี่เหลี่ยมผืนผ้า ยาว l (แนวนอน) × กว้าง w (แนวตั้ง)"""
    vl, vw = clampv(l, w, 0.3)
    pts = [(0, 0), (vl, 0), (vl, vw), (0, vw)]
    f = Fit(pts, W, H, 36)
    P = [f(p) for p in pts]
    c = cen(P)
    b = [PG(P, fill)]
    if grid:
        nx, ny = grid
        for k in range(1, nx):
            b.append(L(f((vl * k / nx, 0)), f((vl * k / nx, vw)), "#94a3b8", 1))
        for k in range(1, ny):
            b.append(L(f((0, vw * k / ny)), f((vl, vw * k / ny)), "#94a3b8", 1))
    edges = {"bottom": (0, 1), "right": (1, 2), "top": (2, 3), "left": (3, 0)}
    for e in hl_edges:
        i, j = edges[e]
        b.append(L(P[i], P[j], HLS, 6))
    if ll:
        b.append(SL(P[0], P[1], ll, c, 15, 13, bold=True))
    if lw:
        b.append(SL(P[3], P[0], lw, c, 15, 13, bold=True))
    if extra:
        b.append(extra(f, P, vl, vw))
    if names:
        for k, nm in enumerate(names):
            b.append(VL(P[k], c, nm))
    if center:
        b.append(T(c[0], c[1], center, 15, HLS, bold=True))
    return svg(W, H, b, W)


@sub("7", "7.1", "พื้นที่ และเส้นรอบวงของวงกลม", "พื้นที่ = πr² | เส้นรอบวง = 2πr")
def _(r, i):
    rr = 7 * r.randint(1, 8)
    A = PI * rr * rr
    C = 2 * PI * rr
    if i % 3 == 0:
        return mk(r, f"วงกลมรัศมี {rr} ซม. ดังรูป มีพื้นที่กี่ตารางเซนติเมตร (π = 22/7)", A, [
            PI_TIP, f"พื้นที่ = 22/7 × {rr} × {rr} = {F(A)} ตร.ซม."], wrong=[C, PI * rr * 2 * rr * 2, A + 22], unit="ตร.ซม.",
            fig=fig_circle(f"r = {rr}"),
            sol=[("พื้นที่ คือ ส่วนข้างในวงกลมทั้งหมด (สีเหลือง)", fig_circle(f"r = {rr}", "area")),
                 (f"พื้นที่ = 22/7 × {rr} × {rr} = {F(A)} ตร.ซม.", fig_circle(f"r = {rr}", "area", caption=f"{F(A)} ตร.ซม."))])
    if i % 3 == 1:
        return mk(r, f"วงกลมรัศมี {rr} ซม. ดังรูป มีเส้นรอบวงยาวกี่ซม. (π = 22/7)", C, [
            PI_TIP, f"เส้นรอบวง = 2 × 22/7 × {rr} = {F(C)} ซม."], wrong=[PI * rr, A, C + 22], unit="ซม.",
            fig=fig_circle(f"r = {rr}"),
            sol=[("เส้นรอบวง คือ ความยาวรอบขอบวงกลม (เส้นสีส้ม)", fig_circle(f"r = {rr}", "circ")),
                 (f"เส้นรอบวง = 2 × 22/7 × {rr} = {F(C)} ซม.", fig_circle(f"r = {rr}", "circ", caption=f"ยาว {F(C)} ซม."))])
    return mk(r, f"วงกลมดังรูป มีเส้นรอบวง {F(C)} ซม. มีพื้นที่กี่ตารางเซนติเมตร (π = 22/7)", A, [
        f"หารัศมีก่อน: 2 × 22/7 × r = {F(C)} → r = {F(C)} × 7 ÷ 44 = {rr} ซม.",
        f"พื้นที่ = 22/7 × {rr} × {rr} = {F(A)} ตร.ซม."], wrong=[C, PI * 4 * rr * rr, A / 2], unit="ตร.ซม.",
        fig=fig_circle("r = ?", "circ", caption=f"เส้นรอบวง {F(C)} ซม."),
        sol=[(f"จากเส้นรอบวง {F(C)} = 2 × 22/7 × r → r = {rr} ซม.", fig_circle(f"r = {rr}", "circ")),
             (f"พื้นที่ = 22/7 × {rr} × {rr} = {F(A)} ตร.ซม.", fig_circle(f"r = {rr}", "area", caption=f"{F(A)} ตร.ซม."))])


@sub("7", "7.2", "พื้นที่ และเส้นรอบรูปสี่เหลี่ยม", "ผืนผ้า: พื้นที่ = กว้าง × ยาว | รอบรูป = 2 × (กว้าง + ยาว)")
def _(r, i):
    if i % 2 == 0:
        w, l = r.randint(3, 30), r.randint(31, 80)
        P = 2 * (w + l)
        return mk(r, f"สี่เหลี่ยมผืนผ้าดังรูป มีเส้นรอบรูป {P} ม. ด้านกว้าง {w} ม. มีพื้นที่กี่ตารางเมตร", w * l, [
            f"กว้าง + ยาว = {P} ÷ 2 = {w + l} ม.", f"ยาว = {w + l} − {w} = {l} ม.", f"พื้นที่ = {w} × {l} = {w * l:,} ตร.ม."],
            wrong=[w * (P - w), P * w // 2, w * l + w], unit="ตร.ม.",
            fig=fig_rect(l, w, "? ม.", f"{w} ม.", center=f"รอบรูป {P} ม."),
            sol=[(f"ด้านกว้าง 1 ด้าน + ด้านยาว 1 ด้าน (สีส้ม) = ครึ่งรอบรูป = {P} ÷ 2 = {w + l} ม.",
                  fig_rect(l, w, "ยาว", f"{w} ม.", hl_edges=("left", "bottom"), center=f"{w} + ยาว = {w + l}")),
                 (f"ยาว = {w + l} − {w} = {l} ม. → พื้นที่ = {w} × {l} = {w * l:,} ตร.ม.",
                  fig_rect(l, w, f"{l} ม.", f"{w} ม.", fill=HL, center=f"{w * l:,} ตร.ม."))])
    s = r.randint(4, 40)
    return mk(r, f"สี่เหลี่ยมจัตุรัสดังรูป มีพื้นที่ {s * s:,} ตารางเซนติเมตร มีเส้นรอบรูปยาวกี่ซม.", 4 * s, [
        f"ด้าน × ด้าน = {s * s} → ด้านยาว {s} ซม.", f"เส้นรอบรูป = 4 × {s} = {4 * s} ซม."], wrong=[s, s * s // 4, 2 * s], unit="ซม.",
        fig=fig_rect(1, 1, "?", "?", center=f"{s * s:,} ตร.ซม."),
        sol=[(f"หาเลขที่คูณตัวเองได้ {s * s}: {s} × {s} = {s * s} → ด้านละ {s} ซม.", fig_rect(1, 1, f"{s}", f"{s}", fill=HL, center=f"{s} × {s}")),
             (f"เส้นรอบรูป = 4 ด้าน = 4 × {s} = {4 * s} ซม.", fig_rect(1, 1, f"{s}", f"{s}", hl_edges=("bottom", "right", "top", "left"), center=f"{4 * s} ซม."))])


@sub("7", "7.3", "พื้นที่ และเส้นรอบรูปสี่เหลี่ยมคางหมู", "พื้นที่ = ½ × (ด้านคู่ขนาน 2 ด้านรวมกัน) × สูง")
def _(r, i):
    while True:
        p, q, c = r.randint(2, 5), r.randint(1, 4), r.randint(1, 9)
        x = r.randint(2, 12)
        h = r.choice([4, 6, 8, 10, 12])
        s1, s2 = p * x, q * x + c
        if p != q and s1 != s2:
            break
    A = Fr((s1 + s2) * h, 2)
    diff = abs(s1 - s2)
    return mk(r, f"สี่เหลี่ยมคางหมูดังรูป มีด้านคู่ขนานยาว {p}X ซม. และ {q}X + {c} ซม. สูง {h} ซม. ถ้ามีพื้นที่ {F(A)} ตร.ซม. "
                 f"ด้านคู่ขนานยาวต่างกันกี่ซม.", diff, [
        f"½ × ({p}X + {q}X + {c}) × {h} = {F(A)}",
        f"({p + q}X + {c}) × {F(Fr(h, 2))} = {F(A)} → {p + q}X + {c} = {s1 + s2}",
        f"{p + q}X = {s1 + s2 - c} → X = {x}",
        f"ด้านคู่ขนาน = {s1} ซม. และ {s2} ซม. ต่างกัน {diff} ซม."], wrong=[x, s1 + s2, diff + 2 if diff + 2 != x else diff + 3],
        unit="ซม.", fig=fig_trap(s1, s2, h, f"{p}X", f"{q}X + {c}", f"{h}"),
        sol=[(f"ต่อ 2 รูปเป็นสี่เหลี่ยมด้านขนาน: ฐาน = {p}X + {q}X + {c} = {p + q}X + {c}",
              fig_trap(s1, s2, h, f"{p}X", f"{q}X + {c}", f"{h}", "double")),
             (f"½ × ({p + q}X + {c}) × {h} = {F(A)} → X = {x}", fig_trap(s1, s2, h, f"{p}X", f"{q}X + {c}", f"{h}", hl_fill=True)),
             (f"แทน X = {x}: ด้านบน {s1}, ด้านล่าง {s2} → ต่างกัน {diff} ซม.", fig_trap(s1, s2, h, f"{s1}", f"{s2}", f"{h}"))])


@sub("7", "7.4", "พื้นที่ และเส้นรอบรูปสามเหลี่ยม (หาพื้นที่ได้ 2 สูตร)", "พื้นที่ = ½ × ฐาน × สูง ใช้ฐาน-สูงคู่ไหนก็ได้ผลเท่ากัน")
def _(r, i):
    if i % 2 == 0:
        b, h = r.randint(4, 40), r.randint(2, 30)
        A = Fr(b * h, 2)
        ax = r.choice([0.3, 0.45, 0.6])

        def tri_in_rect(fill_rect):
            def ex(f, P, vl, vw):
                apex = f((vl * ax, vw))
                foot = f((vl * ax, 0))
                out = PG([P[0], P[1], apex], HL if fill_rect else FILL)
                out += L(apex, foot, RED, 2, True) + RM(foot, apex, P[1], 9, RED)
                out += T(foot[0] + 8, (apex[1] + foot[1]) / 2, f"สูง {h}", 13, RED, "start", True)
                if fill_rect:
                    out += L(apex, foot, INK, 2)
                    out += T((P[0][0] + foot[0]) / 2, (apex[1] + P[0][1]) / 2 - 14, "½", 16, HLS, bold=True)
                    out += T((foot[0] + P[1][0]) / 2, (apex[1] + P[0][1]) / 2 - 14, "½", 16, HLS, bold=True)
                return out
            return ex

        return mk(r, f"สามเหลี่ยมดังรูป มีฐานยาว {b} ซม. สูง {h} ซม. มีพื้นที่กี่ตร.ซม.", A, [
            f"พื้นที่ = ½ × ฐาน × สูง = ½ × {b} × {h} = {F(A)} ตร.ซม."], wrong=[b * h, A + b, Fr(b + h, 2)], unit="ตร.ซม.",
            fig=fig_tri([(0, 0), clampv(b, h, .35)[0:1] + (0,), (clampv(b, h, .35)[0] * ax, clampv(b, h, .35)[1])],
                        slabels={(0, 1): f"ฐาน {b}"}, names=None,
                        extra=lambda f, P: L(P[2], (P[2][0], P[0][1]), RED, 2, True) + T(P[2][0] + 8, (P[2][1] + P[0][1]) / 2, f"สูง {h}", 13, RED, "start", True)),
            sol=[("วาดสี่เหลี่ยมล้อมรอบ: สามเหลี่ยมกินพื้นที่ครึ่งหนึ่งของแต่ละส่วนพอดี",
                  fig_rect(b, h, f"ฐาน {b}", None, fill="#fff", extra=tri_in_rect(True))),
                 (f"พื้นที่ = ½ × {b} × {h} = {F(A)} ตร.ซม.", fig_rect(b, h, f"ฐาน {b}", None, fill=GRAY, extra=tri_in_rect(True), center=None))])
    a, b, c = r.choice([t for t in TRIPLES if _terminating(Fr(t[0] * t[1], t[2]))])
    k = r.randint(1, 3)
    a, b, c = a * k, b * k, c * k
    hgt = Fr(a * b, c)
    pts = [(0, 0), (a, 0), (0, b)]
    foot_t = a * a / (c * c)  # จุดตั้งฉากบนด้าน BC (จาก B ไป C)

    def alt(hl):
        def ex(f, P):
            fo = (P[1][0] + (P[2][0] - P[1][0]) * foot_t, P[1][1] + (P[2][1] - P[1][1]) * foot_t)
            return L(P[0], fo, RED if hl else INK, 3 if hl else 1.5, True) + RM(fo, P[0], P[2], 8, RED) + \
                T((P[0][0] + fo[0]) / 2 + 10, (P[0][1] + fo[1]) / 2 + 4, "สูง ?" if hl else "", 13, RED, "start", True)
        return ex

    return mk(r, f"สามเหลี่ยมมุมฉากดังรูป มีด้านประกอบมุมฉาก {a} ซม. และ {b} ซม. ด้านตรงข้ามมุมฉาก {c} ซม. "
                 f"ความสูงที่ลากจากมุมฉากตั้งฉากกับด้านตรงข้ามมุมฉาก (เส้นประ) ยาวกี่ซม.", hgt, [
        f"สูตรที่ 1: ใช้ด้านประกอบมุมฉาก → พื้นที่ = ½ × {a} × {b} = {F(Fr(a * b, 2))}",
        f"สูตรที่ 2: ใช้ฐาน {c} → พื้นที่ = ½ × {c} × สูง",
        f"ทั้งสองเท่ากัน → ½ × {c} × สูง = {F(Fr(a * b, 2))} → สูง = {a * b} ÷ {c} = {F(hgt)} ซม."],
        wrong=[Fr(a + b, 2), hgt + 1, Fr(c, 2)], unit="ซม.",
        fig=fig_tri(pts, slabels={(0, 1): f"{a}", (2, 0): f"{b}", (1, 2): f"{c}"}, right=0, names=None, extra=alt(True)),
        sol=[(f"สูตรที่ 1: ฐาน {a} สูง {b} → พื้นที่ = ½ × {a} × {b} = {F(Fr(a * b, 2))}",
              fig_tri(pts, slabels={(0, 1): f"ฐาน {a}", (2, 0): f"สูง {b}"}, right=0, names=None, fill=HL, hlside=[(0, 1), (2, 0)])),
             (f"สูตรที่ 2: ฐาน {c} สูง ? → ½ × {c} × สูง = {F(Fr(a * b, 2))} → สูง = {F(hgt)} ซม.",
              fig_tri(pts, slabels={(1, 2): f"ฐาน {c}"}, right=0, names=None, fill=HL, hlside=[(1, 2)], extra=alt(True)))])


@sub("7", "7.5", "ความยาวเส้นโค้ง (จากองศา)", "ความยาวส่วนโค้ง = (θ/360) × 2 × 22/7 × r")
def _(r, i):
    while True:
        th = r.choice([30, 45, 60, 90, 120, 135, 180, 270])
        rr = 7 * r.randint(1, 8)
        Lc = Fr(th, 360) * 2 * PI * rr
        if _terminating(Lc):
            break
    C = 2 * PI * rr
    return mk(r, f"วงกลมรัศมี {rr} ซม. ดังรูป ส่วนโค้งสีแดงที่รองรับมุมที่จุดศูนย์กลาง {th}° ยาวกี่ซม. (π = 22/7)", Lc, [
        f"ส่วนโค้งคิดเป็น {th}/360 ของเส้นรอบวง",
        f"เส้นรอบวง = 2 × 22/7 × {rr} = {F(C)} ซม.",
        f"ส่วนโค้ง = {th}/360 × {F(C)} = {F(Lc)} ซม."], wrong=[Fr(th, 360) * PI * rr * rr, C, Lc * 2], unit="ซม.",
        fig=fig_circle(f"r = {rr}", sector=th),
        sol=[(f"เส้นรอบวงทั้งวง (360°) = 2 × 22/7 × {rr} = {F(C)} ซม.", fig_circle(f"r = {rr}", "circ", caption=f"360° → {F(C)} ซม.")),
             (f"มุม {th}° คือ {th}/360 = {F(Fr(th, 360), True)} ของวง → {F(Fr(th, 360), True)} × {F(C)} = {F(Lc)} ซม.",
              fig_circle(f"r = {rr}", sector=th, caption=f"{th}° → {F(Lc)} ซม."))])


def fig_sq_in_circle(rl, mode="q", caption=None):
    c, R = (120, 110), 80
    sq = [cpt(c, a, R) for a in (45, 135, 225, 315)]
    b = []
    if mode == "q":
        b += [CI(c, R, HL, INK, 2), PG(sq, "#fff", INK, 2)]
    elif mode == "tri":
        b.append(CI(c, R, "#fff", INK, 2))
        for k in range(4):
            b.append(PG([c, sq[k], sq[(k + 1) % 4]], PALETTE[k], INK, 1.5))
    elif mode == "circle":
        b += [CI(c, R, HL, HLS, 2), PG(sq, "none", INK, 1.5, True)]
    b.append(L(c, sq[0], RED, 2.5))
    b.append(T((c[0] + sq[0][0]) / 2 + 10, (c[1] + sq[0][1]) / 2 + 8, rl, 13, RED, "start", True))
    if mode == "tri":
        b.append(L(c, sq[3], RED, 2.5))
    b.append(CI(c, 3, INK, INK, 1))
    if caption:
        b.append(T(c[0], c[1] + R + 18, caption, 13, HLS, bold=True))
    return svg(240, 225 if caption else 200, b, 240)


@sub("7", "7.6", "วงกลมประกอบด้วย 4 สามเหลี่ยม + 4 ส่วนโค้ง", "สี่เหลี่ยมจัตุรัสในวงกลม = สามเหลี่ยม 4 รูป รวมพื้นที่ 2r²")
def _(r, i):
    rr = 7 * r.randint(1, 6)
    circ = PI * rr * rr
    sq = 2 * rr * rr
    seg = circ - sq
    sol = [(f"สามเหลี่ยม 4 รูป รูปละ ½ × {rr} × {rr} → รวม {sq:,} ตร.ซม.", fig_sq_in_circle(f"r = {rr}", "tri")),
           (f"พื้นที่วงกลม = 22/7 × {rr} × {rr} = {F(circ)} ตร.ซม.", fig_sq_in_circle(f"r = {rr}", "circle")),
           (f"ส่วนโค้ง 4 ส่วน (สีเหลือง) = {F(circ)} − {sq:,} = {F(seg)} ตร.ซม.", fig_sq_in_circle(f"r = {rr}", "q"))]
    if i % 2 == 0:
        return mk(r, f"สี่เหลี่ยมจัตุรัสแนบในวงกลมรัศมี {rr} ซม. ดังรูป พื้นที่ส่วนที่แรเงาทั้ง 4 ส่วนเท่ากับกี่ตร.ซม. (π = 22/7)", seg, [
            "ลากเส้นจากจุดศูนย์กลางไปมุมทั้ง 4 ได้สามเหลี่ยมมุมฉาก 4 รูป แต่ละรูปฐาน = สูง = r",
            f"พื้นที่สี่เหลี่ยม = 4 × ½ × {rr} × {rr} = {sq:,} ตร.ซม.",
            f"พื้นที่วงกลม = 22/7 × {rr}² = {F(circ)} ตร.ซม.", f"ส่วนโค้ง 4 ส่วน = {F(circ)} − {sq:,} = {F(seg)} ตร.ซม."],
            wrong=[circ - rr * rr * 4, sq, seg / 4], unit="ตร.ซม.", fig=fig_sq_in_circle(f"r = {rr}"), sol=sol)
    return mk(r, f"สี่เหลี่ยมจัตุรัสแนบในวงกลมรัศมี {rr} ซม. ดังรูป พื้นที่แรเงา 1 ส่วนเท่ากับกี่ตร.ซม. (π = 22/7)", seg / 4, [
        f"พื้นที่วงกลม {F(circ)} − พื้นที่สี่เหลี่ยม {sq:,} = {F(seg)}", f"มี 4 ส่วนเท่ากัน → 1 ส่วน = {F(seg)} ÷ 4 = {F(seg / 4)} ตร.ซม."],
        wrong=[seg, circ / 4, seg / 2], unit="ตร.ซม.", fig=fig_sq_in_circle(f"r = {rr}"),
        sol=sol + [(f"แบ่ง 4 ส่วนเท่ากัน → 1 ส่วน = {F(seg / 4)} ตร.ซม.", fig_sq_in_circle(f"r = {rr}", "q", caption=f"ส่วนละ {F(seg / 4)}"))])


def fig_kite(d1, d2, l1, l2, frac=0.3, mode="plain", side=None):
    p = d2 * frac
    pts = [(-d1 / 2, 0), (0, p), (d1 / 2, 0), (0, p - d2)]
    f = Fit(pts, 250, 210, 32)
    P = [f(q) for q in pts]
    O = f((0, 0))
    c = cen(P)
    b = []
    if mode == "split":
        b.append(PG([P[0], P[1], P[2]], PALETTE[1]))
        b.append(PG([P[0], P[3], P[2]], PALETTE[2]))
    elif mode == "right":
        b.append(PG(P, FILL))
        b.append(PG([O, P[2], P[1]], HL, HLS, 2.5))
    else:
        b.append(PG(P, FILL))
    b.append(L(P[0], P[2], RED, 2, True))
    b.append(L(P[1], P[3], BLUE, 2, True))
    b.append(RM(O, P[2], P[1], 8))
    b.append(T((O[0] + P[0][0]) / 2, O[1] + 12, l1, 13, RED, bold=True))
    b.append(T(O[0] + 8, (P[3][1] + O[1]) / 2, l2, 13, BLUE, "start", True))
    if side:
        b.append(SL(P[1], P[2], side, c, 14, 13, bold=True))
    return svg(250, 210, b, 250)


@sub("7", "7.7", "พื้นที่สี่เหลี่ยมรูปว่าว / ขนมเปียกปูน", "สี่เหลี่ยม = 2 สามเหลี่ยม → พื้นที่ = ½ × เส้นทแยงมุม × เส้นทแยงมุม")
def _(r, i):
    if i % 2 == 0:
        d1, d2 = r.randint(4, 40), r.randint(4, 40)
        A = Fr(d1 * d2, 2)
        vd1, vd2 = clampv(d1, d2, .45)
        return mk(r, f"รูปว่าวดังรูป มีเส้นทแยงมุมยาว {d1} ซม. และ {d2} ซม. มีพื้นที่กี่ตร.ซม.", A, [
            f"เส้นทแยงมุมยาว {d1} แบ่งรูปว่าวเป็นสามเหลี่ยม 2 รูป ที่มีฐาน {d1} ซม.",
            f"ความสูงของสามเหลี่ยม 2 รูปรวมกัน = {d2} ซม.",
            f"พื้นที่ = ½ × {d1} × {d2} = {F(A)} ตร.ซม."], wrong=[d1 * d2, A + d1, Fr(d1 + d2, 2) * 2], unit="ตร.ซม.",
            fig=fig_kite(vd1, vd2, f"{d1}", f"{d2}"),
            sol=[(f"เส้นทแยง {d1} (สีแดง) ตัดรูปว่าวเป็นสามเหลี่ยม 2 รูป ฐาน {d1} เท่ากัน",
                  fig_kite(vd1, vd2, f"ฐาน {d1}", "", mode="split")),
                 (f"ความสูงของ 2 รูปรวมกัน = เส้นทแยง {d2} → พื้นที่ = ½ × {d1} × {d2} = {F(A)}",
                  fig_kite(vd1, vd2, f"{d1}", f"สูงรวม {d2}", mode="split"))])
    a, b, c = r.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17)])
    k = r.randint(1, 3)
    a, b, c = a * k, b * k, c * k
    return mk(r, f"สี่เหลี่ยมขนมเปียกปูนดังรูป มีเส้นรอบรูป {4 * c} ซม. และเส้นทแยงมุมเส้นหนึ่งยาว {2 * a} ซม. มีพื้นที่กี่ตร.ซม.", 2 * a * b, [
        f"ด้านละ {4 * c} ÷ 4 = {c} ซม.", "เส้นทแยงมุมตัดกันเป็นมุมฉากและแบ่งครึ่งกัน",
        f"ครึ่งเส้นทแยง = {a} → อีกครึ่ง = √({c}² − {a}²) = {b} → เส้นทแยงอีกเส้น = {2 * b}",
        f"พื้นที่ = ½ × {2 * a} × {2 * b} = {2 * a * b} ตร.ซม."], wrong=[a * b, c * c, 4 * a * b], unit="ตร.ซม.",
        fig=fig_kite(2 * a, 2 * b, f"{2 * a}", "?", 0.5),
        sol=[(f"ด้านละ {4 * c} ÷ 4 = {c} → สามเหลี่ยมมุมฉาก: ด้านตรงข้ามมุมฉาก {c}, ฐาน {a}",
              fig_kite(2 * a, 2 * b, f"{a}", "?", 0.5, "right", f"{c}")),
             (f"อีกด้าน = √({c}² − {a}²) = {b} → เส้นทแยงยาว {2 * b}", fig_kite(2 * a, 2 * b, f"{a}", f"{b}", 0.5, "right", f"{c}")),
             (f"พื้นที่ = ½ × {2 * a} × {2 * b} = {2 * a * b} ตร.ซม.", fig_kite(2 * a, 2 * b, f"{2 * a}", f"{2 * b}", 0.5, "split"))])


def fig_sq_circle(a_l, mode):
    c, R = (110, 105), 75
    sq = [(c[0] - R, c[1] - R), (c[0] + R, c[1] - R), (c[0] + R, c[1] + R), (c[0] - R, c[1] + R)]
    b = []
    if mode == "q":
        b += [PG(sq, HL), CI(c, R, "#fff")]
    elif mode == "sq":
        b += [PG(sq, PALETTE[0]), CI(c, R, "none", INK, 1.5, True)]
    elif mode == "circ":
        b += [PG(sq, "#fff"), CI(c, R, PALETTE[4])]
    b.append(T(c[0], c[1] + R + 14, a_l, 13, bold=True))
    b.append(L(c, (c[0] + R, c[1]), RED, 2))
    b.append(T(c[0] + R / 2, c[1] - 10, f"r", 13, RED, bold=True))
    return svg(220, 205, b, 220)


def fig_ring(Rl, rl, mode):
    c, R, rp = (110, 105), 85, 45
    b = []
    if mode == "q":
        b += [CI(c, R, HL), CI(c, rp, "#fff")]
    elif mode == "big":
        b += [CI(c, R, PALETTE[0]), CI(c, rp, "none", INK, 1.5, True)]
    elif mode == "small":
        b += [CI(c, R, "#fff", INK, 1.5, True), CI(c, rp, PALETTE[4])]
    b.append(L(c, cpt(c, 60, R), RED, 2))
    b.append(T(cpt(c, 60, R * .75)[0] + 8, cpt(c, 60, R * .75)[1] - 4, Rl, 13, RED, "start", True))
    b.append(L(c, cpt(c, 200, rp), BLUE, 2))
    b.append(T(cpt(c, 200, rp * .6)[0] - 6, cpt(c, 200, rp * .6)[1], rl, 13, BLUE, "end", True))
    b.append(CI(c, 3, INK, INK, 1))
    return svg(220, 210, b, 220)


@sub("7", "7.8", "พื้นที่ส่วนที่แรเงา (รูปใหญ่ − รูปเล็ก)", "พื้นที่แรเงา = พื้นที่รูปใหญ่ − พื้นที่รูปที่เจาะออก")
def _(r, i):
    k = i % 3
    if k == 0:
        a = 14 * r.randint(1, 5)
        rr = a // 2
        A = a * a - PI * rr * rr
        return mk(r, f"สี่เหลี่ยมจัตุรัสด้านยาว {a} ซม. มีวงกลมใหญ่ที่สุดอยู่ข้างใน ดังรูป พื้นที่ส่วนที่แรเงาเท่ากับกี่ตร.ซม. (π = 22/7)", A, [
            f"วงกลมใหญ่สุดมีเส้นผ่านศูนย์กลาง = {a} ซม. → รัศมี {rr} ซม.",
            f"พื้นที่สี่เหลี่ยม = {a} × {a} = {a * a:,}", f"พื้นที่วงกลม = 22/7 × {rr} × {rr} = {F(PI * rr * rr)}",
            f"ส่วนที่เหลือ = {a * a:,} − {F(PI * rr * rr)} = {F(A)} ตร.ซม."], wrong=[a * a - PI * a * a, PI * rr * rr, A * 2], unit="ตร.ซม.",
            fig=fig_sq_circle(f"ด้าน {a} ซม.", "q"),
            sol=[(f"สี่เหลี่ยมทั้งรูป = {a} × {a} = {a * a:,}", fig_sq_circle(f"ด้าน {a}", "sq")),
                 (f"วงกลม: r = {a} ÷ 2 = {rr} → 22/7 × {rr} × {rr} = {F(PI * rr * rr)}", fig_sq_circle(f"r = {rr}", "circ")),
                 (f"แรเงา = {a * a:,} − {F(PI * rr * rr)} = {F(A)} ตร.ซม.", fig_sq_circle(f"{F(A)} ตร.ซม.", "q"))])
    if k == 1:
        R = 7 * r.randint(2, 6)
        rr = 7 * r.randint(1, R // 7 - 1)
        A = PI * (R * R - rr * rr)
        return mk(r, f"วงกลม 2 วงมีจุดศูนย์กลางเดียวกัน รัศมี {R} ซม. และ {rr} ซม. ดังรูป พื้นที่วงแหวนที่แรเงาเท่ากับกี่ตร.ซม. (π = 22/7)", A, [
            f"วงใหญ่ = 22/7 × {R}² = {F(PI * R * R)}", f"วงเล็ก = 22/7 × {rr}² = {F(PI * rr * rr)}",
            f"วงแหวน = {F(PI * R * R)} − {F(PI * rr * rr)} = {F(A)} ตร.ซม."], wrong=[PI * (R - rr) ** 2, PI * R * R, A + 22], unit="ตร.ซม.",
            fig=fig_ring(f"{R}", f"{rr}", "q"),
            sol=[(f"วงใหญ่ = 22/7 × {R} × {R} = {F(PI * R * R)}", fig_ring(f"{R}", f"{rr}", "big")),
                 (f"วงเล็ก = 22/7 × {rr} × {rr} = {F(PI * rr * rr)}", fig_ring(f"{R}", f"{rr}", "small")),
                 (f"วงแหวน = {F(PI * R * R)} − {F(PI * rr * rr)} = {F(A)} ตร.ซม.", fig_ring(f"{R}", f"{rr}", "q"))])
    w, l = r.randint(5, 30), r.randint(10, 40)
    A = Fr(w * l, 2)
    ax = r.choice([0.25, 0.4, 0.6, 0.75])

    def ex(split):
        def e(f, P, vl, vw):
            apex = f((vl * ax, vw))
            out = PG([P[0], P[1], apex], "#fff")
            if split:
                foot = f((vl * ax, 0))
                out += L(apex, foot, RED, 2, True)
                out += T((P[0][0] + foot[0]) / 2, (P[3][1] * .3 + P[0][1] * .7), "=", 18, HLS, bold=True)
                out += T((P[1][0] + foot[0]) / 2, (P[3][1] * .3 + P[0][1] * .7), "=", 18, HLS, bold=True)
            return out
        return e

    return mk(r, f"สี่เหลี่ยมผืนผ้ากว้าง {w} ซม. ยาว {l} ซม. มีสามเหลี่ยมสีขาวอยู่ข้างในดังรูป (ยอดอยู่บนด้านบน) พื้นที่ส่วนที่แรเงาเท่ากับกี่ตร.ซม.", A, [
        f"สามเหลี่ยมมีฐาน {l} และสูง {w} → พื้นที่ = ½ × {l} × {w} = {F(A)}", f"สี่เหลี่ยม = {w * l}",
        f"ส่วนแรเงา = {w * l} − {F(A)} = {F(A)} ตร.ซม. (ครึ่งหนึ่งพอดี!)"], wrong=[w * l, A / 2, A + w], unit="ตร.ซม.",
        fig=fig_rect(l, w, f"{l}", f"{w}", fill=HL, extra=ex(False)),
        sol=[("ลากเส้นประลงจากยอด แบ่งเป็น 2 สี่เหลี่ยม แต่ละส่วนสีขาวเท่ากับสีเหลือง", fig_rect(l, w, f"{l}", f"{w}", fill=HL, extra=ex(True))),
             (f"แรเงา = ครึ่งหนึ่งของสี่เหลี่ยม = ½ × {l} × {w} = {F(A)} ตร.ซม.", fig_rect(l, w, f"{l}", f"{w}", fill=HL, extra=ex(False)))])


def fig_three_circles(ds, R_l, mode="q"):
    c, R = (130, 110), 95
    tot = sum(ds)
    b = [CI(c, R, FILL if mode == "q" else "#fff", INK, 2.5)]
    x = c[0] - R
    for k, d in enumerate(ds):
        rp = R * d / tot
        b.append(CI((x + rp, c[1]), rp, PALETTE[(k + 1) % len(PALETTE)], INK, 1.5))
        if mode == "dia":
            b.append(L((x + 2, c[1]), (x + 2 * rp - 2, c[1]), [RED, BLUE, GOODS][k], 3))
            b.append(T(x + rp, c[1] - 12, "abc"[k], 13, [RED, BLUE, GOODS][k], bold=True))
        x += 2 * rp
    if mode == "dia":
        b.append(T(c[0], c[1] + R + 15, "a + b + c = เส้นผ่านศูนย์กลางวงใหญ่", 13, HLS, bold=True))
    else:
        b.append(T(c[0], c[1] - R * .6, R_l, 13, bold=True))
        b.append(T(c[0] - R * .55, c[1] + 2, "A", 13, bold=True))
    return svg(260, 230, b, 260)


@sub("7", "7.9", "เปรียบเทียบเส้นรอบวงของวงกลม", "วงกลมเล็กเรียงเต็มเส้นผ่านศูนย์กลางวงใหญ่ → เส้นรอบวงรวม = ของวงใหญ่")
def _(r, i):
    if i % 2 == 0:
        R = 7 * r.randint(2, 6)
        A = PI * R * R
        C = 2 * PI * R
        ds = [r.randint(2, 6) for _ in range(3)]
        while len(set(ds)) < 3:
            ds = [r.randint(2, 6) for _ in range(3)]
        return mk(r, f"วงกลมเล็ก A, B, C ขนาดต่างกัน วางเรียงชิดกันบนเส้นผ่านศูนย์กลางของวงกลมใหญ่ ดังรูป ถ้าวงกลมใหญ่มีพื้นที่ "
                     f"{F(A)} ตร.ซม. ผลรวมเส้นรอบวงของวงกลมเล็กทั้ง 3 วงเท่ากับกี่ซม. (π = 22/7)", C, [
            f"หารัศมีวงใหญ่: 22/7 × R² = {F(A)} → R² = {R * R} → R = {R} ซม.",
            "ให้เส้นผ่านศูนย์กลางวงเล็กเป็น a, b, c จะได้ a + b + c = เส้นผ่านศูนย์กลางวงใหญ่",
            "เส้นรอบวงรวม = π(a + b + c) = π × เส้นผ่านศูนย์กลางวงใหญ่ = เส้นรอบวงวงใหญ่",
            f"= 2 × 22/7 × {R} = {F(C)} ซม."], wrong=[C / 3, C * 3, PI * R], unit="ซม.",
            fig=fig_three_circles(ds, f"พื้นที่ {F(A)}"),
            sol=[(f"22/7 × R × R = {F(A)} → R = {R} ซม. (เส้นผ่านศูนย์กลาง {2 * R})", fig_circle(f"R = {R}", "area")),
                 ("เส้นผ่านศูนย์กลางวงเล็ก a + b + c ต่อกันพอดีเท่ากับเส้นผ่านศูนย์กลางวงใหญ่", fig_three_circles(ds, "", "dia")),
                 (f"เส้นรอบวงรวม = 22/7 × (a+b+c) = 22/7 × {2 * R} = {F(C)} ซม.", fig_circle(f"R = {R}", "circ", caption=f"{F(C)} ซม."))])
    r1, r2 = 7 * r.randint(1, 5), 7 * r.randint(6, 10)
    d = 2 * PI * (r2 - r1)

    def two(mode):
        b = [CI((70, 105), 45, "#fff" if mode else FILL, HLS if mode else INK, 5 if mode else 2),
             CI((185, 105), 70, "#fff" if mode else FILL, HLS if mode else INK, 5 if mode else 2),
             L((70, 105), (115, 105), RED, 2), T(92, 94, f"{r1}", 13, RED, bold=True),
             L((185, 105), (255, 105), RED, 2), T(220, 94, f"{r2}", 13, RED, bold=True)]
        if mode:
            b += [T(70, 168, F(2 * PI * r1), 13, HLS, bold=True), T(185, 190, F(2 * PI * r2), 13, HLS, bold=True)]
        return svg(270, 200, b, 270)

    return mk(r, f"วงกลม 2 วงดังรูป มีรัศมี {r1} ซม. และ {r2} ซม. เส้นรอบวงยาวต่างกันกี่ซม. (π = 22/7)", d, [
        f"วงเล็ก = 2 × 22/7 × {r1} = {F(2 * PI * r1)}", f"วงใหญ่ = 2 × 22/7 × {r2} = {F(2 * PI * r2)}",
        f"ต่างกัน {F(d)} ซม. (หรือคิดลัด 2 × 22/7 × ({r2} − {r1}))"], wrong=[r2 - r1, PI * (r2 - r1), PI * (r2 * r2 - r1 * r1)], unit="ซม.",
        fig=two(False), sol=[(f"เส้นรอบวง {F(2 * PI * r2)} − {F(2 * PI * r1)} = {F(d)} ซม.", two(True))])


@sub("7", "7.10", "พื้นที่สามเหลี่ยมภายในสี่เหลี่ยม", "สามเหลี่ยมที่ฐาน = ด้านสี่เหลี่ยม และยอดอยู่ด้านตรงข้าม = ครึ่งหนึ่งของสี่เหลี่ยม")
def _(r, i):
    if i % 2 == 0:
        w, l = r.randint(4, 30), r.randint(6, 40)
        A = Fr(w * l, 2)
        ex_ = r.choice([0.3, 0.55, 0.7])

        def ex(split):
            def e(f, P, vl, vw):
                E = f((vl * ex_, vw))
                out = PG([P[0], P[1], E], HL, HLS, 2) + VL(E, (E[0], E[1] + 30), "E")
                if split:
                    foot = f((vl * ex_, 0))
                    out += L(E, foot, RED, 2, True) + RM(foot, E, P[1], 8, RED)
                    out += T(foot[0] + 6, (E[1] + foot[1]) / 2, f"สูง {w}", 13, RED, "start", True)
                return out
            return e

        return mk(r, f"ABCD เป็นสี่เหลี่ยมผืนผ้า AB = {l} ซม. BC = {w} ซม. จุด E อยู่บนด้าน CD ดังรูป พื้นที่สามเหลี่ยม ABE (แรเงา) เท่ากับกี่ตร.ซม.", A, [
            f"สามเหลี่ยม ABE มีฐาน AB = {l} ซม.", f"ความสูง = ระยะจาก E ลงมาที่ AB = BC = {w} ซม. (ไม่ว่า E อยู่ตรงไหน)",
            f"พื้นที่ = ½ × {l} × {w} = {F(A)} ตร.ซม."], wrong=[w * l, A / 2, A + l], unit="ตร.ซม.",
            fig=fig_rect(l, w, f"{l}", f"{w}", extra=ex(False), names="ABCD"),
            sol=[(f"ฐาน AB = {l} ซม. ความสูงจาก E = BC = {w} ซม.", fig_rect(l, w, f"{l}", f"{w}", extra=ex(True), names="ABCD")),
                 (f"พื้นที่ = ½ × {l} × {w} = {F(A)} ตร.ซม. (ครึ่งหนึ่งของสี่เหลี่ยม)", fig_rect(l, w, f"{l}", f"{w}", extra=ex(True), names="ABCD", fill="#fff"))])
    m, n = r.randint(1, 5), r.randint(1, 5)
    k = r.randint(1, 6)
    BC = (m + n) * k
    AB = r.randint(4, 30)
    BE = m * k
    A = Fr(AB * BE, 2)

    def ex2(f, P, vl, vw):
        E = f((vl, vw * m / (m + n)))
        return PG([P[0], P[1], E], HL, HLS, 2) + VL(E, (E[0] - 30, E[1]), "E") + \
            T(E[0] + 10, (E[1] + P[1][1]) / 2, f"{m} ส่วน", 12, HLS, "start", True) + \
            T(E[0] + 10, (E[1] + P[2][1]) / 2, f"{n} ส่วน", 12, INK, "start")

    return mk(r, f"ABCD เป็นสี่เหลี่ยมผืนผ้า AB = {AB} ซม. BC = {BC} ซม. จุด E อยู่บน BC โดย BE : EC = {m} : {n} ดังรูป พื้นที่สามเหลี่ยม ABE เท่ากับกี่ตร.ซม.", A, [
        f"BE = {m}/{m + n} × {BC} = {BE} ซม.", f"สามเหลี่ยม ABE เป็นมุมฉากที่ B: ฐาน AB = {AB}, สูง BE = {BE}",
        f"พื้นที่ = ½ × {AB} × {BE} = {F(A)} ตร.ซม."], wrong=[AB * BE, Fr(AB * BC, 2), Fr(AB * n * k, 2) if n != m else A + AB], unit="ตร.ซม.",
        fig=fig_rect(AB, BC, f"{AB}", None, extra=ex2, names="ABCD"),
        sol=[(f"BC = {BC} แบ่ง {m + n} ส่วน ส่วนละ {k} → BE = {m} × {k} = {BE} ซม.", fig_rect(AB, BC, f"{AB}", None, extra=ex2, names="ABCD", grid=(1, m + n))),
             (f"พื้นที่ = ½ × ฐาน {AB} × สูง {BE} = {F(A)} ตร.ซม.", fig_rect(AB, BC, f"ฐาน {AB}", None, extra=ex2, names="ABCD", fill="#fff"))])


@sub("7", "7.11", "บอกเส้นรอบรูป และอัตราส่วนด้าน", "เช่น รอบรูป 84 ด้านเป็น 2:5 → กว้าง+ยาว = 42 = 7 ส่วน")
def _(r, i):
    a, b = r.choice([(2, 5), (3, 4), (1, 2), (2, 3), (3, 5), (4, 5), (1, 3)])
    k = r.randint(2, 12)
    w, l = a * k, b * k
    P = 2 * (w + l)
    return mk(r, f"สี่เหลี่ยมผืนผ้าดังรูป มีเส้นรอบรูป {P} ซม. ความกว้าง : ความยาว = {a} : {b} มีพื้นที่กี่ตร.ซม.", w * l, [
        f"กว้าง + ยาว = {P} ÷ 2 = {w + l} ซม. = {a + b} ส่วน", f"1 ส่วน = {w + l} ÷ {a + b} = {k} ซม.",
        f"กว้าง = {a} × {k} = {w}, ยาว = {b} × {k} = {l}", f"พื้นที่ = {w} × {l} = {w * l} ตร.ซม."],
        wrong=[(P // (a + b)) ** 2 * a * b // 4 if (P // (a + b)) ** 2 * a * b // 4 != w * l else w * l + 10, w * l * 2, a * b * k], unit="ตร.ซม.",
        fig=fig_rect(b, a, f"{b} ส่วน", f"{a} ส่วน", center=f"รอบรูป {P} ซม."),
        sol=[(f"กว้าง + ยาว = {P} ÷ 2 = {w + l} ซม. = {a + b} ส่วน → 1 ส่วน = {k} ซม.",
              fig_rect(b, a, f"{b} ส่วน", f"{a} ส่วน", grid=(b, a), hl_edges=("left", "bottom"))),
             (f"กว้าง {w} ยาว {l} → พื้นที่ = {w} × {l} = {w * l} ตร.ซม.", fig_rect(b, a, f"{l} ซม.", f"{w} ซม.", fill=HL, grid=(b, a), center=f"{w * l} ตร.ซม."))])


@sub("7", "7.12", "บอกพื้นที่และอัตราส่วน เพื่อหาพื้นที่สามเหลี่ยม", "สามเหลี่ยมความสูงเท่ากัน พื้นที่เป็นอัตราส่วนเดียวกับฐาน")
def _(r, i):
    m, n = r.randint(1, 6), r.randint(1, 6)
    k = r.randint(2, 30)
    A = (m + n) * k
    pts = [(0.35, 0.8), (0, 0), (1, 0)]  # A บน, B, C

    def ex(show_h, parts):
        def e(f, P):
            D = (P[1][0] + (P[2][0] - P[1][0]) * m / (m + n), P[1][1])
            out = PG([P[0], P[1], D], HL, HLS, 2) + L(P[0], D, INK, 2) + VL(D, (D[0], D[1] - 30), "D")
            if show_h:
                foot = (P[0][0], P[1][1])
                out += L(P[0], foot, RED, 2, True) + RM(foot, P[0], P[2], 8, RED) + T(foot[0] + 6, (P[0][1] + foot[1]) / 2, "สูงเท่ากัน", 12, RED, "start", True)
            if parts:
                for j in range(1, m + n):
                    x = P[1][0] + (P[2][0] - P[1][0]) * j / (m + n)
                    out += L((x, P[1][1] - 5), (x, P[1][1] + 5), INK, 1.5)
            out += T((P[1][0] + D[0]) / 2, P[1][1] + 15, f"{m} ส่วน", 12, HLS, bold=True)
            out += T((D[0] + P[2][0]) / 2, P[1][1] + 15, f"{n} ส่วน", 12, INK)
            return out
        return e

    return mk(r, f"สามเหลี่ยม ABC มีพื้นที่ {A} ตร.ซม. จุด D อยู่บน BC โดย BD : DC = {m} : {n} ดังรูป พื้นที่สามเหลี่ยม ABD (แรเงา) เท่ากับกี่ตร.ซม.", m * k, [
        "สามเหลี่ยม ABD และ ADC มียอด A เดียวกัน จึงมีความสูงเท่ากัน",
        f"พื้นที่จึงแบ่งตามฐาน {m} : {n} → รวม {m + n} ส่วน", f"1 ส่วน = {A} ÷ {m + n} = {k}",
        f"ABD = {m} × {k} = {m * k} ตร.ซม."], wrong=[n * k, A // 2 if A // 2 != m * k else A // 3, m * k + k], unit="ตร.ซม.",
        fig=fig_tri(pts, names=("A", "B", "C"), extra=ex(False, False)),
        sol=[("ABD และ ADC ใช้ยอด A ร่วมกัน → ความสูงเท่ากัน", fig_tri(pts, names=("A", "B", "C"), extra=ex(True, False))),
             (f"ฐานแบ่ง {m + n} ส่วน → พื้นที่ก็แบ่ง {m + n} ส่วน ส่วนละ {A} ÷ {m + n} = {k}", fig_tri(pts, names=("A", "B", "C"), extra=ex(False, True))),
             (f"ABD = {m} ส่วน = {m} × {k} = {m * k} ตร.ซม.", fig_tri(pts, names=("A", "B", "C"), extra=ex(False, True)))])


# ===========================================================================
# 8. ปริมาตร
# ===========================================================================
@sub("8", "8.1", "ปริมาตรทรงกระบอก", "ปริมาตร = πr² × สูง | 1 ลิตร = 1,000 ลบ.ซม.")
def _(r, i):
    rr = 7 * r.randint(1, 4)
    h = r.randint(2, 10) * 10
    base = PI * rr * rr
    V = base * h
    if i % 2 == 0:
        return mk(r, f"ถังทรงกระบอกดังรูป รัศมี {rr} ซม. สูง {h} ซม. จุน้ำได้กี่ลิตร (π = 22/7)", V / 1000, [
            f"พื้นที่ฐาน = 22/7 × {rr} × {rr} = {F(base)} ตร.ซม.",
            f"ปริมาตร = {F(base)} × {h} = {F(V)} ลบ.ซม.", f"1,000 ลบ.ซม. = 1 ลิตร → {F(V)} ÷ 1,000 = {F(V / 1000)} ลิตร"],
            wrong=[V / 100, 2 * PI * rr * h / 1000, V / 2000], unit="ลิตร", fig=fig_cyl(f"r = {rr}", f"สูง {h}"),
            sol=[(f"พื้นที่ฐาน (วงกลมสีเหลือง) = 22/7 × {rr} × {rr} = {F(base)} ตร.ซม.", fig_cyl(f"r = {rr}", None, mode="base")),
                 (f"วางฐานซ้อนกันจนสูง {h} ซม. → ปริมาตร = {F(base)} × {h} = {F(V)} ลบ.ซม.", fig_cyl(f"r = {rr}", f"สูง {h}", 1, "stack")),
                 (f"1,000 ลบ.ซม. = 1 ลิตร → {F(V / 1000)} ลิตร", fig_cyl(f"r = {rr}", f"สูง {h}", 1, top_label=f"{F(V / 1000)} ลิตร"))])
    C = 2 * PI * rr
    return mk(r, f"กระป๋องทรงกระบอกดังรูป วัดเส้นรอบวงฐานได้ {F(C)} ซม. สูง {h} ซม. ใส่ข้าวสารครึ่งกระป๋อง มีปริมาตรข้าวกี่ลบ.ซม. (π = 22/7)", V / 2, [
        f"หารัศมี: 2 × 22/7 × r = {F(C)} → r = {rr} ซม.", f"ปริมาตรเต็มกระป๋อง = 22/7 × {rr}² × {h} = {F(V)} ลบ.ซม.",
        f"ครึ่งกระป๋อง = {F(V)} ÷ 2 = {F(V / 2)} ลบ.ซม."], wrong=[V, V / 4, C * h / 2], unit="ลบ.ซม.",
        fig=fig_cyl("r = ?", f"สูง {h}", 0.5, top_label=f"รอบฐาน {F(C)} ซม."),
        sol=[(f"2 × 22/7 × r = {F(C)} → r = {rr} ซม. → พื้นที่ฐาน {F(base)}", fig_cyl(f"r = {rr}", None, mode="base")),
             (f"เต็มกระป๋อง = {F(base)} × {h} = {F(V)} ลบ.ซม.", fig_cyl(f"r = {rr}", f"สูง {h}", 1, "stack")),
             (f"ครึ่งกระป๋อง = {F(V)} ÷ 2 = {F(V / 2)} ลบ.ซม.", fig_cyl(f"r = {rr}", f"สูง {h}", 0.5))])


def fig_letter(rects, depth_lab, labels=(), colored=True, total=None):
    """rects = [(x, y, w, h), ...] หน่วยเมตร (y ขึ้นบน)"""
    pts = [(x, y) for x, y, w, h in rects] + [(x + w, y + h) for x, y, w, h in rects]
    f = Fit(pts, 300, 220, 48)
    dx, dy = 26, -20
    b = []
    for x, y, w, h in rects:
        p0, p1 = f((x, y + h)), f((x + w, y))
        b.append(f'<rect x="{p0[0] + dx:.1f}" y="{p0[1] + dy:.1f}" width="{p1[0] - p0[0]:.1f}" height="{p1[1] - p0[1]:.1f}" fill="#cbd5e1" stroke="{INK}" stroke-width="1"/>')
    for x, y, w, h in rects:
        for cx_, cy_ in [(x, y + h), (x + w, y + h), (x + w, y)]:
            p = f((cx_, cy_))
            b.append(L(p, (p[0] + dx, p[1] + dy), INK, 1))
    for k, (x, y, w, h) in enumerate(rects):
        p0, p1 = f((x, y + h)), f((x + w, y))
        col = PALETTE[k % len(PALETTE)] if colored else FILL
        b.append(f'<rect x="{p0[0]:.1f}" y="{p0[1]:.1f}" width="{p1[0] - p0[0]:.1f}" height="{p1[1] - p0[1]:.1f}" fill="{col}" stroke="{INK}" stroke-width="2"/>')
    for (px, py, txt, col) in labels:
        p = f((px, py))
        b.append(T(p[0], p[1], txt, 11 if len(txt) > 6 else 12, col, bold=True))
    rx_ = max(rects, key=lambda q: (q[0] + q[2], q[1] + q[3]))
    p = f((rx_[0] + rx_[2], rx_[1] + rx_[3]))
    b.append(T(p[0] + dx + 4, p[1] + dy - 6, depth_lab, 12, RED, "start", True))
    if total:
        b.append(T(140, 212, total, 13, HLS, bold=True))
    return svg(300, 225, b, 300)


@sub("8", "8.2", "ปริมาตรป้ายตัวอักษร (ปริซึมรูปตัวอักษร)", "ปริมาตร = พื้นที่หน้าตัดรูปตัวอักษร × ความหนา")
def _(r, i):
    t = r.randint(1, 3)
    H = r.randint(6, 15)
    B = r.randint(5, 12)
    D = r.choice([1, 2, 3, 5])
    letter = ["L", "T", "H"][i % 3]
    if letter == "H":
        B = max(B, 2 * t + 2)
    v = max(t, 0.16 * max(H, B))          # ความหนาที่ใช้วาด (ให้มองเห็นชัด) — ตัวเลขยังเป็นค่าจริง
    if letter == "L":
        rects = [(0, 0, v, H), (v, 0, B - v, v)]
        area = H * t + (B - t) * t
        desc = f"ตัว L ดังรูป แท่งตั้งสูง {H} ม. กว้าง {t} ม. ขาล่างยาวทั้งหมด {B} ม. หนา {t} ม."
        parts = [f"ส่วนที่ 1 (แท่งตั้ง) = {H} × {t} = {H * t}", f"ส่วนที่ 2 (ขาล่าง ไม่นับที่ซ้อน) = ({B} − {t}) × {t} = {(B - t) * t}"]
        lab_q = [(v / 2, H + .07 * H, f"{t}", INK), (-.09 * B - .3, H / 2, f"{H}", INK), (B / 2, -.1 * H, f"{B}", INK),
                 (B + .08 * B, v / 2, f"{t}", INK)]
        lab_s = [(-.12 * B - .4, H / 2, f"{H}×{t}={H * t}", INK), ((v + B) / 2, -.1 * H, f"({B}−{t})×{t}={(B - t) * t}", INK)]
        wrong_area = H * t + B * t
    elif letter == "T":
        rects = [(0, H - v, B, v), ((B - v) / 2, 0, v, H - v)]
        area = B * t + (H - t) * t
        desc = f"ตัว T ดังรูป แถบบนยาว {B} ม. หนา {t} ม. แท่งตั้งสูงรวมทั้งตัว {H} ม. กว้าง {t} ม."
        parts = [f"ส่วนที่ 1 (แถบบน) = {B} × {t} = {B * t}", f"ส่วนที่ 2 (แท่งตั้ง ไม่นับที่ซ้อน) = ({H} − {t}) × {t} = {(H - t) * t}"]
        lab_q = [(B / 2, H + .08 * H, f"{B}", INK), (-.1 * B - .2, H / 2, f"{H}", INK), (B / 2, -.08 * H, f"{t}", INK),
                 (B + .07 * B, H - v / 2, f"{t}", INK)]
        lab_s = [(B / 2, H + .08 * H, f"{B}×{t}={B * t}", INK), ((B + v) / 2 + .2 * B, (H - v) / 2, f"({H}−{t})×{t}={(H - t) * t}", INK)]
        wrong_area = B * t + H * t
    else:
        mid = H / 2 - v / 2
        rects = [(0, 0, v, H), (B - v, 0, v, H), (v, mid, B - 2 * v, v)]
        area = 2 * H * t + (B - 2 * t) * t
        desc = f"ตัว H ดังรูป เสา 2 ต้นสูง {H} ม. กว้างต้นละ {t} ม. ความกว้างทั้งตัว {B} ม. คานกลางหนา {t} ม."
        parts = [f"เสา 2 ต้น = 2 × {H} × {t} = {2 * H * t}", f"คานกลาง = ({B} − {t} − {t}) × {t} = {(B - 2 * t) * t}"]
        lab_q = [(-.1 * B - .2, H / 2, f"{H}", INK), (B / 2, -.08 * H, f"{B}", INK), (v / 2, H + .07 * H, f"{t}", INK),
                 (B / 2, mid + v + .07 * H, f"คาน {t}", INK)]
        lab_s = [(-.16 * B - .3, H / 2, f"{H}×{t}={H * t}", INK), (B + .16 * B + .3, H / 2, f"{H}×{t}={H * t}", INK),
                 (B / 2, mid + v + .07 * H, f"({B}−{2 * t})×{t}={(B - 2 * t) * t}", INK)]
        wrong_area = 2 * H * t + B * t
    V = area * D
    return mk(r, f"ป้ายรูป{desc} ป้ายหนา {D} ม. ป้ายนี้มีปริมาตรกี่ลูกบาศก์เมตร", V,
              parts + [f"พื้นที่หน้าตัด = {area} ตร.ม.", f"ปริมาตร = {area} × {D} = {V} ลบ.ม."],
              wrong=[wrong_area * D, area, V + t * t * D], unit="ลบ.ม.",
              fig=fig_letter(rects, f"หนา {D} ม.", lab_q, colored=False),
              sol=[("แบ่งหน้าตัดเป็นสี่เหลี่ยมผืนผ้า (ไม่นับส่วนที่ซ้อนกัน 2 ครั้ง) แล้วหาพื้นที่ทีละชิ้น",
                    fig_letter(rects, "", lab_s, True, f"รวมหน้าตัด = {area} ตร.ม.")),
                   (f"ปริมาตร = พื้นที่หน้าตัด × ความหนา = {area} × {D} = {V} ลบ.ม.",
                    fig_letter(rects, f"หนา {D} ม.", [], True, f"{area} × {D} = {V} ลบ.ม."))])


@sub("8", "8.3", "ปริมาตรทรงสี่เหลี่ยมมุมฉาก", "ปริมาตร = กว้าง × ยาว × สูง")
def _(r, i):
    if i % 2 == 0:
        w, l, h = r.randint(5, 40), r.randint(10, 60), r.randint(5, 50)
        V = w * l * h
        f1, f2 = fig_layers(l, w, h, f"ยาว {l}", f"กว้าง {w}", f"สูง {h}")
        return mk(r, f"กล่องดังรูป กว้าง {w} ซม. ยาว {l} ซม. สูง {h} ซม. จุน้ำได้กี่ลิตร", Fr(V, 1000), [
            f"ปริมาตร = {w} × {l} × {h} = {V:,} ลบ.ซม.", f"1 ลิตร = 1,000 ลบ.ซม. → {V:,} ÷ 1,000 = {F(Fr(V, 1000))} ลิตร"],
            wrong=[Fr(V, 100), V, Fr(V, 10000)], unit="ลิตร", fig=fig_box(l, w, h, f"ยาว {l}", f"กว้าง {w}", f"สูง {h}"),
            sol=[(f"พื้นที่ฐาน = ยาว × กว้าง = {l} × {w} = {l * w:,} ตร.ซม.", f1),
                 (f"× สูง {h} → {l * w:,} × {h} = {V:,} ลบ.ซม. = {F(Fr(V, 1000))} ลิตร", f2)])
    w, l, h = Fr(r.randint(5, 30), 10), Fr(r.randint(10, 40), 10), Fr(r.randint(5, 20), 10)
    V = w * l * h
    f1, f2 = fig_layers(float(l), float(w), float(h), f"{F(l)} ม.", f"{F(w)} ม.", f"{F(h)} ม.")
    return mk(r, f"บ่อน้ำทรงสี่เหลี่ยมดังรูป กว้าง {F(w)} ม. ยาว {F(l)} ม. ลึก {F(h)} ม. จุน้ำได้กี่ลิตร", V * 1000, [
        f"ปริมาตร = {F(w)} × {F(l)} × {F(h)} = {F(V)} ลบ.ม.", f"1 ลบ.ม. = 1,000 ลิตร → {F(V * 1000)} ลิตร"],
        wrong=[V * 100, V, V * 10000], unit="ลิตร", fig=fig_box(float(l), float(w), float(h), f"{F(l)} ม.", f"{F(w)} ม.", f"ลึก {F(h)} ม.", WATERBOX),
        sol=[(f"พื้นที่ฐาน = {F(l)} × {F(w)} = {F(l * w)} ตร.ม.", f1),
             (f"× ลึก {F(h)} = {F(V)} ลบ.ม. → × 1,000 = {F(V * 1000)} ลิตร", f2)])


@sub("8", "8.4", "ปริมาตรแบบตัดออก", "ปริมาตรที่เหลือ = ปริมาตรเต็ม − ปริมาตรส่วนที่ตัดออก")
def _(r, i):
    w, l, h = r.randint(10, 30), r.randint(10, 30), r.randint(10, 30)
    pw, pd, ph = dims3(l, w, h)
    x, y = 45, 205
    if i % 2 == 0:
        s = r.randint(2, min(w, l, h) - 2)
        V = w * l * h - s ** 3
        ps = s / max(w, l, h) * 120
        ps = max(ps, 18)

        def draw(mode):
            b = box(x, y, pw, ph, pd, **(HLBOX if mode == "full" else {})) + box_lab(x, y, pw, ph, pd, f"{l}", f"{h}", f"{w}")
            if mode != "full":
                b += box(x + pw - ps, y - ph + ps, ps, ps, ps, **REDBOX, dash=True)
                b.append(T(x + pw - ps / 2, y - ph + ps / 2, f"{s}", 12, RED, bold=True))
            return svg(300, 235, b, 300)

        return mk(r, f"ไม้ทรงสี่เหลี่ยมกว้าง {w} ซม. ยาว {l} ซม. สูง {h} ซม. ตัดมุมออกเป็นลูกบาศก์ด้านละ {s} ซม. (สีแดง) ดังรูป เหลือไม้กี่ลบ.ซม.", V, [
            f"ปริมาตรเต็ม = {w} × {l} × {h} = {w * l * h:,}", f"ส่วนที่ตัด = {s} × {s} × {s} = {s ** 3:,}",
            f"เหลือ = {w * l * h:,} − {s ** 3:,} = {V:,} ลบ.ซม."], wrong=[w * l * h - 3 * s, w * l * h - s * s, V + s ** 3 * 2], unit="ลบ.ซม.",
            fig=draw("q"),
            sol=[(f"ปริมาตรเต็ม = {l} × {w} × {h} = {w * l * h:,} ลบ.ซม.", draw("full")),
                 (f"ส่วนที่ตัดออก (สีแดง) = {s} × {s} × {s} = {s ** 3:,} ลบ.ซม.", draw("q")),
                 (f"เหลือ = {w * l * h:,} − {s ** 3:,} = {V:,} ลบ.ซม.", draw("q"))])
    a, bb = r.randint(2, w - 2), r.randint(2, l - 2)
    V = w * l * h - a * bb * h
    ha, hb = bb / l * pw, a / w * pd

    def draw2(mode):
        b = box(x, y, pw, ph, pd, **(HLBOX if mode == "full" else {})) + box_lab(x, y, pw, ph, pd, f"{l}", f"{h}", f"{w}")
        if mode != "full":
            dx, dy = obl(pd)
            hx = x + (pw - ha) / 2 + (dx - obl(hb)[0]) / 2
            hy = y - ph + (dy - obl(hb)[1]) / 2
            hole = [(hx, hy), (hx + ha, hy), (hx + ha + obl(hb)[0], hy + obl(hb)[1]), (hx + obl(hb)[0], hy + obl(hb)[1])]
            b.append(PG(hole, "#475569" if mode == "q" else BAD, RED, 2))
            b.append(L((hx, hy), (hx, hy + ph), RED, 1.5, True))
            b.append(L((hx + ha, hy), (hx + ha, hy + ph), RED, 1.5, True))
            b.append(T(hx + ha / 2, hy - 12, f"รู {bb}×{a}", 12, RED, bold=True))
        return svg(300, 235, b, 300)

    return mk(r, f"แท่งคอนกรีตกว้าง {w} ซม. ยาว {l} ซม. สูง {h} ซม. เจาะรูสี่เหลี่ยมขนาด {bb} × {a} ซม. ทะลุจากบนลงล่าง ดังรูป เหลือคอนกรีตกี่ลบ.ซม.", V, [
        f"ปริมาตรเต็ม = {w * l * h:,}", f"รูที่เจาะ = {bb} × {a} × {h} = {a * bb * h:,}", f"เหลือ = {V:,} ลบ.ซม."],
        wrong=[w * l * h - a * bb, V + a * bb, (w - a) * (l - bb) * h], unit="ลบ.ซม.", fig=draw2("q"),
        sol=[(f"ปริมาตรเต็ม = {l} × {w} × {h} = {w * l * h:,}", draw2("full")),
             (f"รูเป็นทรงสี่เหลี่ยมสูงเท่าแท่ง = {bb} × {a} × {h} = {a * bb * h:,}", draw2("s")),
             (f"เหลือ = {w * l * h:,} − {a * bb * h:,} = {V:,} ลบ.ซม.", draw2("q"))])


@sub("8", "8.5", "ปริมาตรแบบบวก (นำรูปมาต่อกัน)", "ปริมาตรรวม = ปริมาตรแต่ละชิ้นบวกกัน")
def _(r, i):
    if i % 2 == 0:
        a = (r.randint(5, 20), r.randint(5, 20), r.randint(5, 20))
        b_ = (r.randint(3, 15), r.randint(3, 15), r.randint(3, 15))
        V1, V2 = math.prod(a), math.prod(b_)
        m = max(a + b_)
        sc = 85 / m
        A_ = [max(v * sc, 22) for v in a]
        B_ = [max(v * sc, 22) for v in b_]

        def draw(hl):
            x, y = 50, 215
            out = box(x, y, B_[0], B_[2], B_[1], **(HLBOX if hl == 2 else {})) + box_lab(x, y, B_[0], B_[2], B_[1], f"{b_[0]}", f"{b_[2]}", f"{b_[1]}")
            out += box(x, y - B_[2], A_[0], A_[2], A_[1], **(HLBOX if hl == 1 else dict(front=PINK, top="#fdf2f8", side="#f9a8d4")))
            out += [T(x + A_[0] / 2, y - B_[2] - A_[2] / 2, f"{a[0]}×{a[1]}×{a[2]}", 12, bold=True)]
            return svg(300, 240, out, 300)

        return mk(r, f"วางกล่องขนาด {a[0]}×{a[1]}×{a[2]} ซม. ซ้อนบนกล่องขนาด {b_[0]}×{b_[1]}×{b_[2]} ซม. ดังรูป ปริมาตรรวมกี่ลบ.ซม.", V1 + V2, [
            f"กล่องบน = {a[0]} × {a[1]} × {a[2]} = {V1:,}", f"กล่องล่าง = {b_[0]} × {b_[1]} × {b_[2]} = {V2:,}",
            f"รวม = {V1 + V2:,} ลบ.ซม."], wrong=[abs(V1 - V2), V1 + V2 + 100, V1 * 2], unit="ลบ.ซม.", fig=draw(0),
            sol=[(f"กล่องบน = {a[0]} × {a[1]} × {a[2]} = {V1:,}", draw(1)),
                 (f"กล่องล่าง = {b_[0]} × {b_[1]} × {b_[2]} = {V2:,}", draw(2)),
                 (f"รวม = {V1:,} + {V2:,} = {V1 + V2:,} ลบ.ซม.", draw(0))])
    k = r.randint(3, 5)
    w, d, h = r.randint(20, 50), r.randint(20, 40), r.randint(10, 20)
    V = sum(w * d * h * j for j in range(1, k + 1))
    bw = 190 / k
    bh = 150 / k

    def stairs(hl_layer=False):
        out = []
        for j in range(1, k + 1):
            x = 30 + (j - 1) * bw
            if hl_layer:
                for q in range(j):
                    out += box(x, 215 - q * bh, bw, bh, 55, **(HLBOX if q == 0 else {}))
            else:
                out += box(x, 215, bw, j * bh, 55)
            out.append(T(x + bw / 2, 228, f"ขั้น {j}", 11, bold=True))
        return svg(300, 240, out, 300)

    return mk(r, f"บันได {k} ขั้นทำจากคอนกรีตดังรูป ขั้นที่ 1 สูง {h} ซม. ขั้นที่ 2 สูง {2 * h} ซม. … ขั้นที่ {k} สูง {k * h} ซม. "
                 f"ทุกขั้นกว้าง {w} ซม. ลึก {d} ซม. ใช้คอนกรีตกี่ลบ.ซม.", V, [
        f"ก้อนเล็ก 1 ก้อน = {w} × {d} × {h} = {w * d * h:,} ลบ.ซม.",
        f"ขั้นที่ j มี j ก้อน → รวม 1 + 2 + … + {k} = {k * (k + 1) // 2} ก้อน",
        f"รวม = {w * d * h:,} × {k * (k + 1) // 2} = {V:,} ลบ.ซม."],
        wrong=[w * d * h * k, w * d * h * k * k, V + w * d * h], unit="ลบ.ซม.", fig=stairs(),
        sol=[(f"แบ่งเป็นก้อนเล็กขนาด {w}×{d}×{h} = {w * d * h:,} ลบ.ซม.", stairs(True)),
             (f"นับก้อน 1 + 2 + … + {k} = {k * (k + 1) // 2} ก้อน → {w * d * h:,} × {k * (k + 1) // 2} = {V:,}", stairs(True))])


def fig_cube_grid(n, big_l, hl=False, edges=False, small_l=""):
    s = 120
    x, y = 50, 205
    b = box(x, y, s, s, s)
    dx, dy = obl(s)
    for k in range(1, n):
        t = s * k / n
        b.append(L((x + t, y), (x + t, y - s), "#64748b", 1))
        b.append(L((x, y - t), (x + s, y - t), "#64748b", 1))
        b.append(L((x + t, y - s), (x + t + dx, y - s + dy), "#64748b", 1))
        b.append(L((x + dx * k / n, y - s + dy * k / n), (x + s + dx * k / n, y - s + dy * k / n), "#64748b", 1))
        b.append(L((x + s + dx * k / n, y + dy * k / n), (x + s + dx * k / n, y - s + dy * k / n), "#64748b", 1))
        b.append(L((x + s, y - t), (x + s + dx, y - t + dy), "#64748b", 1))
    if hl:
        e = s / n
        b += box(x, y - s + e, e, e, e, **HLBOX, sw=3 if edges else 2)
        b.append(T(x + e / 2, y - s + e / 2, small_l, 12, HLS, bold=True))
    b += box_lab(x, y, s, s, s, big_l, big_l, None)
    return svg(300, 235, b, 300)


def fig_cube_edges(lab):
    s = 110
    x, y = 60, 190
    dx, dy = obl(s)
    b = box(x, y, s, s, s, **HLBOX)
    b.append(L((x + dx, y + dy), (x + dx, y - s + dy), HLS, 2, True))
    b.append(L((x + dx, y + dy), (x, y), HLS, 2, True))
    b.append(L((x + dx, y + dy), (x + s + dx, y + dy), HLS, 2, True))
    b.append(T(150, 215, f"ขอบ 12 เส้น เส้นละ {lab}", 13, HLS, bold=True))
    return svg(300, 230, b, 300)


@sub("8", "8.6", "ลูกบาศก์ซ้อนกัน (ลูกบาศก์ใหญ่ประกอบจากลูกเล็ก)", "ลูกบาศก์ใหญ่ = n × n × n ลูกเล็ก → ด้านเล็ก = ด้านใหญ่ ÷ n")
def _(r, i):
    n = r.choice([2, 3, 4])
    e = Fr(r.randint(1, 8), r.choice([1, 2]))
    E = e * n
    V = E ** 3
    if not _terminating(V):
        e = Fr(r.randint(1, 8))
        E = e * n
        V = E ** 3
    s1 = (f"หาด้านลูกบาศก์ใหญ่: {F(E)} × {F(E)} × {F(E)} = {F(V)} → ด้าน {F(E)} ซม.", fig_cube_grid(n, "?", False))
    s2 = (f"{n ** 3} ลูก = {n} × {n} × {n} → แต่ละด้านแบ่ง {n} ช่วง → ลูกเล็กด้านละ {F(E)} ÷ {n} = {F(e)} ซม.",
          fig_cube_grid(n, f"{F(E)}", True, small_l=F(e)))
    if i % 2 == 0:
        return mk(r, f"ลูกบาศก์ใหญ่ปริมาตร {F(V)} ลบ.ซม. ประกอบจากลูกบาศก์เล็กขนาดเท่ากัน {n ** 3} ลูก ดังรูป ผลรวมความยาวขอบทั้งหมดของลูกบาศก์เล็ก 1 ลูกเท่ากับกี่ซม.", 12 * e, [
            f"ด้านลูกบาศก์ใหญ่: {F(E)} × {F(E)} × {F(E)} = {F(V)} → ด้าน {F(E)} ซม.",
            f"{n ** 3} ลูก = {n} × {n} × {n} → ด้านใหญ่แบ่งเป็น {n} ช่วง → ด้านเล็ก {F(E)} ÷ {n} = {F(e)} ซม.",
            f"ลูกบาศก์มีขอบ 12 เส้น → 12 × {F(e)} = {F(12 * e)} ซม."], wrong=[4 * e, 6 * e, 12 * E], unit="ซม.",
            fig=fig_cube_grid(n, "?"),
            sol=[s1, s2, (f"ลูกบาศก์มีขอบ 12 เส้น → 12 × {F(e)} = {F(12 * e)} ซม.", fig_cube_edges(f"{F(e)} ซม."))])
    return mk(r, f"ลูกบาศก์ใหญ่ปริมาตร {F(V)} ลบ.ซม. ตัดเป็นลูกบาศก์เล็กเท่าๆ กัน {n ** 3} ลูก ดังรูป ลูกเล็กแต่ละลูกมีพื้นที่ผิวกี่ตร.ซม.", 6 * e * e, [
        f"ด้านใหญ่ = {F(E)} ซม. → ด้านเล็ก = {F(E)} ÷ {n} = {F(e)} ซม.", f"พื้นที่ผิว = 6 × {F(e)} × {F(e)} = {F(6 * e * e)} ตร.ซม."],
        wrong=[e ** 3, 4 * e * e, 6 * E * E / n], unit="ตร.ซม.", fig=fig_cube_grid(n, "?"),
        sol=[s1, s2, (f"ลูกบาศก์มี 6 หน้า → 6 × {F(e)} × {F(e)} = {F(6 * e * e)} ตร.ซม.", fig_net(F(e)))])


def fig_rai():
    b = [PG([(20, 20), (180, 20), (180, 180), (20, 180)], FILL, INK, 3)]
    for k, (x, y) in enumerate([(20, 20), (100, 20), (20, 100), (100, 100)]):
        b.append(PG([(x, y), (x + 80, y), (x + 80, y + 80), (x, y + 80)], PALETTE[k], INK, 1.5))
        b.append(T(x + 40, y + 32, "1 งาน", 13, bold=True))
        b.append(T(x + 40, y + 52, "100 ตร.วา", 11))
    b.append(T(100, 198, "1 ไร่ = 4 งาน = 400 ตร.วา", 13, HLS, bold=True))
    b.append(PG([(215, 80), (275, 80), (275, 140), (215, 140)], HL, HLS, 2))
    b.append(T(245, 103, "1 ตร.วา", 12, bold=True))
    b.append(T(245, 122, "2ม.×2ม.", 11))
    b.append(T(245, 158, "= 4 ตร.ม.", 12, HLS, bold=True))
    return svg(290, 210, b, 290)


@sub("8", "8.7", "หน่วยพื้นที่ไทย ไร่ งาน ตารางวา", "1 ไร่ = 4 งาน = 400 ตร.วา | 1 งาน = 100 ตร.วา | 1 ตร.วา = 4 ตร.ม.")
def _(r, i):
    if i % 2 == 0:
        a, b, c = r.randint(1, 30), r.randint(0, 3), r.randint(0, 99)
        tw = a * 400 + b * 100 + c
        return mk(r, f"ที่ดิน {a} ไร่ {b} งาน {c} ตารางวา คิดเป็นกี่ตารางเมตร", tw * 4, [
            f"{a} ไร่ = {a} × 400 = {a * 400:,} ตร.วา", f"{b} งาน = {b} × 100 = {b * 100} ตร.วา",
            f"รวม = {a * 400:,} + {b * 100} + {c} = {tw:,} ตร.วา", f"1 ตร.วา = 4 ตร.ม. → {tw:,} × 4 = {tw * 4:,} ตร.ม."],
            wrong=[tw, tw * 2, (a * 1600 + b * 400 + c) * 4 if b or c else tw * 4 + 400], unit="ตร.ม.",
            sol=[(f"แปลงทุกอย่างเป็นตารางวาก่อน แล้ว × 4 เป็นตารางเมตร → {tw * 4:,} ตร.ม.", fig_rai())])
    tw = r.randint(500, 15000)
    a, rem = divmod(tw, 400)
    b, c = divmod(rem, 100)
    ans = f"{a} ไร่ {b} งาน {c} ตารางวา"
    return mk(r, f"ที่ดิน {tw:,} ตารางวา คิดเป็นกี่ไร่ กี่งาน กี่ตารางวา", ans, [
        f"{tw:,} ÷ 400 = {a} ไร่ เศษ {rem} ตร.วา", f"{rem} ÷ 100 = {b} งาน เศษ {c} ตร.วา", f"ตอบ {ans}"],
        wrong=[f"{tw // 100} ไร่ {(tw % 100) // 25} งาน {tw % 25} ตารางวา", f"{a} ไร่ {b + 1} งาน {c} ตารางวา",
               f"{a + 1} ไร่ {b} งาน {c} ตารางวา"],
        sol=[(f"ทุก 400 ตร.วา = 1 ไร่, ทุก 100 ตร.วา = 1 งาน → {ans}", fig_rai())])


def fig_liter():
    b = box(60, 190, 110, 110, 110, **WATERBOX) + box_lab(60, 190, 110, 110, 110, "10 ซม.", "10 ซม.", "10 ซม.")
    b.append(T(115, 135, "1 ลิตร", 16, BLUE, bold=True))
    b.append(T(150, 222, "10×10×10 = 1,000 ลบ.ซม. = 1 ลิตร", 13, HLS, bold=True))
    return svg(300, 235, b, 300)


@sub("8", "8.8", "หน่วยปริมาตร / ความยาว", "1 ลิตร = 1,000 ลบ.ซม. | 1 ลบ.ม. = 1,000 ลิตร | 1 ม. = 100 ซม. = 1,000 มม.")
def _(r, i):
    k = i % 3
    if k == 0:
        cc = r.randint(1, 900) * 50
        return mk(r, f"น้ำ {cc:,} ลูกบาศก์เซนติเมตร คิดเป็นกี่ลิตร", Fr(cc, 1000), [
            "1 ลิตร = 1,000 ลบ.ซม.", f"{cc:,} ÷ 1,000 = {F(Fr(cc, 1000))} ลิตร"], wrong=[Fr(cc, 100), Fr(cc, 10000), cc], unit="ลิตร",
            sol=[(f"กล่อง 10×10×10 ซม. จุได้ 1 ลิตร → {cc:,} ÷ 1,000 = {F(Fr(cc, 1000))} ลิตร", fig_liter())])
    if k == 1:
        m3 = Fr(r.randint(1, 80), r.choice([1, 2, 4, 10]))
        return mk(r, f"แท็งก์น้ำจุ {F(m3)} ลูกบาศก์เมตร คิดเป็นกี่ลิตร", m3 * 1000, [
            "1 ลบ.ม. = 1,000 ลิตร", f"{F(m3)} × 1,000 = {F(m3 * 1000)} ลิตร"], wrong=[m3 * 100, m3 * 1000000, m3 * 10], unit="ลิตร",
            sol=[("1 ม. = 100 ซม. → 1 ลบ.ม. = 100×100×100 = 1,000,000 ลบ.ซม. = 1,000 ลิตร",
                  fig_box(1, 1, 1, "1 ม.", "1 ม.", "1 ม.", WATERBOX))])
    w, l, h = r.randint(100, 900), r.randint(100, 900), r.randint(100, 900)
    V = Fr(w * l * h, 10 ** 9)
    return mk(r, f"กล่องขนาด {w} มม. × {l} มม. × {h} มม. มีปริมาตรกี่ลิตร", V * 1000, [
        f"แปลงเป็นเซนติเมตร (÷10): {F(Fr(w, 10))} × {F(Fr(l, 10))} × {F(Fr(h, 10))} = {F(Fr(w * l * h, 1000))} ลบ.ซม.",
        f"÷ 1,000 → {F(V * 1000)} ลิตร"], wrong=[V * 100, V * 10000, V], unit="ลิตร",
        sol=[(f"แปลง มม. → ซม. ก่อน: {F(Fr(w, 10))} × {F(Fr(l, 10))} × {F(Fr(h, 10))} ซม.",
              fig_box(l, w, h, f"{F(Fr(l, 10))} ซม.", f"{F(Fr(w, 10))} ซม.", f"{F(Fr(h, 10))} ซม.")),
             (f"= {F(Fr(w * l * h, 1000))} ลบ.ซม. ÷ 1,000 = {F(V * 1000)} ลิตร", fig_liter())])


@sub("8", "8.9", "ปริมาตรโดยหักความหนา เพื่อหาความจุ", "ด้านใน = ด้านนอก − 2 × ความหนา (ด้านที่มีผนัง 2 ข้าง)")
def _(r, i):
    t = r.randint(1, 3)
    W, Lg, H = r.randint(10, 40), r.randint(15, 60), r.randint(10, 40)
    w, l = W - 2 * t, Lg - 2 * t
    if i % 2 == 0:
        h = H - 2 * t
        kind = "กล่องมีฝาปิด"
        hs = f"สูงด้านใน = {H} − 2×{t} = {h} (มีทั้งพื้นและฝา)"
    else:
        h = H - t
        kind = "กล่องไม่มีฝา"
        hs = f"สูงด้านใน = {H} − {t} = {h} (มีแค่พื้น ไม่มีฝา)"
    V = w * l * h
    pw, pd, ph = dims3(Lg, W, H)
    tp = max(7, t / max(Lg, W, H) * 120)
    x, y = 45, 205

    def draw(inner_hl):
        b = box(x, y, pw, ph, pd, front="#f1f5f9", top="#f8fafc", side="#e2e8f0") + box_lab(x, y, pw, ph, pd, f"{Lg}", f"{H}", f"{W}")
        ih = ph - (2 * tp if i % 2 == 0 else tp)
        dx, dy = obl(pd)
        b += box(x + tp + dx * .15, y - tp + dy * .15, pw - 2 * tp, ih, pd * .7, **(HLBOX if inner_hl else {}), dash=True, op=.85)
        b.append(T(x + tp / 2, y - ph - 8, f"หนา {t}", 12, RED, bold=True))
        if inner_hl:
            b.append(T(x + pw / 2, y - ih / 2 - tp, "ที่ว่างข้างใน", 12, HLS, bold=True))
        return svg(300, 235, b, 300)

    def front_walls():
        b = [PG([(40, 30), (260, 30), (260, 190), (40, 190)], "#cbd5e1", INK, 2)]
        tt = 18
        top_wall = tt if i % 2 == 0 else 0
        b.append(PG([(40 + tt, 30 + top_wall), (260 - tt, 30 + top_wall), (260 - tt, 190 - tt), (40 + tt, 190 - tt)], HL, HLS, 2))
        b.append(T(150, 205, f"ยาวใน = {Lg} − {t} − {t} = {l}", 12, HLS, bold=True))
        b.append(T(150, 110, f"สูงใน = {h}", 13, HLS, bold=True))
        b.append(T(49, 110, f"{t}", 11, RED, bold=True))
        b.append(T(251, 110, f"{t}", 11, RED, bold=True))
        return svg(300, 215, b, 300)

    return mk(r, f"{kind} ดังรูป ขนาดภายนอกกว้าง {W} ซม. ยาว {Lg} ซม. สูง {H} ซม. ไม้หนา {t} ซม. ความจุภายในกี่ลบ.ซม.", V, [
        f"กว้างด้านใน = {W} − 2×{t} = {w}", f"ยาวด้านใน = {Lg} − 2×{t} = {l}", hs,
        f"ความจุ = {w} × {l} × {h} = {V:,} ลบ.ซม."],
        wrong=[(W - t) * (Lg - t) * (H - t), W * Lg * H, w * l * H], unit="ลบ.ซม.", fig=draw(False),
        sol=[("มองด้านหน้า: ผนังซ้าย-ขวาหนาข้างละ " + f"{t} ซม. ต้องหักออก 2 ข้าง" + (" (บน-ล่างก็หัก 2 ข้าง)" if i % 2 == 0 else " (ไม่มีฝา หักแค่พื้น)"), front_walls()),
             (f"ที่ว่างข้างใน = {w} × {l} × {h} = {V:,} ลบ.ซม.", draw(True))])


def fig_net(lab):
    cells = [(1, 0), (0, 1), (1, 1), (2, 1), (3, 1), (1, 2)]
    s = 52
    b = []
    for k, (cx_, cy_) in enumerate(cells):
        x, y = 20 + cx_ * s, 15 + cy_ * s
        b.append(PG([(x, y), (x + s, y), (x + s, y + s), (x, y + s)], PALETTE[k], INK, 2))
        b.append(T(x + s / 2, y + s / 2, k + 1, 15, bold=True))
    b.append(T(130, 185, f"6 หน้า หน้าละ {lab} × {lab}", 13, HLS, bold=True))
    return svg(250, 195, b, 250)


@sub("8", "8.10", "ปริมาตร และพื้นที่ผิวลูกบาศก์", "ปริมาตร = ด้าน³ | พื้นที่ผิว = 6 × ด้าน²")
def _(r, i):
    s = r.randint(2, 20)
    if i % 2 == 0:
        return mk(r, f"ลูกบาศก์ดังรูป ด้านยาว {s} ซม. มีพื้นที่ผิวทั้งหมดกี่ตร.ซม.", 6 * s * s, [
            f"ลูกบาศก์มี 6 หน้า แต่ละหน้า {s} × {s} = {s * s}", f"รวม 6 × {s * s} = {6 * s * s} ตร.ซม."],
            wrong=[s ** 3, 4 * s * s, 12 * s], unit="ตร.ซม.", fig=fig_box(1, 1, 1, f"{s}", f"{s}", f"{s}"),
            sol=[(f"คลี่ลูกบาศก์ออกได้ 6 หน้า แต่ละหน้า {s} × {s} = {s * s} ตร.ซม.", fig_net(s)),
                 (f"รวม 6 × {s * s} = {6 * s * s} ตร.ซม.", fig_box(1, 1, 1, f"{s}", f"{s}", f"{s}", HLBOX))])
    return mk(r, f"ลูกบาศก์ดังรูป มีปริมาตร {s ** 3:,} ลบ.ซม. มีพื้นที่ผิวทั้งหมดกี่ตร.ซม.", 6 * s * s, [
        f"หาด้าน: ? × ? × ? = {s ** 3:,} → ด้าน = {s} ซม.", f"พื้นที่ผิว = 6 × {s}² = {6 * s * s} ตร.ซม."],
        wrong=[s ** 3 // 6 if s ** 3 // 6 != 6 * s * s else 5 * s * s, 4 * s * s, s * s], unit="ตร.ซม.",
        fig=fig_box(1, 1, 1, "?", "?", "?"),
        sol=[(f"หาเลขที่คูณกัน 3 ตัวได้ {s ** 3:,}: {s} × {s} × {s} → ด้าน {s} ซม.", fig_box(1, 1, 1, f"{s}", f"{s}", f"{s}", HLBOX)),
             (f"คลี่ได้ 6 หน้า → 6 × {s} × {s} = {6 * s * s} ตร.ซม.", fig_net(s))])


@sub("8", "8.11", "ระดับน้ำลดลง (ปริมาตร ↔ ความสูง)", "ความสูงที่ลด = ปริมาตรที่หายไป ÷ พื้นที่ฐาน")
def _(r, i):
    while True:
        w, l = r.choice([10, 20, 25, 30, 40, 50]), r.choice([20, 30, 40, 50, 60])
        H = r.randint(20, 60)
        k = r.randint(1, 20)
        drop = Fr(k * 1000, w * l)
        if drop < H and _terminating(drop):
            break
    left = H - drop
    pw, pd, _ = dims3(l, w, 1)
    ph = 140
    x, y = 45, 210

    def tank(mode):
        b = []
        hw = ph * 0.85
        hl_ = hw * float(left) / H
        if mode == "q":
            b += box(x, y, pw, hw, pd, **WATERBOX, op=.9)
        else:
            b += box(x, y, pw, hl_, pd, **WATERBOX, op=.9)
            b += box(x, y - hl_, pw, hw - hl_, pd, **REDBOX, dash=True, op=.7)
            b.append(T(x + pw / 2, y - hl_ - (hw - hl_) / 2, f"ตักออก {k} ลิตร", 12, RED, bold=True))
        b += box(x, y, pw, ph, pd, front="none", top="none", side="none")
        b += box_lab(x, y, pw, 0, pd, f"{l}", None, f"{w}")
        b.append(T(x - 6, y - hw / 2, f"น้ำ {H}", 12, BLUE, "end", True))
        if mode == "ans":
            b.append(T(x + pw + obl(pd)[0] + 6, y - hl_ / 2, f"เหลือ {F(left)}", 13, HLS, "start", True))
        return svg(300, 235, b, 300)

    return mk(r, f"ตู้ปลาดังรูป ฐานกว้าง {w} ซม. ยาว {l} ซม. มีน้ำสูง {H} ซม. ตักน้ำออก {k} ลิตร ระดับน้ำจะเหลือสูงกี่ซม.", left, [
        f"{k} ลิตร = {k * 1000:,} ลบ.ซม.", f"พื้นที่ฐาน = {w} × {l} = {w * l:,} ตร.ซม.",
        f"น้ำลดลง = {k * 1000:,} ÷ {w * l:,} = {F(drop)} ซม.", f"เหลือ = {H} − {F(drop)} = {F(left)} ซม."],
        wrong=[drop, H - k, left - 1], unit="ซม.", fig=tank("q"),
        sol=[(f"น้ำที่ตักออก = ชั้นสีแดง ปริมาตร {k} ลิตร = {k * 1000:,} ลบ.ซม.", tank("drop")),
             (f"ชั้นนี้มีฐาน {l} × {w} = {w * l:,} → หนา {k * 1000:,} ÷ {w * l:,} = {F(drop)} ซม.", tank("drop")),
             (f"น้ำเหลือสูง {H} − {F(drop)} = {F(left)} ซม.", tank("ans"))])


# ===========================================================================
# 9. ห.ร.ม. / ค.ร.น.
# ===========================================================================
def _gcd_steps(nums):
    g = gcd(*nums)
    return f"ห.ร.ม. ของ {', '.join(map(str, nums))} = {g}  (" + ", ".join(f"{n} = {g}×{n // g}" for n in nums) + ")"


def _lcm_steps(nums):
    L = lcm(*nums)
    return f"ค.ร.น. ของ {', '.join(map(str, nums))} = {L}  (" + ", ".join(f"{n}: {_fstr(_factor(n))}" for n in nums) + " → เอาตัวประกอบที่มากที่สุดของแต่ละตัวมาคูณ)"


@sub("9", "9.1", "แบ่งใส่เท่าๆ กัน (ใช้ ห.ร.ม.)", "แบ่งให้ยาวที่สุด/มากที่สุดเท่าๆ กัน ไม่เหลือเศษ → ห.ร.ม.")
def _(r, i):
    g = r.randint(4, 30)
    while True:
        xs = r.sample(range(2, 12), 3)
        if gcd(*xs) == 1:
            break
    nums = [g * x for x in xs]
    if i % 2 == 0:
        return mk(r, f"เชือก 3 เส้นยาว {nums[0]}, {nums[1]} และ {nums[2]} ซม. ต้องการตัดเป็นท่อนยาวเท่ากันและยาวที่สุดโดยไม่เหลือเศษ แต่ละท่อนยาวกี่ซม.", g, [
            "'ยาวที่สุด' + 'เท่าๆ กัน' + 'ไม่เหลือ' → ใช้ ห.ร.ม.", _gcd_steps(nums), f"แต่ละท่อนยาว {g} ซม."],
            wrong=[lcm(*nums) if lcm(*nums) < 10000 else g * 2, g * 2, g // 2 if g // 2 else g + 1], unit="ซม.")
    return mk(r, f"มีส้ม {nums[0]} ผล มังคุด {nums[1]} ผล เงาะ {nums[2]} ผล จัดใส่ถุงให้ได้จำนวนถุงมากที่สุด แต่ละถุงมีผลไม้แต่ละชนิดเท่ากัน จะได้ทั้งหมดกี่ถุง", g, [
        "แต่ละชนิดต้องแบ่งลงถุงได้ลงตัว และอยากได้ถุงมากที่สุด → ห.ร.ม.", _gcd_steps(nums),
        f"ได้ {g} ถุง (แต่ละถุงมี ส้ม {xs[0]}, มังคุด {xs[1]}, เงาะ {xs[2]} ผล)"], wrong=[sum(xs), g * 2, g + sum(xs)], unit="ถุง")


@sub("9", "9.2", "เจอกันใหม่ (ใช้ ค.ร.น.)", "ทำพร้อมกันอีกครั้งเมื่อไร → ค.ร.น.")
def _(r, i):
    nums = sorted(r.sample([4, 5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30], 3))
    L = lcm(*nums)
    if L > 360:
        nums = [4, 6, 10]; L = lcm(*nums)
    if i % 2 == 0:
        h0 = r.randint(6, 10)
        t = h0 * 60 + L
        ans = f"{t // 60:02d}.{t % 60:02d} น."
        return mk(r, f"ระฆัง 3 ใบดังทุก {nums[0]}, {nums[1]} และ {nums[2]} นาที ถ้าดังพร้อมกันเวลา {h0:02d}.00 น. จะดังพร้อมกันอีกครั้งเวลาใด", ans, [
            "'พร้อมกันอีกครั้ง' → ใช้ ค.ร.น.", _lcm_steps(nums), f"อีก {L} นาที = {L // 60} ชม. {L % 60} นาที",
            f"{h0:02d}.00 + {L} นาที = {ans}"],
            wrong=[f"{(h0 * 60 + sum(nums)) // 60:02d}.{(h0 * 60 + sum(nums)) % 60:02d} น.",
                   f"{(t + 30) // 60:02d}.{(t + 30) % 60:02d} น.", f"{(h0 * 60 + gcd(*nums) * 10) // 60:02d}.{(h0 * 60 + gcd(*nums) * 10) % 60:02d} น."]
            + [f"{(t + k) // 60:02d}.{(t + k) % 60:02d} น." for k in (-30, 60, -15, 45)])
    d = r.randint(2, 4)
    return mk(r, f"เอ บี ซี ไปห้องสมุดทุก {nums[0]}, {nums[1]} และ {nums[2]} วัน ตามลำดับ ถ้าวันนี้ไปพร้อมกัน ภายใน {L * d} วันข้างหน้าจะได้เจอกันที่ห้องสมุดอีกกี่ครั้ง (ไม่นับวันนี้)", d, [
        _lcm_steps(nums), f"เจอกันทุก {L} วัน", f"{L * d} ÷ {L} = {d} ครั้ง"], wrong=[d + 1, d - 1 if d > 1 else 5, L], unit="ครั้ง")


@sub("9", "9.3", "ปักเสาให้ห่างเท่าๆ กัน (ใช้ ห.ร.ม.)", "ระยะห่างมากที่สุด = ห.ร.ม. ของด้าน | จำนวนเสา (รอบรูป) = เส้นรอบรูป ÷ ระยะห่าง")
def _(r, i):
    g = r.randint(2, 10); a, b = r.sample(range(2, 15), 2)
    while gcd(a, b) != 1:
        a, b = r.sample(range(2, 15), 2)
    L, W = g * a, g * b
    poles = 2 * (L + W) // g
    if i % 2 == 0:
        return mk(r, f"ที่ดินสี่เหลี่ยมผืนผ้ากว้าง {W} ม. ยาว {L} ม. ปักเสารอบที่ดินให้ห่างเท่าๆ กันและห่างมากที่สุด โดยมีเสาที่ทุกมุม ต้องใช้เสากี่ต้น", poles, [
            "ห่างเท่ากัน + มากที่สุด + ลงตัวทุกด้าน → ห.ร.ม.", _gcd_steps([L, W]),
            f"เส้นรอบรูป = 2 × ({L} + {W}) = {2 * (L + W)} ม.",
            f"รอบรูปปิด จำนวนเสา = {2 * (L + W)} ÷ {g} = {poles} ต้น"], wrong=[poles + 4, poles + 1, poles // 2], unit="ต้น")
    return mk(r, f"ถนนยาว {L} ม. ปักเสาไฟให้ห่างกัน {g} ม. ทั้งสองฝั่งถนน โดยปักที่ต้นและปลายถนนด้วย ต้องใช้เสาไฟกี่ต้น", 2 * (a + 1), [
        f"ฝั่งเดียว: แบ่งเป็น {L} ÷ {g} = {a} ช่วง", "ทางเปิด (มีต้น-ปลาย) เสา = ช่วง + 1", f"ฝั่งละ {a + 1} ต้น",
        f"สองฝั่ง = 2 × {a + 1} = {2 * (a + 1)} ต้น"], wrong=[2 * a, a + 1, 2 * (a + 2)], unit="ต้น")


@sub("9", "9.4", "เรียงซ้อนให้สูงเท่ากัน (ค.ร.น.)", "ความสูงเท่ากันน้อยที่สุด = ค.ร.น. ของความหนา")
def _(r, i):
    ts = sorted(r.sample([6, 8, 9, 10, 12, 15, 16, 18, 20, 24, 27, 30, 36], 3))
    L = lcm(*ts)
    if L > 2000:
        ts = [18, 27, 36]; L = lcm(*ts)
    cnt = sum(L // t for t in ts)
    return mk(r, f"หนังสือ 3 ชนิด หนาเล่มละ {ts[0]}, {ts[1]} และ {ts[2]} มม. วางซ้อนแยกเป็น 3 กองให้สูงเท่ากันและเตี้ยที่สุด ต้องใช้หนังสือทั้งหมดกี่เล่ม", cnt, [
        "สูงเท่ากัน 'น้อยที่สุด' ที่ความหนาทุกแบบเรียงได้พอดี → ค.ร.น.", _lcm_steps(ts),
        f"กองละ {L} มม.: " + ", ".join(f"{L} ÷ {t} = {L // t} เล่ม" for t in ts), f"รวม {cnt} เล่ม"],
        wrong=[L, cnt + 3, sum(ts) // gcd(*ts)], unit="เล่ม")


@sub("9", "9.5", "หาจำนวนที่ซื้อมาเป็นกอง เพื่อหาต้นทุน (ค.ร.น.)", "จำนวนที่แบ่งกองละ a, b, c ได้พอดี → ค.ร.น.")
def _(r, i):
    nums = sorted(r.sample([3, 4, 5, 6, 8, 9, 10, 12], 3))
    L = lcm(*nums)
    if i % 2 == 0:
        p = r.choice([2, 3, 5, 10])
        return mk(r, f"แม่ค้าซื้อส้มมาจำนวนหนึ่ง จัดกองละ {nums[0]}, {nums[1]} หรือ {nums[2]} ผล ได้พอดีทุกแบบ ถ้าซื้อมาน้อยที่สุด ผลละ {p} บาท เป็นเงินทุนเท่าไร", L * p, [
            _lcm_steps(nums), f"ส้มอย่างน้อย {L} ผล", f"ทุน = {L} × {p} = {L * p} บาท"],
            wrong=[math.prod(nums) * p, (L + 1) * p, L * p * 2], unit="บาท")
    rem = r.randint(1, nums[0] - 1)
    return mk(r, f"นับไข่ทีละ {nums[0]}, {nums[1]} หรือ {nums[2]} ฟอง จะเหลือเศษ {rem} ฟองทุกครั้ง ไข่มีอย่างน้อยกี่ฟอง (มากกว่า {rem})", L + rem, [
        f"ถ้าเอาเศษ {rem} ออก จะแบ่งได้พอดีทุกแบบ → เป็นพหุคูณร่วม", _lcm_steps(nums), f"ไข่ = {L} + {rem} = {L + rem} ฟอง"],
        wrong=[L, L - rem, L * 2 + rem], unit="ฟอง")


@sub("9", "9.6", "บอกเศษ: ลบเศษก่อน แล้วค่อยหา ห.ร.ม./ค.ร.น.", "หารเหลือเศษเท่ากัน → เอาเศษลบออกก่อน")
def _(r, i):
    if i % 2 == 0:
        g = r.randint(5, 30); rem = r.randint(1, g - 1)
        while True:
            xs = r.sample(range(2, 15), 3)
            if gcd(*xs) == 1:
                break
        nums = [g * x + rem for x in xs]
        return mk(r, f"จำนวนนับที่มากที่สุดที่หาร {nums[0]}, {nums[1]} และ {nums[2]} แล้วเหลือเศษ {rem} เท่ากัน คือจำนวนใด", g, [
            f"ลบเศษออกก่อน: {nums[0]} − {rem} = {nums[0] - rem}, {nums[1]} − {rem} = {nums[1] - rem}, {nums[2]} − {rem} = {nums[2] - rem}",
            "'มากที่สุด' ที่หารลงตัว → ห.ร.ม.", _gcd_steps([n - rem for n in nums])],
            wrong=[gcd(*nums) if gcd(*nums) != g else g + 1, g + rem, g * 2])
    nums = sorted(r.sample([4, 5, 6, 7, 8, 9, 12], 3)); rem = r.randint(1, nums[0] - 1)
    L = lcm(*nums)
    return mk(r, f"จำนวนนับที่น้อยที่สุดที่หารด้วย {nums[0]}, {nums[1]} และ {nums[2]} แล้วเหลือเศษ {rem} ทุกครั้ง (มากกว่า {rem}) คือจำนวนใด", L + rem, [
        f"ถ้าลบเศษ {rem} ออก จะหารลงตัวทุกตัว", _lcm_steps(nums), f"คำตอบ = {L} + {rem} = {L + rem}"],
        wrong=[L, L - rem, L + rem + nums[0]])


@sub("9", "9.7", "ความสัมพันธ์ ห.ร.ม. × ค.ร.น. = ผลคูณ 2 จำนวน",
     "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 9 เรื่อง ห.ร.ม./ค.ร.น. ของตัวเลข", added=True)
def _(r, i):
    g = r.randint(2, 15)
    while True:
        a, b = r.sample(range(2, 15), 2)
        if gcd(a, b) == 1:
            break
    A, B = g * a, g * b; L = g * a * b
    return mk(r, f"จำนวน 2 จำนวนมี ห.ร.ม. = {g} และ ค.ร.น. = {L:,} ถ้าจำนวนหนึ่งคือ {A} อีกจำนวนคือเท่าไร", B, [
        "กฎ: ห.ร.ม. × ค.ร.น. = จำนวนแรก × จำนวนที่สอง", f"{g} × {L:,} = {g * L:,}", f"อีกจำนวน = {g * L:,} ÷ {A} = {B}"],
        wrong=[L // A if L // A != B else B + g, L // g, B + g])


# ===========================================================================
# 10. อัตราส่วน
# ===========================================================================
@sub("10", "10.1", "แบ่งเงินพี่คนโต คนกลาง คนเล็ก (ทำตัวกลางให้เท่ากัน)", "โต:กลาง = 3:4, กลาง:เล็ก = 5:2 → ทำ 'กลาง' ให้เท่ากัน = 15:20:8")
def _(r, i):
    while True:
        a, b, c, d = r.randint(1, 7), r.randint(1, 7), r.randint(1, 7), r.randint(1, 7)
        if a != b and c != d and gcd(a, b) == 1 and gcd(c, d) == 1:
            break
    m = lcm(b, c)
    x, y, z = a * m // b, m, d * m // c
    k = r.choice([100, 200, 500, 1000, 2000])
    if i % 2 == 0:
        S = (x + z) * k
        diff = abs(y - z) * k
        word = "มากกว่า" if y > z else "น้อยกว่า"
        return mk(r, f"แบ่งเงินให้ลูก 3 คน ทุก {a} บาทที่คนโตได้ คนกลางได้ {b} บาท และทุก {c} บาทที่คนกลางได้ คนเล็กได้ {d} บาท "
                     f"ถ้าคนโตกับคนเล็กได้รวมกัน {S:,} บาท คนกลางได้{word}คนเล็กกี่บาท", diff, [
            f"โต : กลาง = {a} : {b} และ กลาง : เล็ก = {c} : {d}",
            f"ทำ 'กลาง' ให้เท่ากัน (ค.ร.น. ของ {b} กับ {c} = {m}) → โต : กลาง : เล็ก = {x} : {y} : {z}",
            f"โต + เล็ก = {x + z} ส่วน = {S:,} บาท → 1 ส่วน = {k:,} บาท",
            f"กลาง − เล็ก = {abs(y - z)} ส่วน = {diff:,} บาท"], wrong=[y * k, z * k, abs(y - x) * k if abs(y - x) != abs(y - z) else diff + k], unit="บาท")
    T = (x + y + z) * k
    return mk(r, f"แบ่งเงิน {T:,} บาทให้ลูก 3 คน โดย คนโต : คนกลาง = {a} : {b} และ คนกลาง : คนเล็ก = {c} : {d} คนกลางได้กี่บาท", y * k, [
        f"ทำตัวกลางให้เท่ากัน → {x} : {y} : {z}", f"รวม {x + y + z} ส่วน = {T:,} → 1 ส่วน = {k:,}", f"คนกลาง = {y} × {k:,} = {y * k:,} บาท"],
        wrong=[x * k, z * k, T * b // (a + b + c + d)], unit="บาท")


@sub("10", "10.2", "แตกเป็น 1 ส่วน เท่ากับกี่บาท (ขายอาหาร / สูตรผสม)", "หาค่าของ 1 ส่วนก่อน แล้วค่อยคูณ")
def _(r, i):
    if i % 2 == 0:
        a, b, c = r.randint(1, 6), r.randint(1, 6), r.randint(1, 6); k = r.choice([25, 50, 100, 150, 200])
        W = (a + b + c) * k
        return mk(r, f"ขนมสูตรหนึ่งใช้ แป้ง : น้ำตาล : เนย = {a} : {b} : {c} ถ้าทำขนมหนัก {W:,} กรัม ต้องใช้น้ำตาลกี่กรัม", b * k, [
            f"รวม {a} + {b} + {c} = {a + b + c} ส่วน", f"1 ส่วน = {W:,} ÷ {a + b + c} = {k} กรัม", f"น้ำตาล {b} ส่วน = {b * k} กรัม"],
            wrong=[a * k, c * k if c != b else (b + 1) * k, W // 3], unit="กรัม")
    n, p = r.choice([(3, 20), (4, 25), (5, 30), (2, 15), (6, 50)]); m = n * r.randint(2, 12)
    return mk(r, f"ร้านขายส้ม {n} ผล {p} บาท ถ้าซื้อ {m} ผล ต้องจ่ายกี่บาท", m // n * p, [
        f"{m} ผล = {m} ÷ {n} = {m // n} ชุด", f"ชุดละ {p} บาท → {m // n} × {p} = {m // n * p} บาท"],
        wrong=[m * p, m * p // (n + 1), m // n * p + p], unit="บาท")


@sub("10", "10.3", "อัตราส่วนเปลี่ยนไป (เพิ่ม/ลดจำนวนคน)", "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 10 เรื่องอัตราส่วนชาย:หญิง", added=True)
def _(r, i):
    while True:
        a, b = r.randint(2, 9), r.randint(2, 9)
        if a > b and gcd(a, b) == 1:
            break
    k = r.randint(2, 10); B, G = a * k, b * k; N = B + G
    if i % 2 == 0:
        x = B - G
        return mk(r, f"ห้องเรียนมีนักเรียน {N} คน อัตราส่วน ชาย : หญิง = {a} : {b} ต้องมีนักเรียนหญิงย้ายเข้ามาอีกกี่คน อัตราส่วนจึงจะเป็น 1 : 1", x, [
            f"1 ส่วน = {N} ÷ {a + b} = {k} คน", f"ชาย = {B} คน, หญิง = {G} คน", f"ต้องให้หญิงเท่ากับชาย → เพิ่ม {B} − {G} = {x} คน"],
            wrong=[a - b, x + k, G], unit="คน")
    y = r.randint(1, 5) * b
    newB = B
    newG = G + y
    gg = gcd(newB, newG)
    ans = f"{newB // gg} : {newG // gg}"
    return mk(r, f"ห้องเรียนมีนักเรียน {N} คน อัตราส่วน ชาย : หญิง = {a} : {b} ต่อมามีนักเรียนหญิงย้ายเข้ามา {y} คน อัตราส่วนใหม่เป็นเท่าไร", ans, [
        f"1 ส่วน = {N} ÷ {a + b} = {k} → ชาย {B}, หญิง {G}", f"หญิงใหม่ = {G} + {y} = {newG}",
        f"ชาย : หญิง = {newB} : {newG} ทอนอย่างต่ำ (÷{gg}) = {ans}"],
        wrong=[f"{a} : {b + y}", f"{newG // gg} : {newB // gg}", f"{a} : {b + 1}", f"{newB} : {newG + y}", f"{a + 1} : {b + 2}"])


# ===========================================================================
# 11. ค่าเฉลี่ย / ช่วงข้อมูล
# ===========================================================================
@sub("11", "11.1", "ตัดคะแนนมากสุดและน้อยสุด แล้วหาค่าเฉลี่ย", "ค่าเฉลี่ย = ผลรวม ÷ จำนวน")
def _(r, i):
    n = r.randint(5, 8)
    sc = [round(r.uniform(5, 10), 1) for _ in range(n)]
    sc = [Fr(str(s)) for s in sc]
    mx, mn = max(sc), min(sc)
    rest = list(sc); rest.remove(mx); rest.remove(mn)
    avg = sum(rest) / len(rest)
    avg_r = round(float(avg), 2)
    return mk(r, f"กรรมการ {n} คนให้คะแนน {', '.join(F(s) for s in sc)} ตัดคะแนนสูงสุดและต่ำสุดออก คะแนนเฉลี่ยเท่ากับเท่าไร (ทศนิยม 2 ตำแหน่ง)", avg_r, [
        f"ตัดคะแนนสูงสุด {F(mx)} และต่ำสุด {F(mn)}", f"เหลือ {len(rest)} คะแนน รวม = {F(sum(rest))}",
        f"เฉลี่ย = {F(sum(rest))} ÷ {len(rest)} ≈ {F(avg_r)}"],
        wrong=[round(float(sum(sc) / n), 2), round(float(sum(rest) / n), 2), round(avg_r + 0.1, 2)])


@sub("11", "11.2", "คิดค่าไฟฟ้า (อัตราขั้นบันได)", "แบ่งหน่วยตามขั้น แต่ละขั้นคิดราคาของตัวเอง")
def _(r, i):
    t1, t2 = r.choice([(100, 200), (150, 400), (50, 150)])
    p1, p2, p3 = r.choice([(3, 4, 5), (2, 3, 4), (3, 4, 6)])
    fee = r.choice([0, 20, 38, 40])
    u = r.randint(t2 + 1, t2 + 300) if i % 2 == 0 else r.randint(t1 + 1, t2)
    c1 = min(u, t1) * p1; c2 = max(0, min(u, t2) - t1) * p2; c3 = max(0, u - t2) * p3
    tot = c1 + c2 + c3 + fee
    q = (f"ค่าไฟ: หน่วยที่ 1–{t1} หน่วยละ {p1} บาท, หน่วยที่ {t1 + 1}–{t2} หน่วยละ {p2} บาท, เกิน {t2} หน่วยละ {p3} บาท"
         + (f" และค่าบริการ {fee} บาท" if fee else "") + f" ถ้าใช้ไฟ {u} หน่วย ต้องจ่ายกี่บาท")
    steps = [f"{min(u, t1)} หน่วยแรก × {p1} = {c1:,}"]
    if c2:
        steps.append(f"อีก {min(u, t2) - t1} หน่วย × {p2} = {c2:,}")
    if c3:
        steps.append(f"ส่วนที่เกิน {u - t2} หน่วย × {p3} = {c3:,}")
    steps.append("รวม = " + " + ".join(f"{v:,}" for v in (c1, c2, c3, fee) if v) + f" = {tot:,} บาท")
    return mk(r, q, tot, steps, wrong=[u * p3 + fee, u * p2 + fee, tot - fee if fee else tot + 50], unit="บาท")


@sub("11", "11.3", "ความเร็ว ระยะทาง เวลา และความเร็วเฉลี่ย",
     "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 11 เรื่องอัตราความเร็วการขับรถ", added=True)
def _(r, i):
    if i % 2 == 0:
        v = r.choice([40, 45, 50, 60, 72, 80, 90]); t = Fr(r.randint(2, 10), 2)
        d = v * t
        return mk(r, f"ขับรถด้วยความเร็ว {v} กม./ชม. เป็นเวลา {F(t)} ชั่วโมง ได้ระยะทางกี่กิโลเมตร", d, [
            "ระยะทาง = ความเร็ว × เวลา", f"= {v} × {F(t)} = {F(d)} กม."], wrong=[v + t, d + v, v * (t + 1)], unit="กม.")
    a, b = r.choice([(40, 60), (30, 60), (60, 90), (20, 30), (45, 90), (60, 120), (36, 45)])
    avg = Fr(2 * a * b, a + b)
    return mk(r, f"ขับรถไปด้วยความเร็ว {a} กม./ชม. และกลับทางเดิมด้วยความเร็ว {b} กม./ชม. ความเร็วเฉลี่ยตลอดการเดินทางเท่ากับกี่กม./ชม.", avg, [
        f"สมมติระยะทางเที่ยวเดียว = {lcm(a, b)} กม. (ค.ร.น. ของ {a}, {b} จะหารลงตัว)",
        f"ขาไป {lcm(a, b)} ÷ {a} = {lcm(a, b) // a} ชม., ขากลับ {lcm(a, b)} ÷ {b} = {lcm(a, b) // b} ชม.",
        f"ความเร็วเฉลี่ย = ระยะรวม ÷ เวลารวม = {2 * lcm(a, b)} ÷ {lcm(a, b) // a + lcm(a, b) // b} = {F(avg)} กม./ชม.",
        f"(ระวัง! ไม่ใช่ ({a} + {b}) ÷ 2 = {F(Fr(a + b, 2))})"], wrong=[Fr(a + b, 2), avg + 2, b - a], unit="กม./ชม.")


# ===========================================================================
# 12. บัญญัติไตรยางศ์
# ===========================================================================
@sub("12", "12.1", "ตัดหญ้าด้วยเครื่อง และคน", "เทียบงาน: เครื่อง 5 เครื่อง = คน 20 คน → 1 เครื่อง = 4 คน")
def _(r, i):
    m = r.randint(2, 8); per = r.randint(2, 6); p = m * per; k = r.randint(1, m - 1)
    need = (m - k) * per
    return mk(r, f"ตัดหญ้าสนามหนึ่งให้เสร็จใน 1 วัน ใช้เครื่องตัดหญ้า {m} เครื่อง หรือใช้คน {p} คน ถ้ามีเครื่อง {k} เครื่อง ต้องใช้คนช่วยอีกกี่คนจึงเสร็จใน 1 วัน", need, [
        f"{m} เครื่อง ทำงานเท่ากับ {p} คน → 1 เครื่อง = {p} ÷ {m} = {per} คน",
        f"งานทั้งหมด = {m} เครื่อง ใช้ไป {k} เครื่อง ขาดอีก {m - k} เครื่อง",
        f"{m - k} เครื่อง = {m - k} × {per} = {need} คน"], wrong=[p - k, need + per, k * per], unit="คน")


@sub("12", "12.2", "กราฟวงกลม (องศา → %)", "360° = 100% → 1% = 3.6°")
def _(r, i):
    while True:
        degs = [r.choice(range(36, 181, 18)) for _ in range(3)]
        rest = 360 - sum(degs)
        if rest >= 36:
            break
    degs.append(rest)
    cats = ["ค่าอาหาร", "ค่าเดินทาง", "ผ่อนรถ", "อื่นๆ"]
    k = r.choice([10, 20, 25, 50, 100])
    if i % 2 == 0:
        j = r.randint(0, 2)
        known = degs[j] * k
        return mk(r, f"แผนภูมิวงกลมแสดงรายจ่ายต่อเดือนของลุงเอ ดังรูป ถ้า{cats[j]}เดือนละ {known:,} บาท ค่าใช้จ่ายอื่นๆ เดือนละกี่บาท", degs[3] * k, [
            f"{degs[j]}° = {known:,} บาท → 1° = {known:,} ÷ {degs[j]} = {k} บาท",
            f"อื่นๆ {degs[3]}° = {degs[3]} × {k} = {degs[3] * k:,} บาท"], wrong=[known, degs[3] * k + k * 10, 360 * k // 4], unit="บาท",
            fig=fig_pie(degs, cats),
            sol=[(f"{cats[j]} {degs[j]}° = {known:,} บาท → 1° = {known:,} ÷ {degs[j]} = {k} บาท", fig_pie(degs, cats, hl=j, money={j: f"{known:,}฿"})),
                 (f"อื่นๆ {degs[3]}° × {k} = {degs[3] * k:,} บาท", fig_pie(degs, cats, hl=3, money={j: f"{known:,}฿", 3: f"{degs[3] * k:,}฿"}))])
    j = r.randint(0, 3)
    pct = Fr(degs[j] * 100, 360)
    return mk(r, f"แผนภูมิวงกลมแสดงรายจ่ายดังรูป {cats[j]}คิดเป็นกี่เปอร์เซ็นต์", pct, [
        "วงกลมทั้งวง 360° = 100%", f"{cats[j]} = {degs[j]} ÷ 360 × 100 = {F(pct)}%"], wrong=[degs[j], pct + 5, Fr(degs[j], 3)], unit="%",
        fig=fig_pie(degs, cats),
        sol=[("วงกลมทั้งวง 360° = 100%", fig_pie(degs, cats, money={q: "" for q in range(4)})),
             (f"{cats[j]} {degs[j]}° → {degs[j]} ÷ 360 × 100 = {F(pct)}%", fig_pie(degs, cats, hl=j, money={j: f"{F(pct)}%"}))])


@sub("12", "12.3", "หา % จากจำนวนที่มี เทียบกับทั้งหมด", "% = ส่วนที่สนใจ ÷ ทั้งหมด × 100")
def _(r, i):
    N = r.choice([20, 25, 40, 50, 80, 120, 200, 250, 400]); p = r.choice([10, 15, 20, 25, 30, 40, 45, 60, 75])
    part = Fr(N * p, 100)
    if part.denominator != 1:
        N = 200; part = Fr(N * p, 100)
    if i % 2 == 0:
        return mk(r, f"นักเรียน {N} คน สอบผ่าน {F(part)} คน คิดเป็นกี่เปอร์เซ็นต์", p, [
            f"% = {F(part)} ÷ {N} × 100 = {p}%"], wrong=[Fr(N, part) if part else 5, 100 - p, p + 5], unit="%")
    return mk(r, f"นักเรียนในโรงเรียน {p}% ชอบฟุตบอล คิดเป็น {F(part)} คน โรงเรียนนี้มีนักเรียนกี่คน", N, [
        f"{p}% = {F(part)} คน → 1% = {F(part / p)} คน", f"100% = {F(part / p)} × 100 = {N} คน"],
        wrong=[part * p, N + p, part * 100 // max(1, 100 - p)], unit="คน")


@sub("12", "12.4", "เปิดท่อน้ำ 2 ท่อพร้อมกัน", "1 นาทีได้กี่ถัง (นาที→ถัง) แล้วบวกกัน แล้วกลับเป็น ถัง→นาที")
def _(r, i):
    if i % 2 == 0:
        a, b = r.choice([(3, 6), (4, 12), (6, 12), (10, 15), (12, 24), (20, 30), (6, 30), (12, 60), (4, 6)])
        t = Fr(a * b, a + b)
        return mk(r, f"ท่อ A เติมน้ำเต็มถังใน {a} นาที ท่อ B เติมเต็มใน {b} นาที ถ้าเปิดพร้อมกัน จะเต็มถังในกี่นาที", t, [
            f"1 นาที: A เติมได้ 1/{a} ถัง, B เติมได้ 1/{b} ถัง",
            f"รวมกัน 1 นาที = 1/{a} + 1/{b} = {fs(Fr(1, a) + Fr(1, b))} ถัง",
            f"เต็ม 1 ถังใช้เวลา = 1 ÷ {fs(Fr(1, a) + Fr(1, b))} = {F(t)} นาที"], wrong=[Fr(a + b, 2), a + b, t + 1], unit="นาที")
    a, b = r.choice([(3, 6), (4, 12), (10, 15), (6, 10), (12, 20), (4, 6)])
    t = Fr(a * b, b - a)
    return mk(r, f"ท่อเติมน้ำเติมเต็มถังใน {a} ชั่วโมง ท่อระบายน้ำระบายหมดถังใน {b} ชั่วโมง ถ้าเปิดพร้อมกันตอนถังว่าง จะเต็มถังในกี่ชั่วโมง", t, [
        f"1 ชม.: เติมได้ 1/{a} ถัง, ระบายออก 1/{b} ถัง", f"สุทธิ = 1/{a} − 1/{b} = {fs(Fr(1, a) - Fr(1, b))} ถัง",
        f"เต็มถัง = 1 ÷ {fs(Fr(1, a) - Fr(1, b))} = {F(t)} ชม."], wrong=[b - a, Fr(a * b, a + b), t + a], unit="ชั่วโมง")


@sub("12", "12.5", "คนงานกับเวลา (แปรผกผัน)", "เพิ่มใหม่: ใน Word มีโจทย์หัวข้อ 12 เรื่องอัตราและงาน", added=True)
def _(r, i):
    while True:
        n, d = r.randint(2, 20), r.randint(2, 30); m = r.randint(2, 30)
        if m != n and (n * d) % m == 0:
            break
    ans = n * d // m
    return mk(r, f"คนงาน {n} คน สร้างบ้านเสร็จใน {d} วัน ถ้าใช้คนงาน {m} คน (ทำงานเร็วเท่ากัน) จะเสร็จในกี่วัน", ans, [
        f"งานทั้งหมด = {n} คน × {d} วัน = {n * d} 'คน-วัน'",
        "คนมากขึ้น → ใช้วันน้อยลง (แปรผกผัน)" if m > n else "คนน้อยลง → ต้องใช้วันมากขึ้น (แปรผกผัน)",
        f"ใช้ {m} คน → {n * d} ÷ {m} = {ans} วัน"], wrong=[d * m // n if d * m // n != ans else ans + 2, ans + 1, abs(d + n - m)], unit="วัน")


# ===========================================================================
# ตั้งค่าระบบ (.env) · ฐานข้อมูล · Google Login
# ===========================================================================
import os
import sys
import json
import base64
import re
import secrets
import zipfile
import datetime as dt
import xml.etree.ElementTree as ET
from functools import wraps

from flask import session, redirect, url_for, flash, get_flashed_messages, Response, g
from werkzeug.middleware.proxy_fix import ProxyFix
from sqlalchemy import (create_engine, MetaData, Table, Column, Integer, String, Text, DateTime, LargeBinary,
                        ForeignKey, select, insert, update, delete, func)
from sqlalchemy.engine import make_url

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_env():
    """อ่านไฟล์ .env (KEY=VALUE) ข้างๆ app.py โดยไม่ต้องติดตั้งไลบรารีเพิ่ม"""
    p = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(p):
        return
    for line in open(p, encoding="utf8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()


def _secret_key():
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    p = os.path.join(BASE_DIR, ".secret_key")
    if not os.path.exists(p):
        with open(p, "w") as fh:
            fh.write(secrets.token_hex(32))
    return open(p).read().strip()


app.secret_key = _secret_key()
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  PERMANENT_SESSION_LIFETIME=dt.timedelta(days=30))

# ---------- ฐานข้อมูล ----------
# ไม่ตั้ง DATABASE_URL → ใช้ SQLite ไฟล์ quiz.db ในเครื่อง
# ตั้ง DATABASE_URL เป็น PostgreSQL ฟรี (Neon / Supabase / Aiven) → ย้ายขึ้นเว็บได้ทันที


def _engine():
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return create_engine("sqlite:///" + os.path.join(BASE_DIR, "quiz.db"), future=True)
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+pg8000://" + url[len("postgresql://"):]
    u = make_url(url)
    connect_args = {}
    if u.drivername.startswith("postgresql+pg8000"):
        q = dict(u.query)
        need_ssl = q.pop("sslmode", None) not in (None, "disable") or u.host not in ("localhost", "127.0.0.1")
        q.pop("channel_binding", None)
        u = u.set(query=q)
        if need_ssl:
            connect_args["ssl_context"] = True
    return create_engine(u, future=True, pool_pre_ping=True, connect_args=connect_args)


engine = _engine()
meta = MetaData()
users_t = Table("users", meta,
                Column("id", Integer, primary_key=True),
                Column("google_sub", String(255), unique=True, nullable=False),
                Column("email", String(255)), Column("name", String(255)), Column("picture", String(500)),
                Column("created_at", DateTime), Column("last_login", DateTime))
attempts_t = Table("attempts", meta,
                   Column("id", Integer, primary_key=True),
                   Column("user_id", Integer, ForeignKey("users.id"), index=True, nullable=False),
                   Column("kind", String(20)), Column("sid", String(10)), Column("tid", String(5)),
                   Column("seed", Integer), Column("score", Integer), Column("total", Integer),
                   Column("created_at", DateTime, index=True), Column("detail", Text))
wq_t = Table("word_questions", meta,
             Column("id", Integer, primary_key=True),
             Column("source_file", String(255)), Column("position", Integer), Column("ref", String(255)),
             Column("tag", String(10)), Column("tid", String(5), index=True), Column("sid", String(10), index=True),
             Column("body", Text), Column("choices", Text), Column("answer", Integer), Column("explanation", Text))
wimg_t = Table("word_images", meta,
               Column("id", Integer, primary_key=True),
               Column("question_id", Integer, ForeignKey("word_questions.id"), index=True),
               Column("mime", String(50)), Column("data", LargeBinary))
meta.create_all(engine)

TABLES = [users_t, attempts_t, wq_t, wimg_t]


def now_utc():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def th_time(d):
    """แสดงเวลาไทย (UTC+7)"""
    return (d + dt.timedelta(hours=7)) if d else None


# ---------- Google Login ----------
GOOGLE_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
ADMIN_EMAILS = {e.strip().lower() for e in os.environ.get("ADMIN_EMAILS", "").split(",") if e.strip()}
# โหมดทดลอง (ไม่ต้องใช้ Google) เปิดอัตโนมัติเมื่อยังไม่ได้ตั้งค่า Google และใช้ได้เฉพาะเครื่องนี้ (localhost)
DEV_LOGIN = os.environ.get("DEV_LOGIN", "0" if GOOGLE_ID else "1") == "1"

oauth = None
if GOOGLE_ID and GOOGLE_SECRET:
    from authlib.integrations.flask_client import OAuth
    oauth = OAuth(app)
    oauth.register(name="google", client_id=GOOGLE_ID, client_secret=GOOGLE_SECRET,
                   server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
                   client_kwargs={"scope": "openid email profile"})


def _is_local():
    return request.remote_addr in ("127.0.0.1", "::1")


def current_user():
    if "uid" not in session:
        return None
    if "user" not in g:
        with engine.connect() as c:
            row = c.execute(select(users_t).where(users_t.c.id == session["uid"])).mappings().first()
        g.user = dict(row) if row else None
        if g.user:
            g.user["is_admin"] = (g.user["email"] or "").lower() in ADMIN_EMAILS or \
                (g.user["google_sub"].startswith("dev:") and DEV_LOGIN)
    return g.user


def login_required(fn):
    @wraps(fn)
    def wrap(*a, **k):
        if not current_user():
            if request.path.startswith("/api/"):
                return jsonify({"error": "login required"}), 401
            return redirect(url_for("login", next=request.full_path))
        return fn(*a, **k)
    return wrap


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrap(*a, **k):
        if not current_user()["is_admin"]:
            abort(403)
        return fn(*a, **k)
    return wrap


def _upsert_user(sub, email, name, picture):
    with engine.begin() as c:
        row = c.execute(select(users_t.c.id).where(users_t.c.google_sub == sub)).first()
        if row:
            c.execute(update(users_t).where(users_t.c.id == row.id).values(
                email=email, name=name, picture=picture, last_login=now_utc()))
            uid = row.id
        else:
            uid = c.execute(insert(users_t).values(google_sub=sub, email=email, name=name, picture=picture,
                                                   created_at=now_utc(), last_login=now_utc())).inserted_primary_key[0]
    session.clear()
    session.permanent = True
    session["uid"] = uid


def _safe_next(nxt):
    return nxt if nxt and nxt.startswith("/") and not nxt.startswith("//") else url_for("dashboard")


# ===========================================================================
# ข้อสอบจากไฟล์ Word (.docx) → ฐานข้อมูล
# ===========================================================================
_WNS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_ANS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_HEAD = re.compile(r"^\s*ตัวอย่างของ\s*([0-9]+(?:\.[0-9]+)?)\.?\s*(?:\[(.*?)\])?\s*(.*)$", re.S)
_CHOICE = re.compile(r"^\s*([1-4])\s*[.)]\s*(.*\S)?\s*$", re.S)
_INLINE = re.compile(r"(?:^|\s)([1-4])\s*[.)](?!\d)\s*")


def _p_text(p):
    out = []
    for node in p.iter():
        if node.tag == _WNS + "t":
            out.append(node.text or "")
        elif node.tag in (_WNS + "br", _WNS + "cr"):
            out.append("\n")
        elif node.tag == _WNS + "tab":
            out.append(" ")
    return "".join(out).replace("\xa0", " ")


def parse_docx(path):
    """คืนค่ารายการข้อสอบ: tag, ref, blocks (ข้อความ/ตาราง/รูป), choices"""
    z = zipfile.ZipFile(path)
    rels = {}
    for rel in ET.fromstring(z.read("word/_rels/document.xml.rels")):
        rels[rel.get("Id")] = rel.get("Target")
    body = ET.fromstring(z.read("word/document.xml")).find(_WNS + "body")
    qs, cur = [], None

    def finish():
        if not cur:
            return
        if len(cur["choices"]) < 4:
            # ตัวเลือกเขียนต่อกันในบรรทัดเดียว เช่น "... 1. ก 2. ข 3. ค 4. ง"
            for bi in range(len(cur["blocks"]) - 1, -1, -1):
                blk = cur["blocks"][bi]
                if "t" not in blk:
                    continue
                parts = _INLINE.split(blk["t"])
                nums = parts[1::2]
                if nums[-4:] == ["1", "2", "3", "4"]:
                    k = len(parts) - 8
                    cur["choices"] = [parts[k + 2 * j + 1].strip() for j in range(4)]
                    head = "".join(parts[:k]).strip() if k > 0 else ""
                    cur["blocks"][bi] = {"t": head} if head else {"t": ""}
                    break
        cur["blocks"] = [b for b in cur["blocks"] if b.get("t", "x").strip()]
        qs.append(cur)

    for el in body:
        if el.tag == _WNS + "tbl":
            if cur is not None:
                rows = []
                for tr in el.iter(_WNS + "tr"):
                    rows.append([" ".join(_p_text(p).strip() for p in tc.iter(_WNS + "p")).strip()
                                 for tc in tr.iter(_WNS + "tc")])
                cur["blocks"].append({"table": rows})
            continue
        if el.tag != _WNS + "p":
            continue
        text = _p_text(el).strip()
        imgs = [b.get(_RNS + "embed") for b in el.iter(_ANS + "blip")]
        m = _HEAD.match(text)
        if m:
            finish()
            cur = {"tag": m.group(1), "ref": (m.group(2) or "").strip(), "blocks": [], "choices": [], "images": []}
            if m.group(3).strip():
                cur["blocks"].append({"t": m.group(3).strip()})
        elif cur is not None:
            parts = _INLINE.split(text)
            if not cur["choices"] and parts[1::2] == ["1", "2", "3", "4"] and not parts[0].strip():
                cur["choices"] = [parts[k].strip() for k in (2, 4, 6, 8)]
                text = ""
            cm = _CHOICE.match(text)
            if cm and len(cur["choices"]) < 4 and int(cm.group(1)) == len(cur["choices"]) + 1:
                cur["choices"].append((cm.group(2) or "").strip())
            elif text.startswith("ข้อสอบเอกสาร"):
                finish()
                cur = None
                continue
            elif text:
                if cur["choices"] and len(cur["choices"]) < 4:
                    cur["choices"][-1] += " " + text
                else:
                    cur["blocks"].append({"t": text})
        if cur is not None:
            for rid in imgs:
                target = rels.get(rid, "")
                name = "word/" + target if not target.startswith("word/") else target
                if name in z.namelist():
                    ext = name.rsplit(".", 1)[-1].lower()
                    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif"}.get(ext)
                    if mime:
                        cur["blocks"].append({"img": len(cur["images"])})
                        cur["images"].append((mime, z.read(name)))
    finish()
    return qs


def import_word(paths):
    total = 0
    for path in paths:
        src = os.path.basename(path)
        qs = parse_docx(path)
        with engine.begin() as c:
            keep = {r.position: r for r in c.execute(select(wq_t).where(wq_t.c.source_file == src))}
            old_ids = [r.id for r in keep.values()]
            if old_ids:
                c.execute(delete(wimg_t).where(wimg_t.c.question_id.in_(old_ids)))
                c.execute(delete(wq_t).where(wq_t.c.id.in_(old_ids)))
            for pos, q in enumerate(qs):
                tag = q["tag"].rstrip(".")
                tid = tag.split(".")[0]
                sid = tag if tag in SUBS else (other_sid(tid) if other_sid(tid) in SUBS else None)
                prev = keep.get(pos)
                qid = c.execute(insert(wq_t).values(
                    source_file=src, position=pos, ref=q["ref"], tag=tag, tid=tid,
                    sid=prev.sid if prev is not None else sid,
                    body="", choices=(prev.choices if prev is not None and prev.answer is not None
                                      else json.dumps(q["choices"], ensure_ascii=False)),
                    answer=prev.answer if prev is not None else None,
                    explanation=prev.explanation if prev is not None else None)).inserted_primary_key[0]
                img_ids = []
                for mime, data in q["images"]:
                    img_ids.append(c.execute(insert(wimg_t).values(question_id=qid, mime=mime, data=data)).inserted_primary_key[0])
                blocks = [({"img": img_ids[b["img"]]} if "img" in b else b) for b in q["blocks"]]
                c.execute(update(wq_t).where(wq_t.c.id == qid).values(body=json.dumps(blocks, ensure_ascii=False)))
                total += 1
        print(f"นำเข้า {src}: {len(qs)} ข้อ")
    return total


def _word_rows(**where):
    st = select(wq_t)
    for k, v in where.items():
        st = st.where(getattr(wq_t.c, k) == v)
    with engine.connect() as c:
        return [dict(r) for r in c.execute(st.order_by(wq_t.c.id)).mappings()]


def word_body_html(body_json):
    out = []
    for b in json.loads(body_json or "[]"):
        if "t" in b:
            out.append(f'<p class="whitespace-pre-line">{_html.escape(b["t"])}</p>')
        elif "table" in b:
            rows = "".join("<tr>" + "".join(f'<td class="border border-slate-300 px-3 py-1">{_html.escape(cell)}</td>' for cell in row) + "</tr>"
                           for row in b["table"])
            out.append(f'<table class="my-2 text-base border-collapse bg-white">{rows}</table>')
        elif "img" in b:
            out.append(f'<img src="/word-image/{int(b["img"])}" alt="รูปประกอบโจทย์" class="my-3 mx-auto max-h-80 rounded-lg border bg-white">')
    return "".join(out)


def word_to_q(w):
    choices = json.loads(w["choices"] or "[]")
    ans = w["answer"] if w["answer"] is not None and 0 <= w["answer"] < len(choices) else -1
    steps = [s for s in (w["explanation"] or "").splitlines() if s.strip()]
    return {"q": word_body_html(w["body"]), "html": True, "choices": choices, "answer": ans,
            "answer_text": choices[ans] if ans >= 0 else "", "steps": steps, "tip": "", "fig": "", "sol": [],
            "sid": w["sid"] or w["tag"], "word_id": w["id"], "src": w["ref"] or w["source_file"]}


# ===========================================================================
# หัวข้อย่อย "อื่นๆ" — ข้อสอบจริงจาก Word ที่อ้างอิงแค่หัวข้อใหญ่ (เช่น "ตัวอย่างของ 5")
# ===========================================================================
def other_sid(tid):
    return f"{tid}.99"


for _tid, _n in WORD_MAIN_ONLY.items():
    SUBS[other_sid(_tid)] = {"tid": _tid, "sid": other_sid(_tid), "title": "อื่นๆ",
                             "note": f"ข้อสอบจริงจาก Word ที่อ้างอิงหัวข้อใหญ่บทที่ {_tid} (ไม่ได้ระบุหัวข้อย่อย)",
                             "added": True, "gen": None, "word": _n, "label": "อื่นๆ", "other": True}


# ===========================================================================
# สร้างชุดคำถาม (ชุดละ 10 ข้อ = ข้อสอบจริงจาก Word + โจทย์ที่สร้างขึ้น)
# ===========================================================================
SET_SIZE = 10
WORD_PER_SET = 4


def build(sid, seed=0, n=5, offset=0):
    s = SUBS[sid]
    out = []
    for i in range(offset, offset + n):
        r = random.Random(f"{sid}|{seed}|{i}")
        q = None
        for attempt in range(20):
            try:
                q = s["gen"](r, i)
                if len(q["choices"]) == 4:
                    break
            except (ZeroDivisionError, ValueError, IndexError, StopIteration):
                q = None
            r = random.Random(f"{sid}|{seed}|{i}|{attempt}")
        q["sid"] = sid
        out.append(q)
    return out


def word_for_sid(sid):
    return [w for w in _word_rows(sid=sid) if len(json.loads(w["choices"] or "[]")) == 4]


def build_set(sid, seed=0):
    ws = word_for_sid(sid)
    if SUBS[sid]["other"]:          # หัวข้อ "อื่นๆ" มีแต่ข้อสอบจริง
        if seed:
            ws = random.Random(f"other|{sid}|{seed}").sample(ws, min(SET_SIZE, len(ws)))
        return [word_to_q(w) for w in ws[:SET_SIZE]]
    if seed == 0:
        pick = ws[:WORD_PER_SET]
    else:
        pick = random.Random(f"word|{sid}|{seed}").sample(ws, min(WORD_PER_SET, len(ws)))
    return [word_to_q(w) for w in pick] + build(sid, seed, SET_SIZE - len(pick))


def build_exam(seed, n):
    r = random.Random(seed)
    qs = []
    for sid in r.sample([k for k, v in SUBS.items() if not v["other"]], n):
        q = build(sid, seed, 1)[0]
        q["stitle"] = SUBS[sid]["title"]
        qs.append(q)
    return qs


def build_word_set(tid, seed):
    ws = [w for w in _word_rows(tid=tid) if len(json.loads(w["choices"] or "[]")) == 4]
    if seed:
        ws = random.Random(f"wordtopic|{tid}|{seed}").sample(ws, min(SET_SIZE, len(ws)))
    else:
        ws = ws[:SET_SIZE]
    return [word_to_q(w) for w in ws]


def ordered_subs():
    return [s for t in TOPICS for s in subs_of(t[0])]


def rebuild(kind, sid, tid, seed, n):
    if kind == "practice" and sid in SUBS:
        return build_set(sid, seed)
    if kind == "exam":
        return build_exam(seed, n)
    if kind == "word" and tid in TOPIC_MAP:
        return build_word_set(tid, seed)
    abort(400)


# ===========================================================================
# สถิติผู้เรียน
# ===========================================================================
def user_attempts(uid):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(select(attempts_t).where(attempts_t.c.user_id == uid)
                                           .order_by(attempts_t.c.created_at.desc())).mappings()]


def best_by_sub(uid):
    """คะแนนดีที่สุด (เป็น %) ของแต่ละหัวข้อย่อย นับรวมข้อที่ทำในข้อสอบรวมด้วย"""
    best, seen = {}, {}
    for a in user_attempts(uid):
        if a["kind"] == "practice" and a["total"]:
            pct = round(100 * a["score"] / a["total"])
            best[a["sid"]] = max(best.get(a["sid"], 0), pct)
        for d in json.loads(a["detail"] or "[]"):
            if d.get("ok") is None or not d.get("sid"):
                continue
            s = seen.setdefault(d["sid"], [0, 0])
            s[0] += 1 if d["ok"] else 0
            s[1] += 1
    return best, seen


# ===========================================================================
# Templates
# ===========================================================================
BASE = r"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} · คณิตคิดสนุก ป.5</title>
<script src="https://cdn.tailwindcss.com"></script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Mali:wght@400;600;700&family=Sarabun:wght@400;600&display=swap" rel="stylesheet">
<script>
tailwind.config = { theme: { extend: { fontFamily: { head: ['Mali','sans-serif'], body: ['Sarabun','sans-serif'] } } } }
</script>
<style>
  body { font-family: 'Sarabun', sans-serif; }
  .font-head { font-family: 'Mali', 'Sarabun', sans-serif; }
  .choice input:checked + span { border-color: rgb(99 102 241); background: rgb(238 242 255); }
  .choice.correct span { border-color: rgb(34 197 94) !important; background: rgb(220 252 231) !important; }
  .choice.wrong span { border-color: rgb(239 68 68) !important; background: rgb(254 226 226) !important; }
</style>
</head>
<body class="min-h-screen bg-gradient-to-b from-amber-50 via-white to-sky-50 text-slate-800">
<header class="sticky top-0 z-20 bg-white/80 backdrop-blur border-b border-slate-200">
  <div class="max-w-6xl mx-auto px-4 py-3 flex items-center gap-3">
    <a href="{{ url_for('index') }}" class="flex items-center gap-2 shrink-0">
      <span class="text-3xl">🧮</span>
      <span class="font-head font-bold text-xl text-indigo-700 hidden sm:inline">คณิตคิดสนุก <span class="text-amber-500">ป.5</span></span>
    </a>
    <nav class="ml-auto flex flex-wrap items-center justify-end gap-1 text-sm">
      <a href="{{ url_for('index') }}" class="px-3 py-1.5 rounded-full hover:bg-indigo-50">📚 บทเรียน</a>
      <a href="{{ url_for('word_index') }}" class="px-3 py-1.5 rounded-full hover:bg-indigo-50">📄 ข้อสอบจริง</a>
      <a href="{{ url_for('exam') }}" class="px-3 py-1.5 rounded-full hover:bg-indigo-50">📝 ข้อสอบรวม</a>
      {% if me %}
        <a href="{{ url_for('dashboard') }}" class="px-3 py-1.5 rounded-full bg-indigo-600 text-white hover:bg-indigo-700">📊 แดชบอร์ด</a>
        {% if me.is_admin %}<a href="{{ url_for('admin_word') }}" class="px-3 py-1.5 rounded-full hover:bg-amber-50">🛠️ จัดการข้อสอบ</a>{% endif %}
        <span class="flex items-center gap-2 pl-2">
          {% if me.picture %}<img src="{{ me.picture }}" class="w-8 h-8 rounded-full" referrerpolicy="no-referrer" alt="">{% else %}<span class="w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center">🙂</span>{% endif %}
          <a href="{{ url_for('logout') }}" class="text-slate-500 hover:text-red-500">ออกจากระบบ</a>
        </span>
      {% else %}
        <a href="{{ url_for('login') }}" class="px-3 py-1.5 rounded-full bg-indigo-600 text-white hover:bg-indigo-700">เข้าสู่ระบบ</a>
      {% endif %}
    </nav>
  </div>
</header>
<main class="max-w-6xl mx-auto px-4 py-6">
{% for cat, msg in flashes %}<div class="mb-4 rounded-xl px-4 py-3 {{ 'bg-red-50 text-red-700 border border-red-200' if cat == 'error' else 'bg-emerald-50 text-emerald-700 border border-emerald-200' }}">{{ msg }}</div>{% endfor %}
{{ body|safe }}
</main>
<footer class="text-center text-xs text-slate-400 py-8">โครงสร้างบทเรียนจาก Summary Match.drawio · แนวข้อสอบจาก ตัวอย่างข้อสอบ ME / Pre-Test</footer>
</body>
</html>"""

LOGIN = r"""
<div class="max-w-md mx-auto mt-8">
  <div class="rounded-3xl bg-white shadow-xl border border-slate-100 p-8 text-center">
    <div class="text-6xl mb-2">🧮</div>
    <h1 class="font-head text-2xl font-bold text-indigo-700">เข้าสู่ระบบ คณิตคิดสนุก ป.5</h1>
    <p class="text-slate-500 mt-2">เข้าสู่ระบบเพื่อบันทึกคะแนน และดูประวัติการเรียนในแดชบอร์ด</p>
    {% if google %}
    <a href="{{ url_for('login_google', next=next) }}" class="mt-6 flex items-center justify-center gap-3 w-full rounded-xl border-2 border-slate-200 hover:border-indigo-300 hover:bg-indigo-50 py-3 font-semibold transition">
      <svg width="22" height="22" viewBox="0 0 48 48"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.6-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.6-.4-3.5z"/></svg>
      เข้าสู่ระบบด้วย Google
    </a>
    {% else %}
    <div class="mt-6 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-sm text-left p-4">
      <b>ยังไม่ได้ตั้งค่า Google Login</b><br>ใส่ <code>GOOGLE_CLIENT_ID</code> และ <code>GOOGLE_CLIENT_SECRET</code> ในไฟล์ <code>.env</code> (ดูวิธีใน README.md) แล้วรีสตาร์ทระบบ
    </div>
    {% endif %}
    {% if dev %}
    <form method="post" action="{{ url_for('login_dev') }}" class="mt-6 text-left border-t pt-5">
      <input type="hidden" name="next" value="{{ next }}">
      <label class="text-sm text-slate-500">🧪 โหมดทดลอง (ใช้ได้เฉพาะเครื่องนี้ ไม่ผ่าน Google)</label>
      <div class="flex gap-2 mt-2">
        <input name="name" required maxlength="50" placeholder="ชื่อเล่นผู้เรียน" class="flex-1 rounded-xl border border-slate-300 px-3 py-2">
        <button class="px-4 py-2 rounded-xl bg-slate-800 text-white">เข้าใช้</button>
      </div>
    </form>
    {% endif %}
  </div>
</div>
"""

INDEX = r"""
<section class="rounded-3xl bg-gradient-to-r from-indigo-500 to-violet-500 text-white p-6 md:p-8 shadow-lg mb-8 relative overflow-hidden">
  <div class="absolute -right-6 -top-6 text-[120px] opacity-20 select-none">➗</div>
  <h1 class="font-head text-2xl md:text-4xl font-bold mb-2">ฝึกทำข้อสอบคณิตศาสตร์ ป.5 ✨</h1>
  <p class="opacity-90 max-w-2xl">{{ topics|length }} หัวข้อใหญ่ {{ nsubs }} หัวข้อย่อย หัวข้อละ {{ set_size }} ข้อ
     (ข้อสอบจริงจาก Word + โจทย์ฝึกที่สร้างขึ้น) พร้อมเฉลยทีละขั้นและภาพประกอบ</p>
  <div class="mt-4 flex flex-wrap gap-3 text-sm">
    <span class="bg-white/20 rounded-full px-3 py-1">📚 {{ nsubs * set_size }} ข้อต่อรอบ</span>
    <span class="bg-white/20 rounded-full px-3 py-1">📄 ข้อสอบจริงจาก Word {{ nword }} ข้อ</span>
    {% if me %}<span class="bg-white/20 rounded-full px-3 py-1">✅ ทำแล้ว {{ done }} / {{ nsubs }} หัวข้อย่อย</span>
    {% else %}<a href="{{ url_for('login') }}" class="bg-white text-indigo-700 font-semibold rounded-full px-4 py-1">เข้าสู่ระบบเพื่อบันทึกคะแนน →</a>{% endif %}
  </div>
</section>
<div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
{% for t in topics %}
  <a href="{{ url_for('topic', tid=t.tid) }}" class="group rounded-2xl bg-white shadow-sm hover:shadow-xl transition border border-slate-100 overflow-hidden">
    <div class="h-24 bg-gradient-to-r {{ t.grad }} flex items-center px-5 gap-4">
      <span class="text-5xl drop-shadow">{{ t.icon }}</span>
      <div class="text-white">
        <div class="text-sm opacity-90">บทที่ {{ t.tid }}</div>
        <div class="font-head font-bold text-lg leading-tight">{{ t.name }}</div>
      </div>
    </div>
    <div class="p-4 text-sm text-slate-600">
      <div class="flex justify-between mb-2"><span>{{ t.subs|length }} หัวข้อย่อย</span><span>{{ t.pct }}%</span></div>
      <div class="h-2 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-gradient-to-r {{ t.grad }}" style="width:{{ t.pct }}%"></div></div>
      <ul class="mt-3 space-y-1">
      {% for s in t.subs[:3] %}<li class="truncate">• {{ s.sid }} {{ s.title }}</li>{% endfor %}
      {% if t.subs|length > 3 %}<li class="text-indigo-500">และอีก {{ t.subs|length - 3 }} หัวข้อ →</li>{% endif %}
      </ul>
    </div>
  </a>
{% endfor %}
</div>
"""

TOPIC = r"""
<a href="{{ url_for('index') }}" class="text-sm text-indigo-600 hover:underline">← กลับหน้าบทเรียน</a>
<div class="mt-3 mb-6 rounded-3xl bg-gradient-to-r {{ t.grad }} text-white p-6 shadow flex items-center gap-4">
  <span class="text-6xl">{{ t.icon }}</span>
  <div class="flex-1"><div class="opacity-90">บทที่ {{ t.tid }}</div><h1 class="font-head text-3xl font-bold">{{ t.name }}</h1>
  {% if word_main %}<p class="text-sm opacity-90 mt-1">ใน Word มีข้อสอบที่อ้างอิงหัวข้อใหญ่นี้ {{ word_main }} ข้อ</p>{% endif %}</div>
  {% if nword_topic %}<a href="{{ url_for('word_practice', tid=t.tid) }}" class="shrink-0 bg-white text-slate-800 font-semibold rounded-xl px-4 py-2 hover:bg-amber-50">📄 ทำข้อสอบจริงบทนี้ ({{ nword_topic }} ข้อ)</a>{% endif %}
</div>
<div class="grid md:grid-cols-2 gap-4">
{% for s in subs %}
  <a href="{{ url_for('practice', sid=s.sid) }}" class="block rounded-2xl bg-white border border-slate-100 shadow-sm hover:shadow-lg hover:-translate-y-0.5 transition p-5">
    <div class="flex items-start gap-3">
      <span class="shrink-0 w-14 h-14 rounded-xl bg-gradient-to-br {{ t.grad }} text-white font-head font-bold flex items-center justify-center {{ 'text-base' if s.other else 'text-lg' }}">{{ s.label }}</span>
      <div class="min-w-0 flex-1">
        <h3 class="font-head font-bold text-lg leading-snug">{{ s.title }}</h3>
        <p class="text-sm text-slate-500 mt-1">{{ s.note }}</p>
        <div class="flex flex-wrap gap-2 mt-3 text-xs">
          {% if s.added %}<span class="px-2 py-0.5 rounded-full bg-violet-100 text-violet-700">🆕 หัวข้อเพิ่มใหม่</span>
          {% else %}<span class="px-2 py-0.5 rounded-full bg-sky-100 text-sky-700">🗺️ จาก drawIO</span>{% endif %}
          {% if wcount[s.sid] %}<span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">📄 ข้อสอบจริงจาก Word {{ wcount[s.sid] }} ข้อ</span>
          {% else %}<span class="px-2 py-0.5 rounded-full bg-amber-100 text-amber-700">✨ สร้างข้อสอบเพิ่ม (ไม่มีใน Word)</span>{% endif %}
          {% if best.get(s.sid) is not none %}<span class="px-2 py-0.5 rounded-full {{ 'bg-yellow-100 text-yellow-700' if best[s.sid] == 100 else 'bg-indigo-100 text-indigo-700' }}">⭐ ดีที่สุด {{ best[s.sid] }}%</span>
          {% else %}<span class="px-2 py-0.5 rounded-full bg-slate-100 text-slate-500">ยังไม่ได้ทำ</span>{% endif %}
        </div>
      </div>
    </div>
  </a>
{% endfor %}
</div>
"""

QUIZ = r"""
<a href="{{ back_url }}" class="text-sm text-indigo-600 hover:underline">← {{ back_label }}</a>
<div class="mt-3 mb-6 rounded-3xl bg-white border border-slate-100 shadow-sm p-6 flex flex-col md:flex-row md:items-center gap-4">
  <div class="flex-1">
    <div class="text-sm text-slate-500">{{ crumb }}</div>
    <h1 class="font-head text-2xl md:text-3xl font-bold text-indigo-700">{{ heading }}</h1>
    {% if note %}<p class="mt-2 inline-block bg-amber-50 border border-amber-200 text-amber-800 rounded-xl px-3 py-2 text-sm">💡 จำง่ายๆ: {{ note }}</p>{% endif %}
  </div>
  <div class="flex flex-wrap gap-2">
    <a href="{{ std_url }}" class="px-4 py-2 rounded-xl border {{ 'bg-indigo-600 text-white border-indigo-600' if seed == 0 else 'border-slate-300 hover:bg-slate-50' }}">ชุดมาตรฐาน</a>
    <a href="{{ new_url }}" class="px-4 py-2 rounded-xl bg-amber-400 hover:bg-amber-500 text-slate-900 font-semibold">🎲 สุ่มชุดใหม่</a>
  </div>
</div>
{% if not qs %}<div class="rounded-2xl bg-white border p-8 text-center text-slate-500">ยังไม่มีข้อสอบในหมวดนี้</div>{% endif %}
<form id="quiz" class="space-y-5" onsubmit="return false">
{% for q in qs %}
  {% set qi = loop.index0 %}
  <div class="qcard rounded-2xl bg-white border {{ 'border-emerald-200' if q.word_id else 'border-slate-100' }} shadow-sm p-5" data-ans="{{ q.answer }}">
    <div class="flex gap-3">
      <span class="shrink-0 w-9 h-9 rounded-full {{ 'bg-emerald-100 text-emerald-700' if q.word_id else 'bg-indigo-100 text-indigo-700' }} font-head font-bold flex items-center justify-center">{{ loop.index }}</span>
      <div class="flex-1 min-w-0">
        {% if q.word_id %}<div class="text-xs mb-1"><span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">📄 ข้อสอบจริง · {{ q.src }}</span>{% if show_sid %} <span class="text-slate-400">หัวข้อ {{ q.sid }}</span>{% endif %}</div>
        {% elif show_sid %}<div class="text-xs text-slate-400 mb-1">หัวข้อ {{ q.sid }} · {{ q.stitle }}</div>{% endif %}
        {% if q.html %}<div class="text-lg leading-relaxed space-y-1">{{ q.q|safe }}</div>{% else %}<p class="text-lg leading-relaxed">{{ q.q }}</p>{% endif %}
        {% if q.fig %}<div class="mt-3 flex justify-center rounded-xl bg-slate-50 border border-slate-100 p-3">{{ q.fig|safe }}</div>{% endif %}
        <div class="grid sm:grid-cols-2 gap-2 mt-4">
        {% for c in q.choices %}
          <label class="choice cursor-pointer">
            <input type="radio" name="q{{ qi }}" value="{{ loop.index0 }}" class="sr-only">
            <span class="block border-2 border-slate-200 rounded-xl px-4 py-2.5 hover:border-indigo-300 transition">
              <b class="text-indigo-500 mr-1">{{ loop.index }}.</b> {{ c }}</span>
          </label>
        {% endfor %}
        </div>
        <div class="mt-3 flex items-center gap-3">
          <button type="button" class="toggle text-sm text-indigo-600 hover:underline">👀 ดูเฉลย</button>
          <span class="result text-sm font-semibold"></span>
        </div>
        <div class="sol hidden mt-3 rounded-xl {{ 'bg-emerald-50 border-emerald-200' if q.answer >= 0 else 'bg-slate-50 border-slate-200' }} border p-4">
          {% if q.answer >= 0 %}
          <div class="font-head font-bold text-emerald-700 mb-2">✅ คำตอบ: ข้อ {{ q.answer + 1 }}. {{ q.answer_text }}</div>
          {% else %}
          <div class="font-head font-bold text-slate-600 mb-1">📝 ข้อนี้ยังไม่มีเฉลย</div>
          <p class="text-sm text-slate-500">ครูยังไม่ได้ใส่คำตอบของข้อสอบจริงข้อนี้ ข้อนี้จึงยังไม่นับคะแนน</p>
          {% endif %}
          {% if q.steps %}<ol class="list-decimal ml-5 space-y-1 text-slate-700">
          {% for s in q.steps %}<li>{{ s }}</li>{% endfor %}
          </ol>{% endif %}
          {% if q.sol %}
          <div class="mt-4 font-head font-bold text-emerald-700">🖼️ ดูภาพทีละขั้น</div>
          <div class="mt-2 grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {% for cap, img in q.sol %}
            <figure class="bg-white rounded-xl border border-emerald-100 p-3 flex flex-col">
              <div class="flex justify-center items-center flex-1">{{ img|safe }}</div>
              <figcaption class="text-sm mt-2"><span class="inline-block bg-emerald-600 text-white rounded-full px-2 py-0.5 text-xs mr-1">ขั้นที่ {{ loop.index }}</span>{{ cap }}</figcaption>
            </figure>
          {% endfor %}
          </div>
          {% endif %}
        </div>
      </div>
    </div>
  </div>
{% endfor %}
  {% if qs %}
  <div class="sticky bottom-4 flex flex-wrap items-center gap-3 rounded-2xl bg-white/90 backdrop-blur border border-slate-200 shadow-lg p-4">
    <button id="check" type="button" class="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold">ตรวจคำตอบ</button>
    <button id="reset" type="button" class="px-4 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-50">ล้างคำตอบ</button>
    <span id="score" class="font-head text-lg"></span>
    <span id="saved" class="text-sm text-slate-500"></span>
    <span class="ml-auto flex gap-2 text-sm">
      {% if prev_url %}<a href="{{ prev_url }}" class="px-3 py-2 rounded-xl hover:bg-slate-100">← หัวข้อก่อนหน้า</a>{% endif %}
      {% if next_url %}<a href="{{ next_url }}" class="px-3 py-2 rounded-xl bg-slate-800 text-white hover:bg-slate-900">หัวข้อถัดไป →</a>{% endif %}
    </span>
  </div>
  {% endif %}
</form>
<script>
const SUBMIT = {{ submit|tojson }};
const cards = [...document.querySelectorAll('.qcard')];
let savedOnce = false;
cards.forEach(c => c.querySelector('.toggle').onclick = () => c.querySelector('.sol').classList.toggle('hidden'));
const checkBtn = document.getElementById('check');
if (checkBtn) checkBtn.onclick = async () => {
  let ok = 0, graded = 0;
  const answers = [];
  cards.forEach(c => {
    const ans = +c.dataset.ans; const sel = c.querySelector('input:checked');
    answers.push(sel ? +sel.value : null);
    const res = c.querySelector('.result');
    c.querySelectorAll('.choice').forEach((l, j) => { l.classList.remove('correct', 'wrong'); if (j === ans) l.classList.add('correct'); });
    if (ans < 0) { res.textContent = '📝 ข้อนี้ยังไม่มีเฉลย (ไม่นับคะแนน)'; res.className = 'result text-sm font-semibold text-slate-400'; return; }
    graded++;
    if (sel) { if (+sel.value === ans) { ok++; res.textContent = '🎉 ถูกต้อง!'; res.className = 'result text-sm font-semibold text-green-600'; }
               else { sel.closest('.choice').classList.add('wrong'); res.textContent = '❌ ยังไม่ถูก ลองดูเฉลยนะ'; res.className = 'result text-sm font-semibold text-red-500';
                      c.querySelector('.sol').classList.remove('hidden'); } }
    else { res.textContent = '⚪ ยังไม่ได้ตอบ'; res.className = 'result text-sm font-semibold text-slate-400'; }
  });
  const msg = ok === graded ? ' สุดยอด! 🏆' : ok >= graded * 0.6 ? ' เก่งมาก! 👍' : ' สู้ๆ ลองอีกครั้งนะ 💪';
  document.getElementById('score').textContent = `ได้ ${ok} / ${graded} คะแนน` + msg;
  const saved = document.getElementById('saved');
  if (savedOnce || answers.every(a => a === null)) return;
  try {
    const r = await fetch('{{ url_for("api_submit") }}', {method: 'POST', headers: {'Content-Type': 'application/json'},
                         body: JSON.stringify(Object.assign({}, SUBMIT, {answers}))});
    if (r.status === 401) { saved.innerHTML = '⚠️ <a class="underline" href="{{ url_for("login") }}">เข้าสู่ระบบ</a> เพื่อบันทึกคะแนน'; return; }
    const d = await r.json();
    if (d.saved) { savedOnce = true; saved.textContent = '💾 บันทึกลงประวัติแล้ว'; }
  } catch (e) { saved.textContent = '⚠️ บันทึกไม่สำเร็จ'; }
};
const resetBtn = document.getElementById('reset');
if (resetBtn) resetBtn.onclick = () => {
  document.querySelectorAll('input[type=radio]').forEach(x => x.checked = false);
  document.querySelectorAll('.choice').forEach(l => l.classList.remove('correct', 'wrong'));
  document.querySelectorAll('.result').forEach(r => r.textContent = '');
  document.querySelectorAll('.sol').forEach(s => s.classList.add('hidden'));
  document.getElementById('score').textContent = '';
};
</script>
"""

DASH = r"""
<div class="flex flex-col md:flex-row md:items-center gap-4 mb-6">
  <div class="flex items-center gap-4 flex-1">
    {% if me.picture %}<img src="{{ me.picture }}" class="w-16 h-16 rounded-full shadow" referrerpolicy="no-referrer" alt="">{% else %}<div class="w-16 h-16 rounded-full bg-indigo-100 flex items-center justify-center text-3xl">🙂</div>{% endif %}
    <div>
      <div class="text-slate-500 text-sm">แดชบอร์ดการเรียนของ</div>
      <h1 class="font-head text-2xl md:text-3xl font-bold text-indigo-700">{{ me.name or me.email }}</h1>
      {% if me.email %}<div class="text-sm text-slate-400">{{ me.email }}</div>{% endif %}
    </div>
  </div>
  <a href="{{ url_for('index') }}" class="self-start md:self-auto px-4 py-2 rounded-xl bg-amber-400 hover:bg-amber-500 font-semibold">▶️ เรียนต่อ</a>
</div>

<div class="grid grid-cols-2 lg:grid-cols-5 gap-3 mb-6">
{% for label, value, sub in tiles %}
  <div class="rounded-2xl bg-white border border-slate-100 shadow-sm p-4">
    <div class="text-sm text-slate-500">{{ label }}</div>
    <div class="font-head text-3xl font-bold text-slate-800 mt-1">{{ value }}</div>
    <div class="text-xs text-slate-400 mt-1">{{ sub }}</div>
  </div>
{% endfor %}
</div>

<div class="grid lg:grid-cols-5 gap-5 mb-6">
  <section class="lg:col-span-3 rounded-2xl bg-white border border-slate-100 shadow-sm p-5">
    <h2 class="font-head font-bold text-lg">จำนวนข้อที่ทำ 14 วันล่าสุด</h2>
    <p class="text-sm text-slate-500 mb-3">ชี้ที่แท่งเพื่อดูจำนวนข้อและจำนวนที่ตอบถูก</p>
    {{ chart|safe }}
  </section>
  <section class="lg:col-span-2 rounded-2xl bg-white border border-slate-100 shadow-sm p-5">
    <h2 class="font-head font-bold text-lg mb-3">🎯 หัวข้อที่ควรฝึกเพิ่ม</h2>
    {% if weak %}
    <ul class="space-y-2">
    {% for w in weak %}
      <li class="flex items-center gap-3">
        <span class="w-12 shrink-0 font-head font-bold text-indigo-700">{{ w.sid }}</span>
        <div class="flex-1 min-w-0">
          <div class="truncate text-sm">{{ w.title }}</div>
          <div class="h-1.5 bg-slate-100 rounded-full mt-1"><div class="h-full rounded-full bg-indigo-500" style="width:{{ w.pct }}%"></div></div>
        </div>
        <span class="text-sm w-12 text-right">{{ w.pct }}%</span>
        <a href="{{ url_for('practice', sid=w.sid, seed=w.seed) }}" class="text-xs px-2 py-1 rounded-lg bg-indigo-50 text-indigo-700 hover:bg-indigo-100">ฝึก</a>
      </li>
    {% endfor %}
    </ul>
    {% else %}<p class="text-slate-500 text-sm">ทำแบบฝึกหัดก่อนสักหน่อย แล้วระบบจะบอกว่าควรฝึกหัวข้อไหนเพิ่ม</p>{% endif %}
  </section>
</div>

<section class="rounded-2xl bg-white border border-slate-100 shadow-sm p-5 mb-6">
  <h2 class="font-head font-bold text-lg">ความก้าวหน้าแต่ละบท</h2>
  <p class="text-sm text-slate-500 mb-4">แต่ละช่องคือ 1 หัวข้อย่อย ยิ่งสีเข้ม คะแนนดีที่สุดยิ่งสูง (ช่องว่าง = ยังไม่ได้ทำ) คลิกเพื่อไปฝึก</p>
  <div class="space-y-3">
  {% for t in topics %}
    <div class="flex flex-col sm:flex-row sm:items-center gap-2">
      <a href="{{ url_for('topic', tid=t.tid) }}" class="sm:w-64 shrink-0 text-sm font-semibold hover:text-indigo-600">{{ t.icon }} {{ t.tid }}. {{ t.name }}</a>
      <div class="flex flex-wrap gap-1 flex-1">
      {% for c in t.cells %}
        <a href="{{ url_for('practice', sid=c.sid) }}" title="{{ c.sid }} {{ c.title }} — {{ c.label }}"
           class="w-9 h-9 rounded-lg text-[10px] flex items-center justify-center border {{ c.cls }}">{{ 'อื่นๆ' if c.sid.endswith('.99') else c.sid }}</a>
      {% endfor %}
      </div>
      <span class="text-sm text-slate-500 sm:w-24 sm:text-right">{{ t.done }}/{{ t.cells|length }} หัวข้อ</span>
    </div>
  {% endfor %}
  </div>
  <div class="flex flex-wrap items-center gap-3 mt-4 text-xs text-slate-500">
    <span class="flex items-center gap-1"><span class="w-4 h-4 rounded border bg-white"></span>ยังไม่ได้ทำ</span>
    <span class="flex items-center gap-1"><span class="w-4 h-4 rounded bg-indigo-100"></span>ต่ำกว่า 50%</span>
    <span class="flex items-center gap-1"><span class="w-4 h-4 rounded bg-indigo-300"></span>50–79%</span>
    <span class="flex items-center gap-1"><span class="w-4 h-4 rounded bg-indigo-600"></span>80–100%</span>
  </div>
</section>

<section class="rounded-2xl bg-white border border-slate-100 shadow-sm p-5">
  <h2 class="font-head font-bold text-lg mb-3">🕘 ประวัติการทำแบบฝึกหัด</h2>
  {% if recent %}
  <div class="overflow-x-auto">
  <table class="w-full text-sm">
    <thead><tr class="text-left text-slate-500 border-b"><th class="py-2 pr-3">วันเวลา</th><th class="pr-3">ชุด</th><th class="pr-3">หัวข้อ</th><th class="pr-3 text-right">คะแนน</th><th></th></tr></thead>
    <tbody>
    {% for a in recent %}
      <tr class="border-b last:border-0">
        <td class="py-2 pr-3 whitespace-nowrap text-slate-500">{{ a.when }}</td>
        <td class="pr-3 whitespace-nowrap">{{ a.kind_label }}</td>
        <td class="pr-3">{{ a.title }}</td>
        <td class="pr-3 text-right whitespace-nowrap"><b>{{ a.score }}</b>/{{ a.total }} <span class="text-slate-400">({{ a.pct }}%)</span></td>
        <td class="text-right"><a href="{{ a.url }}" class="text-indigo-600 hover:underline whitespace-nowrap">ทำชุดเดิมอีกครั้ง</a></td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}<p class="text-slate-500 text-sm">ยังไม่มีประวัติ เริ่มจาก <a class="text-indigo-600 underline" href="{{ url_for('index') }}">หน้าบทเรียน</a> ได้เลย</p>{% endif %}
</section>
"""

WORD_INDEX = r"""
<h1 class="font-head text-3xl font-bold text-indigo-700 mb-1">📄 ข้อสอบจริงจากไฟล์ Word</h1>
<p class="text-slate-500 mb-6">นำเข้าจาก "ตัวอย่างข้อสอบ ME" และ "ตัวอย่างข้อสอบ Pre-Test" ทั้งหมด {{ total }} ข้อ
  (มีเฉลยแล้ว {{ keyed }} ข้อ) · ข้อสอบเหล่านี้ยังถูกสุ่มรวมอยู่ในแบบฝึกหัดของแต่ละหัวข้อย่อยด้วย</p>
{% if not total %}<div class="rounded-xl bg-amber-50 border border-amber-200 p-4 text-amber-800">ยังไม่ได้นำเข้าข้อสอบ — รัน <code>python app.py import-word "ไฟล์.docx"</code></div>{% endif %}
<div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
{% for t in topics %}{% if t.n %}
  <a href="{{ url_for('word_practice', tid=t.tid) }}" class="rounded-2xl bg-white border border-slate-100 shadow-sm hover:shadow-lg p-5 flex items-center gap-4">
    <span class="text-4xl">{{ t.icon }}</span>
    <div class="flex-1"><div class="font-head font-bold">{{ t.tid }}. {{ t.name }}</div>
      <div class="text-sm text-slate-500">{{ t.n }} ข้อ · มีเฉลย {{ t.k }} ข้อ</div></div>
    <span class="text-indigo-500">→</span>
  </a>
{% endif %}{% endfor %}
</div>
"""

ADMIN = r"""
<h1 class="font-head text-3xl font-bold text-indigo-700">🛠️ จัดการข้อสอบจาก Word</h1>
<p class="text-slate-500 mb-4">ไฟล์ Word ไม่มีเฉลย — เลือกคำตอบที่ถูก เขียนวิธีคิด (บรรทัดละ 1 ขั้น) และจัดหัวข้อย่อยได้ที่นี่ ·
  ทั้งหมด {{ total }} ข้อ มีเฉลยแล้ว {{ keyed }} ข้อ</p>
<form class="flex flex-wrap gap-2 mb-5 text-sm" method="get">
  <select name="tid" class="rounded-lg border px-3 py-2">
    <option value="">ทุกบท</option>
    {% for t in topics %}<option value="{{ t[0] }}" {{ 'selected' if t[0] == f_tid }}>{{ t[0] }}. {{ t[1] }}</option>{% endfor %}
  </select>
  <select name="state" class="rounded-lg border px-3 py-2">
    <option value="">ทุกสถานะ</option>
    <option value="nokey" {{ 'selected' if f_state == 'nokey' }}>ยังไม่มีเฉลย</option>
    <option value="key" {{ 'selected' if f_state == 'key' }}>มีเฉลยแล้ว</option>
    <option value="bad" {{ 'selected' if f_state == 'bad' }}>ตัวเลือกไม่ครบ 4</option>
  </select>
  <button class="px-4 py-2 rounded-lg bg-slate-800 text-white">กรอง</button>
  <a href="{{ url_for('admin_export') }}" class="ml-auto px-4 py-2 rounded-lg border hover:bg-slate-50">⬇️ ดาวน์โหลดฐานข้อมูล (JSON)</a>
</form>
<div class="space-y-4">
{% for w in rows %}
  <form method="post" action="{{ url_for('admin_word_save', wid=w.id) }}" class="rounded-2xl bg-white border {{ 'border-emerald-200' if w.answer is not none else 'border-slate-200' }} p-4">
    <div class="flex flex-wrap items-center gap-2 text-xs mb-2">
      <span class="px-2 py-0.5 rounded-full bg-slate-100">#{{ w.id }}</span>
      <span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">{{ w.ref or w.source_file }}</span>
      <span class="px-2 py-0.5 rounded-full bg-sky-100 text-sky-700">แท็กใน Word: {{ w.tag }}</span>
      <label class="ml-auto">หัวข้อย่อย:
        <select name="sid" class="border rounded px-2 py-1">
          <option value="">— หัวข้อใหญ่ {{ w.tid }} —</option>
          {% for s in subs if s.tid == w.tid %}<option value="{{ s.sid }}" {{ 'selected' if s.sid == w.sid }}>{{ s.sid }} {{ s.title }}</option>{% endfor %}
        </select></label>
    </div>
    <div class="text-base leading-relaxed space-y-1">{{ w.html|safe }}</div>
    <div class="grid sm:grid-cols-2 gap-2 mt-3">
    {% for c in w.choice_list %}
      <label class="flex items-start gap-2 border rounded-lg px-3 py-2 cursor-pointer hover:bg-indigo-50">
        <input type="radio" name="answer" value="{{ loop.index0 }}" {{ 'checked' if w.answer == loop.index0 }} class="mt-1">
        <span><b>{{ loop.index }}.</b> {{ c }}</span></label>
    {% endfor %}
    </div>
    {% if w.choice_list|length != 4 %}<p class="text-sm text-red-600 mt-2">⚠️ อ่านตัวเลือกจาก Word ได้ {{ w.choice_list|length }} ตัว — ข้อนี้จะยังไม่ถูกนำไปใช้ในแบบฝึกหัด</p>{% endif %}
    <details class="mt-2 text-sm"><summary class="cursor-pointer text-slate-500">✏️ แก้ไขตัวเลือก (บรรทัดละ 1 ตัวเลือก)</summary>
      <textarea name="choices" rows="4" class="mt-2 w-full border rounded-lg px-3 py-2">{{ w.choice_list|join('
') }}</textarea></details>
    <textarea name="explanation" rows="3" placeholder="วิธีคิด บรรทัดละ 1 ขั้น (สำหรับเด็ก ป.5)" class="mt-3 w-full border rounded-lg px-3 py-2 text-sm">{{ w.explanation or '' }}</textarea>
    <div class="mt-2 flex gap-2">
      <button class="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm">บันทึก</button>
      <button name="clear" value="1" class="px-4 py-2 rounded-lg border text-sm">ล้างเฉลย</button>
    </div>
  </form>
{% endfor %}
</div>
"""


def page(title, tpl, **ctx):
    me = current_user()
    body = render_template_string(tpl, me=me, **ctx)
    return render_template_string(BASE, title=title, body=body, me=me, flashes=get_flashed_messages(with_categories=True))


def topic_obj(tid, best=None):
    tid_, name, icon, grad = TOPIC_MAP[tid]
    ss = subs_of(tid)
    pct = 0
    if best:
        pct = round(100 * sum(1 for s in ss if s["sid"] in best) / len(ss))
    return {"tid": tid_, "name": name, "icon": icon, "grad": grad, "subs": ss, "pct": pct}


def word_counts():
    with engine.connect() as c:
        rows = c.execute(select(wq_t.c.sid, wq_t.c.tid, wq_t.c.answer, wq_t.c.choices)).all()
    by_sid, by_tid = {}, {}
    for sid, tid, ans, ch in rows:
        ok = len(json.loads(ch or "[]")) == 4
        if sid and ok:
            by_sid[sid] = by_sid.get(sid, 0) + 1
        t = by_tid.setdefault(tid, [0, 0])
        if ok:
            t[0] += 1
            t[1] += 1 if ans is not None else 0
    return by_sid, by_tid, len(rows), sum(1 for r in rows if r[2] is not None)


# ===========================================================================
# Routes
# ===========================================================================
@app.route("/login")
def login():
    if current_user():
        return redirect(_safe_next(request.args.get("next")))
    return page("เข้าสู่ระบบ", LOGIN, google=oauth is not None, dev=DEV_LOGIN and _is_local(),
                next=request.args.get("next", ""))


@app.route("/login/google")
def login_google():
    if oauth is None:
        abort(404)
    session["next"] = _safe_next(request.args.get("next"))
    return oauth.google.authorize_redirect(url_for("auth_callback", _external=True))


@app.route("/auth/callback")
def auth_callback():
    if oauth is None:
        abort(404)
    try:
        token = oauth.google.authorize_access_token()
    except Exception:
        flash("เข้าสู่ระบบด้วย Google ไม่สำเร็จ ลองใหม่อีกครั้ง", "error")
        return redirect(url_for("login"))
    info = token.get("userinfo") or {}
    if not info.get("sub") or not info.get("email_verified", True):
        flash("บัญชี Google นี้ยังไม่ได้ยืนยันอีเมล", "error")
        return redirect(url_for("login"))
    nxt = session.get("next")
    _upsert_user(info["sub"], info.get("email"), info.get("name"), info.get("picture"))
    return redirect(_safe_next(nxt))


@app.route("/login/dev", methods=["POST"])
def login_dev():
    if not (DEV_LOGIN and _is_local()):
        abort(403)
    name = (request.form.get("name") or "").strip()[:50] or "ผู้เรียน"
    _upsert_user("dev:" + name, None, name, None)
    return redirect(_safe_next(request.form.get("next")))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/")
def index():
    me = current_user()
    best = best_by_sub(me["id"])[0] if me else {}
    _s, _t, nword, _k = word_counts()
    topics = [topic_obj(t[0], best) for t in TOPICS]
    return page("บทเรียน", INDEX, topics=topics, nsubs=len(SUBS), nword=nword, done=len(best), set_size=SET_SIZE)


@app.route("/topic/<tid>")
def topic(tid):
    if tid not in TOPIC_MAP:
        abort(404)
    me = current_user()
    best = best_by_sub(me["id"])[0] if me else {}
    t = topic_obj(tid, best)
    by_sid, by_tid, _n, _k = word_counts()
    main_only = sum(1 for w in _word_rows(tid=tid) if not w["sid"])
    return page(t["name"], TOPIC, t=t, subs=t["subs"], word_main=main_only, wcount=by_sid, best=best,
                nword_topic=by_tid.get(tid, [0, 0])[0])


@app.route("/practice/<sid>")
@login_required
def practice(sid):
    if sid not in SUBS:
        abort(404)
    seed = request.args.get("seed", 0, type=int)
    s = SUBS[sid]
    t = topic_obj(s["tid"])
    order = ordered_subs()
    idx = [x["sid"] for x in order].index(sid)
    prev_url = url_for("practice", sid=order[idx - 1]["sid"]) if idx > 0 else None
    next_url = url_for("practice", sid=order[idx + 1]["sid"]) if idx + 1 < len(order) else None
    head = f"บทที่ {s['tid']} · อื่นๆ (ข้อสอบจริง)" if s["other"] else f"{sid} {s['title']}"
    return page(head, QUIZ, qs=build_set(sid, seed), seed=seed, heading=head,
                crumb=f"บทที่ {t['tid']} · {t['name']} · {SET_SIZE} ข้อ", note=s["note"], show_sid=False,
                back_url=url_for("topic", tid=t["tid"]), back_label=f"กลับบทที่ {t['tid']}",
                std_url=url_for("practice", sid=sid), new_url=url_for("practice", sid=sid, seed=random.randint(1, 999999)),
                prev_url=prev_url, next_url=next_url,
                submit={"kind": "practice", "sid": sid, "tid": s["tid"], "seed": seed, "n": SET_SIZE})


@app.route("/exam")
@login_required
def exam():
    seed = request.args.get("seed", 0, type=int) or random.randint(1, 999999)
    n = min(max(request.args.get("n", 20, type=int), 5), 50)
    return page("ข้อสอบรวม", QUIZ, qs=build_exam(seed, n), seed=seed, heading=f"📝 ข้อสอบรวม {n} ข้อ (สุ่มจากทุกบท)",
                crumb="ข้อสอบจำลอง", note="", show_sid=True, back_url=url_for("index"), back_label="กลับหน้าบทเรียน",
                std_url=url_for("exam", seed=seed, n=n), new_url=url_for("exam", seed=random.randint(1, 999999), n=n),
                prev_url=None, next_url=None, submit={"kind": "exam", "sid": None, "tid": None, "seed": seed, "n": n})


@app.route("/word")
def word_index():
    by_sid, by_tid, total, keyed = word_counts()
    topics = [{"tid": t[0], "name": t[1], "icon": t[2], "n": by_tid.get(t[0], [0, 0])[0], "k": by_tid.get(t[0], [0, 0])[1]}
              for t in TOPICS]
    return page("ข้อสอบจริง", WORD_INDEX, topics=topics, total=total, keyed=keyed)


@app.route("/word/<tid>")
@login_required
def word_practice(tid):
    if tid not in TOPIC_MAP:
        abort(404)
    seed = request.args.get("seed", 0, type=int)
    t = topic_obj(tid)
    return page(f"ข้อสอบจริง บท {tid}", QUIZ, qs=build_word_set(tid, seed), seed=seed,
                heading=f"📄 ข้อสอบจริง บทที่ {tid}: {t['name']}", crumb="ข้อสอบจากไฟล์ Word (สุ่มชุดละไม่เกิน 10 ข้อ)",
                note="", show_sid=True, back_url=url_for("word_index"), back_label="กลับรายการข้อสอบจริง",
                std_url=url_for("word_practice", tid=tid), new_url=url_for("word_practice", tid=tid, seed=random.randint(1, 999999)),
                prev_url=None, next_url=None, submit={"kind": "word", "sid": None, "tid": tid, "seed": seed, "n": SET_SIZE})


@app.route("/word-image/<int:iid>")
def word_image(iid):
    with engine.connect() as c:
        row = c.execute(select(wimg_t.c.mime, wimg_t.c.data).where(wimg_t.c.id == iid)).first()
    if not row:
        abort(404)
    return Response(row.data, mimetype=row.mime, headers={"Cache-Control": "public, max-age=86400"})


@app.route("/api/submit", methods=["POST"])
@login_required
def api_submit():
    d = request.get_json(silent=True) or {}
    kind = d.get("kind")
    sid, tid = d.get("sid"), d.get("tid")
    try:
        seed, n = int(d.get("seed", 0)), int(d.get("n", SET_SIZE))
    except (TypeError, ValueError):
        abort(400)
    n = min(max(n, 1), 50)
    qs = rebuild(kind, sid, tid, seed, n)
    answers = d.get("answers") or []
    detail, score, total = [], 0, 0
    for k, q in enumerate(qs):
        chosen = answers[k] if k < len(answers) and isinstance(answers[k], int) else None
        if q["answer"] < 0:
            detail.append({"sid": q.get("sid"), "word_id": q.get("word_id"), "chosen": chosen, "ok": None})
            continue
        ok = chosen == q["answer"]
        total += 1
        score += ok
        detail.append({"sid": q.get("sid") if q.get("sid") in SUBS else None, "word_id": q.get("word_id"),
                       "chosen": chosen, "answer": q["answer"], "ok": ok})
    if total == 0:
        return jsonify({"saved": False, "score": 0, "total": 0})
    with engine.begin() as c:
        c.execute(insert(attempts_t).values(user_id=current_user()["id"], kind=kind, sid=sid if kind == "practice" else None,
                                            tid=tid, seed=seed, score=score, total=total, created_at=now_utc(),
                                            detail=json.dumps(detail, ensure_ascii=False)))
    return jsonify({"saved": True, "score": score, "total": total})


def _activity_chart(atts):
    """แผนภูมิแท่ง: จำนวนข้อที่ทำต่อวัน (14 วัน) — ชุดข้อมูลเดียว สีเดียว มี tooltip"""
    today = th_time(now_utc()).date()
    days = [today - dt.timedelta(days=k) for k in range(13, -1, -1)]
    cnt = {d: [0, 0] for d in days}
    for a in atts:
        d = th_time(a["created_at"]).date()
        if d in cnt:
            cnt[d][0] += a["total"]
            cnt[d][1] += a["score"]
    mx = max([v[0] for v in cnt.values()] + [10])
    step = 10 if mx <= 50 else 20 if mx <= 100 else 50
    top = -(-mx // step) * step
    W, H, l, b_, t_ = 640, 220, 34, 28, 10
    bw = (W - l - 10) / len(days)
    out = []
    for k in range(0, top + 1, step):
        y = H - b_ - (H - b_ - t_) * k / top
        out.append(f'<line x1="{l}" x2="{W - 6}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{l - 6}" y="{y:.1f}" font-size="11" fill="#64748b" text-anchor="end" dominant-baseline="central">{k}</text>')
    thai_m = ["", "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
    for k, d in enumerate(days):
        x = l + k * bw
        n, ok = cnt[d]
        h = (H - b_ - t_) * n / top
        lab = f"{d.day} {thai_m[d.month]}: ทำ {n} ข้อ ถูก {ok} ข้อ"
        out.append(f'<g><title>{lab}</title><rect x="{x:.1f}" y="{t_}" width="{bw:.1f}" height="{H - b_ - t_}" fill="transparent"/>')
        if n:
            y = H - b_ - h
            r = min(4, h / 2)
            out.append(f'<path d="M{x + 4:.1f},{H - b_} V{y + r:.1f} Q{x + 4:.1f},{y:.1f} {x + 4 + r:.1f},{y:.1f} '
                       f'H{x + bw - 4 - r:.1f} Q{x + bw - 4:.1f},{y:.1f} {x + bw - 4:.1f},{y + r:.1f} V{H - b_}Z" fill="#6366f1"/>')
            out.append(f'<text x="{x + bw / 2:.1f}" y="{y - 7:.1f}" font-size="11" fill="#334155" text-anchor="middle">{n}</text>')
        out.append("</g>")
        if k % 2 == 1 or len(days) <= 7:
            out.append(f'<text x="{x + bw / 2:.1f}" y="{H - 10}" font-size="11" fill="#64748b" text-anchor="middle">{d.day}/{d.month}</text>')
    out.append(f'<line x1="{l}" x2="{W - 6}" y1="{H - b_}" y2="{H - b_}" stroke="#94a3b8" stroke-width="1"/>')
    return (f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="จำนวนข้อที่ทำต่อวัน 14 วันล่าสุด" '
            f'font-family="Sarabun, sans-serif">{"".join(out)}</svg>')


@app.route("/dashboard")
@login_required
def dashboard():
    me = current_user()
    atts = user_attempts(me["id"])
    best, seen = best_by_sub(me["id"])
    answered = sum(a["total"] for a in atts)
    correct = sum(a["score"] for a in atts)
    mastered = sum(1 for v in best.values() if v >= 80)
    days = sorted({th_time(a["created_at"]).date() for a in atts}, reverse=True)
    streak, d0 = 0, th_time(now_utc()).date()
    if days and (d0 - days[0]).days <= 1:
        cur = days[0]
        for d in days:
            if (cur - d).days <= 1:
                streak += 1
                cur = d
            else:
                break
    tiles = [("ทำแบบฝึกหัด", f"{len(atts):,}", "ครั้ง"),
             ("ตอบไปแล้ว", f"{answered:,}", "ข้อ"),
             ("ตอบถูก", f"{round(100 * correct / answered) if answered else 0}%", f"{correct:,} ข้อ"),
             ("หัวข้อที่เก่งแล้ว", f"{mastered}/{len(SUBS)}", "คะแนนดีที่สุด ≥ 80%"),
             ("เรียนต่อเนื่อง", f"{streak}", "วันติดกัน 🔥" if streak else "วัน")]
    topics = []
    for t in TOPICS:
        cells, done = [], 0
        for s in subs_of(t[0]):
            b = best.get(s["sid"])
            if b is None:
                cls, label = "bg-white text-slate-400 border-slate-200", "ยังไม่ได้ทำ"
            else:
                done += 1
                cls = ("bg-indigo-600 text-white border-indigo-600" if b >= 80 else
                       "bg-indigo-300 text-indigo-950 border-indigo-300" if b >= 50 else "bg-indigo-100 text-indigo-800 border-indigo-100")
                label = f"ดีที่สุด {b}%"
            cells.append({"sid": s["sid"], "title": s["title"], "cls": cls, "label": label})
        topics.append({"tid": t[0], "name": t[1], "icon": t[2], "cells": cells, "done": done})
    weak = sorted(([sid, round(100 * v[0] / v[1])] for sid, v in seen.items() if sid in SUBS and v[1] >= 1),
                  key=lambda x: (x[1], x[0]))[:6]
    weak = [{"sid": s, "pct": p, "title": SUBS[s]["title"], "seed": random.randint(1, 999999)} for s, p in weak if p < 100]
    recent = []
    for a in atts[:30]:
        if a["kind"] == "practice":
            title, url, kl = f"{a['sid']} {SUBS[a['sid']]['title']}" if a["sid"] in SUBS else a["sid"], \
                url_for("practice", sid=a["sid"], seed=a["seed"]), "แบบฝึกหัด"
        elif a["kind"] == "exam":
            title, url, kl = "สุ่มจากทุกบท", url_for("exam", seed=a["seed"], n=len(json.loads(a["detail"] or "[]"))), "ข้อสอบรวม"
        else:
            title, url, kl = f"บทที่ {a['tid']} {TOPIC_MAP.get(a['tid'], ('', ''))[1]}", url_for("word_practice", tid=a["tid"], seed=a["seed"]), "ข้อสอบจริง"
        recent.append({"when": th_time(a["created_at"]).strftime("%d/%m/%Y %H:%M"), "kind_label": kl, "title": title,
                       "score": a["score"], "total": a["total"], "pct": round(100 * a["score"] / a["total"]) if a["total"] else 0,
                       "url": url})
    return page("แดชบอร์ด", DASH, tiles=tiles, chart=_activity_chart(atts), topics=topics, weak=weak, recent=recent)


# ---------- ผู้ดูแล: ใส่เฉลยข้อสอบจาก Word ----------
@app.route("/admin/word")
@admin_required
def admin_word():
    f_tid, f_state = request.args.get("tid", ""), request.args.get("state", "")
    rows = _word_rows(tid=f_tid) if f_tid else _word_rows()
    out = []
    for w in rows:
        ch = json.loads(w["choices"] or "[]")
        if f_state == "nokey" and w["answer"] is not None:
            continue
        if f_state == "key" and w["answer"] is None:
            continue
        if f_state == "bad" and len(ch) == 4:
            continue
        w["choice_list"] = ch
        w["html"] = word_body_html(w["body"])
        out.append(w)
    _s, _t, total, keyed = word_counts()
    return page("จัดการข้อสอบ", ADMIN, rows=out[:60], topics=TOPICS, subs=list(SUBS.values()), f_tid=f_tid,
                f_state=f_state, total=total, keyed=keyed)


@app.route("/admin/word/<int:wid>", methods=["POST"])
@admin_required
def admin_word_save(wid):
    sid = request.form.get("sid") or None
    if sid and sid not in SUBS:
        abort(400)
    vals = {"sid": sid}
    ch = [x.strip() for x in (request.form.get("choices") or "").splitlines() if x.strip()]
    if ch:
        vals["choices"] = json.dumps(ch[:4], ensure_ascii=False)
    if request.form.get("clear"):
        vals.update(answer=None, explanation=None)
    else:
        a = request.form.get("answer")
        vals["answer"] = int(a) if a in ("0", "1", "2", "3") else None
        vals["explanation"] = (request.form.get("explanation") or "").strip() or None
    with engine.begin() as c:
        c.execute(update(wq_t).where(wq_t.c.id == wid).values(**vals))
    flash(f"บันทึกข้อ #{wid} แล้ว")
    return redirect(request.referrer or url_for("admin_word"))


def export_db():
    data = {"format": "kidmath-v1", "exported_at": now_utc().isoformat(), "tables": {}}
    with engine.connect() as c:
        for t in TABLES:
            rows = []
            for r in c.execute(select(t)).mappings():
                r = dict(r)
                for k, v in r.items():
                    if isinstance(v, (bytes, bytearray, memoryview)):
                        r[k] = {"b64": base64.b64encode(bytes(v)).decode()}
                    elif isinstance(v, dt.datetime):
                        r[k] = {"dt": v.isoformat()}
                rows.append(r)
            data["tables"][t.name] = rows
    return data


def import_db(data):
    with engine.begin() as c:
        for t in reversed(TABLES):
            c.execute(delete(t))
        for t in TABLES:
            rows = []
            for r in data["tables"].get(t.name, []):
                for k, v in list(r.items()):
                    if isinstance(v, dict) and "b64" in v:
                        r[k] = base64.b64decode(v["b64"])
                    elif isinstance(v, dict) and "dt" in v:
                        r[k] = dt.datetime.fromisoformat(v["dt"])
                rows.append(r)
            if rows:
                c.execute(insert(t), rows)
        if engine.dialect.name == "postgresql":
            for t in TABLES:
                c.exec_driver_sql(f"SELECT setval(pg_get_serial_sequence('{t.name}', 'id'), "
                                  f"COALESCE((SELECT MAX(id) FROM {t.name}), 1))")


@app.route("/admin/export")
@admin_required
def admin_export():
    body = json.dumps(export_db(), ensure_ascii=False)
    return Response(body, mimetype="application/json",
                    headers={"Content-Disposition": f"attachment; filename=kidmath-{now_utc():%Y%m%d}.json"})


@app.route("/api/questions/<sid>")
@login_required
def api_questions(sid):
    if sid not in SUBS:
        abort(404)
    return jsonify(build_set(sid, request.args.get("seed", 0, type=int)))


@app.route("/api/structure")
def api_structure():
    return jsonify([{"tid": t[0], "name": t[1], "subs": [{"sid": s["sid"], "title": s["title"], "added": s["added"]}
                                                          for s in subs_of(t[0])]} for t in TOPICS])


HELP = """คำสั่งที่ใช้ได้:
  python app.py                          เปิดระบบ (http://127.0.0.1:5000)
  python app.py import-word ไฟล์.docx …   นำเข้าข้อสอบจาก Word (นำเข้าซ้ำได้ เฉลยที่ใส่ไว้ยังอยู่)
  python app.py export-db backup.json    ส่งออกฐานข้อมูลทั้งหมดเป็น JSON
  python app.py import-db backup.json    นำ JSON เข้าฐานข้อมูลปลายทาง (ตั้ง DATABASE_URL ก่อน) — ข้อมูลเดิมในปลายทางจะถูกแทนที่
"""

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        app.run(debug=os.environ.get("FLASK_DEBUG", "1") == "1", host=os.environ.get("HOST", "127.0.0.1"),
                port=int(os.environ.get("PORT", 5000)))
    elif cmd == "import-word" and len(sys.argv) > 2:
        print("รวม", import_word(sys.argv[2:]), "ข้อ")
    elif cmd == "export-db" and len(sys.argv) == 3:
        with open(sys.argv[2], "w", encoding="utf8") as fh:
            json.dump(export_db(), fh, ensure_ascii=False)
        print("ส่งออกแล้ว:", sys.argv[2])
    elif cmd == "import-db" and len(sys.argv) == 3:
        import_db(json.load(open(sys.argv[2], encoding="utf8")))
        print("นำเข้าแล้ว →", engine.url.render_as_string(hide_password=True))
    else:
        print(HELP)
