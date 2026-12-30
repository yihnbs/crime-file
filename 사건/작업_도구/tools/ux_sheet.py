import sys
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = sys.argv[4:]
ims = [Image.open(f).convert('RGB') for f in fs]; ims = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in ims]
h = max(i.height for i in ims) + 14; rows = -(-len(ims) // cols); s = Image.new('RGB', (cols * (w + 4), rows * h), '#444'); d = ImageDraw.Draw(s)
for k, i in enumerate(ims): x, y = k % cols * (w + 4), k // cols * h; s.paste(i, (x, y + 12)); d.text((x + 2, y), fs[k].split('/')[-1], fill='white')
s.save(out)
