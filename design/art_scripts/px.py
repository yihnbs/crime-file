"""Tiny pixel-art toolkit: shape masks, auto-shading, selective outlines."""
import numpy as np
from PIL import Image, ImageDraw


def hx(c):
    c = c.lstrip('#')
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)

    # ---------- masks ----------
    def _m(self):
        return Image.new('L', (self.w, self.h), 0)

    def ell(self, x0, y0, x1, y1):
        im = self._m(); ImageDraw.Draw(im).ellipse([x0, y0, x1, y1], fill=255)
        return np.array(im) > 0

    def rect(self, x0, y0, x1, y1):
        m = np.zeros((self.h, self.w), bool)
        m[max(0, y0):min(self.h, y1 + 1), max(0, x0):min(self.w, x1 + 1)] = True
        return m

    def poly(self, pts):
        im = self._m(); ImageDraw.Draw(im).polygon(pts, fill=255)
        return np.array(im) > 0

    # ---------- painting ----------
    def fill(self, m, c):
        self.a[m] = hx(c)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = hx(c)

    def pxs(self, pts, c):
        for x, y in pts:
            self.px(x, y, c)

    def shaded(self, m, base, light=None, shade=None, shade_w=1, light_w=1):
        """Fill mask; shade bottom/right edges, light top/left edges (light from top-left)."""
        self.fill(m, base)
        if shade:
            s = np.zeros_like(m)
            for k in range(1, shade_w + 1):
                right = np.zeros_like(m); right[:, :-k] = ~m[:, k:]; right[:, -k:] = True
                down = np.zeros_like(m); down[:-k, :] = ~m[k:, :]; down[-k:, :] = True
                s |= m & (right | down)
            self.fill(s, shade)
        if light:
            l = np.zeros_like(m)
            for k in range(1, light_w + 1):
                left = np.zeros_like(m); left[:, k:] = ~m[:, :-k]; left[:, :k] = True
                up = np.zeros_like(m); up[k:, :] = ~m[:-k, :]; up[:k, :] = True
                l |= m & (left | up)
            if shade:
                l &= ~s
            self.fill(l, light)

    def outline(self, c='#1e1621'):
        alpha = self.a[:, :, 3] > 0
        o = np.zeros_like(alpha)
        o[1:, :] |= alpha[:-1, :]; o[:-1, :] |= alpha[1:, :]
        o[:, 1:] |= alpha[:, :-1]; o[:, :-1] |= alpha[:, 1:]
        o &= ~alpha
        self.a[o] = hx(c)

    def save(self, path, scale=1):
        im = Image.fromarray(self.a, 'RGBA')
        if scale != 1:
            im = im.resize((self.w * scale, self.h * scale), Image.NEAREST)
        im.save(path)
        return im
