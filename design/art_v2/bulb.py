"""agent 가 붙은 인물의 머리 위 전구. 세 칸: 은은하게, 밝게, 반짝(생각 중). 사용: python3 bulb.py <저장할 png>"""
import sys
from PIL import Image
W, H = 21, 23
ART = """
..kkkkk..
.kgGGGgk.
kgGWWGGgk
kGWWGGGgk
kGWGGGGgk
kGGGyGGgk
kgGyGyGgk
.kgGyGgk.
..kgygk..
..kmMmk..
..kdmdk..
...kkk...
""".strip().split("\n")
C = {"k": (10, 32, 24), "g": (38, 160, 84), "G": (74, 226, 120), "W": (222, 255, 226), "y": (190, 255, 150), "m": (120, 132, 140), "M": (176, 188, 194), "d": (76, 86, 96)}
sheet = Image.new("RGBA", (W * 3, H))
for f, (glow, boost) in enumerate(((0.55, 0), (0.85, 18), (1.25, 44))):
    im = Image.new("RGBA", (W, H)); cx, cy = 10, 10
    for y in range(H):
        for x in range(W):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5      # 빛무리도 도트로: 세 단계로 끊는다
            a = 0.34 if d < 6.6 else 0.2 if d < 8.4 else 0.09 if d < 10.3 else 0
            if a: im.putpixel((x, y), (92, 255, 140, int(255 * a * glow)))
    for y, row in enumerate(ART):
        for x, c in enumerate(row):
            if c in C:
                r, g, b = C[c]; k = boost if c in "gGyW" else 0
                im.putpixel((x + 6, y + 5), (min(255, r + k), min(255, g + k), min(255, b + k), 255))
    sheet.paste(im, (f * W, 0))
sheet.save(sys.argv[1])
