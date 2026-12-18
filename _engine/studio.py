"""Shared tools for every video in insta content.

Each video script imports this file. It covers what all the
videos have in common: drawing with characters, a small 3D
paper renderer, glow, the scrolling code panel and the export.
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from numba import njit
from PIL import Image, ImageDraw, ImageFont, features
from pygments import lex
from pygments.lexers import get_lexer_for_filename
from pygments.token import Token

FONTS = Path(__file__).parent / "fonts"
W, H, FPS = 1080, 1920, 30
VIEW_H = 1200                      # the visual lives up here
CODE_TOP, CODE_H = 1250, 560       # the code window


def ease(t, a, b):
    t = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- drawing with characters ----------
class Glyphs:
    """The view as a grid of cells, one character per cell."""

    def __init__(self, chars, cw=8, ch=11, size=13):
        self.cw, self.ch = cw, ch
        self.cols, self.rows = W // cw, VIEW_H // ch
        self.lookup = {c: i for i, c in enumerate(chars)}
        font = ImageFont.truetype(FONTS / "JetBrainsMono-Bold.ttf", size)
        atlas = []
        for c in chars:
            img = Image.new("L", (cw, ch))
            ImageDraw.Draw(img).text((cw / 2, ch / 2), c, 255, font,
                                     anchor="mm")
            atlas.append(np.asarray(img, np.float32) / 255)
        self.atlas = np.stack(atlas)

    def ids(self, chars):
        return np.array([self.lookup[c] for c in chars])

    def ramp(self, level, chars):
        """Pick a character from `chars` by brightness 0..1."""
        k = (np.clip(level, 0, 0.999) * len(chars)).astype(int)
        return self.ids(chars)[k]

    def render(self, idx, color):
        tiles = self.atlas[idx][..., None] * color[:, :, None, None]
        img = tiles.transpose(0, 2, 1, 3, 4).reshape(
            self.rows * self.ch, self.cols * self.cw, 3)
        out = np.zeros((VIEW_H, W, 3), np.uint8)
        out[:img.shape[0], :img.shape[1]] = np.clip(img * 255, 0, 255)
        return out


def text_cells(text, font_file, width_px, g):
    """Where a word lands on the character grid."""
    font = ImageFont.truetype(FONTS / font_file, 300)
    rtl = "rtl" if features.check("raqm") and not text.isascii() else None
    box = font.getbbox(text, direction=rtl)
    img = Image.new("L", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(img).text((-box[0], -box[1]), text, 255, font,
                             direction=rtl)
    h_px = width_px * img.height / img.width
    size = (round(width_px / g.cw), round(h_px / g.ch))
    return np.asarray(img.resize(size, Image.BOX)) > 70


def glow(img, amount=0.6, sigma=8):
    small = cv2.resize(img, None, fx=0.25, fy=0.25,
                       interpolation=cv2.INTER_AREA)
    halo = cv2.GaussianBlur(small, (0, 0), sigma)
    halo = cv2.resize(halo, (img.shape[1], img.shape[0]))
    return cv2.addWeighted(img, 1.0, halo, amount, 0)


# ---------- a tiny 3D renderer for paper ----------
@njit(fastmath=True, cache=True)
def paint_mesh(img, zbuf, S, N, UV, tex, keep, light, paper):
    """Front of the sheet shows `tex`, the back is plain paper."""
    h, w = zbuf.shape
    th, tw = tex.shape[:2]
    n, m = S.shape[:2]
    for i in range(n - 1):
        for j in range(m - 1):
            if not keep[i, j]:
                continue
            for k in range(2):
                a = (i, j)
                b = (i + 1, j) if k == 0 else (i + 1, j + 1)
                c = (i + 1, j + 1) if k == 0 else (i, j + 1)
                ax, ay, az = S[a]
                bx, by, bz = S[b]
                cx, cy, cz = S[c]
                area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                if abs(area) < 1e-6:
                    continue
                front = area < 0
                x0 = max(int(min(ax, bx, cx)), 0)
                x1 = min(int(max(ax, bx, cx)) + 1, w - 1)
                y0 = max(int(min(ay, by, cy)), 0)
                y1 = min(int(max(ay, by, cy)) + 1, h - 1)
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        wb = ((x - ax) * (cy - ay)
                              - (cx - ax) * (y - ay)) / area
                        wc = ((bx - ax) * (y - ay)
                              - (x - ax) * (by - ay)) / area
                        wa = 1 - wb - wc
                        if wa < -1e-4 or wb < -1e-4 or wc < -1e-4:
                            continue
                        z = wa * az + wb * bz + wc * cz
                        if z <= zbuf[y, x]:
                            continue
                        zbuf[y, x] = z
                        u = wa * UV[a][0] + wb * UV[b][0] + wc * UV[c][0]
                        v = wa * UV[a][1] + wb * UV[b][1] + wc * UV[c][1]
                        tx = min(max(int(u * tw), 0), tw - 1)
                        ty = min(max(int(v * th), 0), th - 1)
                        nx = wa * N[a][0] + wb * N[b][0] + wc * N[c][0]
                        ny = wa * N[a][1] + wb * N[b][1] + wc * N[c][1]
                        nz = wa * N[a][2] + wb * N[b][2] + wc * N[c][2]
                        lit = abs(nx * light[0] + ny * light[1]
                                  + nz * light[2])
                        shade = 0.28 + 0.66 * lit
                        shine = 0.10 * lit ** 24
                        for q in range(3):
                            if front:
                                col = tex[ty, tx, q]
                            else:
                                ink = 1 - tex[ty, tx, 1] / paper[1]
                                col = paper[q] * (1 - 0.08 * ink)
                            img[y, x, q] = min(
                                (col * shade + shine) * 255, 255)


def normals(P):
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)


# ---------- the code panel ----------
COLORS = {
    Token.Keyword: (255, 121, 148), Token.Comment: (112, 120, 138),
    Token.Literal.String: (166, 218, 149),
    Token.Literal.Number: (245, 190, 120),
    Token.Name.Function: (130, 190, 255),
    Token.Name.Decorator: (130, 190, 255),
    Token.Name.Class: (130, 190, 255),
    Token.Operator: (150, 205, 225),
}
LINE = 37


def code_lines(script, first, count, size=24, colors=None,
               bg=(0, 0, 0), dim=(70, 76, 92), width=W,
               plain=(222, 226, 235)):
    """Draw `count` lines of a script, syntax-highlighted."""
    lines = Path(script).read_text("utf-8").split("\n")
    start = next(i for i, s in enumerate(lines) if s.startswith(first))
    lines = lines[start:start + count]
    font = ImageFont.truetype(FONTS / "JetBrainsMono-Regular.ttf", size)
    arabic = ImageFont.truetype(FONTS / "Cairo-ExtraBold.ttf", size - 2)
    adv, step = font.getlength("0"), round(size * 1.54)
    img = Image.new("RGB", (width, step * (len(lines) + 1)), bg)
    pen = ImageDraw.Draw(img)
    for i in range(len(lines)):
        pen.text((44, i * step), f"{start + i + 1:>3}", dim, font)
    row = col = 0
    lexer = get_lexer_for_filename(str(script), stripnl=False)
    for kind, text in lex("\n".join(lines), lexer):
        color = next((c for k, c in (colors or COLORS).items()
                      if kind in k), plain)
        for part in text.splitlines(keepends=True):
            body = part.rstrip("\n")
            x = 112 + col * adv
            if body.isascii():
                pen.text((x, row * step), body, color, font)
            else:                  # Arabic needs its own font
                pen.text((x, row * step - 3), body, color, arabic,
                         direction="rtl" if features.check("raqm")
                         else None)
            col += len(body)
            if part.endswith("\n"):
                row, col = row + 1, 0
    return np.asarray(img)


class CodePanel:
    def __init__(self, script, first, seconds):
        self.code = code_lines(script, first, 112)
        self.seconds = seconds
        fade = np.ones(CODE_H)
        fade[:50] = np.linspace(0, 1, 50)
        fade[-170:] = np.linspace(1, 0, 170)
        self.fade = fade[:, None, None]
        title = Image.new("RGB", (W, 40))
        bold = ImageFont.truetype(FONTS / "JetBrainsMono-Bold.ttf", 25)
        ImageDraw.Draw(title).text((44, 2), Path(script).name,
                                   (255, 121, 148), bold)
        self.title = np.asarray(title)

    def draw(self, page, t):
        page[VIEW_H:VIEW_H + 40] = self.title
        y = t / self.seconds * (len(self.code) - CODE_H - 2)
        shift = np.float32([[1, 0, 0], [0, 1, -(y % 1)]])
        crop = self.code[int(y):int(y) + CODE_H + 1]
        crop = cv2.warpAffine(crop, shift, (W, CODE_H + 1))[:CODE_H]
        page[CODE_TOP:CODE_TOP + CODE_H] = (crop * self.fade).astype(
            np.uint8)


# ---------- export ----------
def run(frame, seconds, script, first="# ----------"):
    """python x.py -> MP4.  python x.py 3 8 -> stills at 3 s and 8 s."""
    script = Path(script)
    panel = CodePanel(script, first, seconds)
    floor = np.clip((VIEW_H - np.arange(VIEW_H)) / 130, 0, 1)
    floor = floor[:, None, None]

    def page(t):
        p = np.zeros((H, W, 3), np.uint8)
        p[:VIEW_H] = (frame(t) * floor).astype(np.uint8)
        panel.draw(p, t)
        return p

    stills = [float(a) for a in sys.argv[1:]]
    if stills:
        for t in stills:
            Image.fromarray(page(t)).save(
                script.parent / f"still_{t:g}.png")
        return
    out = script.parent / "export" / (script.stem + ".mp4")
    out.parent.mkdir(exist_ok=True)
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset",
         "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         str(out)], stdin=subprocess.PIPE)
    for i in range(int(FPS * seconds)):
        ffmpeg.stdin.write(page(i / FPS).tobytes())
    ffmpeg.stdin.close()
    ffmpeg.wait()
    print("saved", out)
