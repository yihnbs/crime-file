import json, sys
from PIL import Image, ImageDraw
A = sys.argv[1] + '/'; o = Image.open(A + 'sky.png').convert('RGBA'); o.alpha_composite(Image.open(A + 'clouds.png').crop((0, 0, 640, 150)), (0, 18))
J = json.load(open(A + 'title.json')); G = ['#5d78bd', '#8ea8e2', '#c9d8f7']; L = {'mid0': 0, 'mid1': 1, 'tower': 2}
for n in ('far', 'mid0', 'mid1', 'tower', 'near'):
    o.alpha_composite(Image.open(A + n + '.png')); d = ImageDraw.Draw(o)
    if n in L:
        for q in J['lights']:
            if q[0] == L[n]: d.rectangle((q[1], q[2], q[1] + q[3] - 1, q[2] + q[4] - 1), fill=G[q[5]])
r = J['room']; d = ImageDraw.Draw(o); d.rectangle((r[0], r[1], r[0] + r[2] - 1, r[1] + r[3] - 1), fill='#ffc06a')
ImageDraw.Draw(o).rectangle((0,158,437,158), fill='#ff4d55'); o.convert('RGB').resize((1280, 720), 0).save(sys.argv[2])
