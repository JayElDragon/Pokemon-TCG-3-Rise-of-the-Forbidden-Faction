import sys, glob, os
from PIL import Image
from collections import Counter
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
EXTRA = {}   # file -> extra boxes (x0,y0) of sprites with no visible face
SKIP = {}
def vote(px, W, H, x, y, box):
    c = Counter()
    for P in (16, 32, 48):
        for dx, dy in ((P,0),(-P,0),(0,P),(0,-P)):
            X, Y = x+dx, y+dy
            if 0 <= X < W and 0 <= Y < H and not (box[0] <= X < box[2] and box[1] <= Y < box[3]):
                c[px[X, Y]] += 1
    return c.most_common(1)[0][0] if c else px[x, y]
for f in sorted(glob.glob(os.path.join(SRC, "*.png"))):
    name = os.path.basename(f)[:-4]
    im = Image.open(f).convert("RGB"); px = im.load(); W, H = im.size
    pts = [(x, y) for y in range(H) for x in range(W) if px[x, y] == (240, 216, 192)]
    cl = []
    for p in pts:
        for c in cl:
            if abs(c[0]-p[0]) < 12 and abs(c[1]-p[1]) < 12: c[2].append(p); break
        else: cl.append([p[0], p[1], [p]])
    boxes = []
    for c in cl:
        if len(c[2]) < 6: continue
        xs = [q[0] for q in c[2]]; ys = [q[1] for q in c[2]]
        cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
        boxes.append((round((cx-8)/8)*8, round((cy-9)/8)*8))
    boxes += EXTRA.get(name, [])
    boxes = [b for b in boxes if b not in SKIP.get(name, [])]
    src = im.copy(); sp = src.load()
    for (x0, y0) in boxes:
        box = (x0, y0, x0+16, y0+16)
        for y in range(y0, y0+16):
            for x in range(x0, x0+16):
                if 0 <= x < W and 0 <= y < H:
                    px[x, y] = vote(sp, W, H, x, y, box)
    print(name, boxes)
    im.save(os.path.join(OUT, name + ".png"))
