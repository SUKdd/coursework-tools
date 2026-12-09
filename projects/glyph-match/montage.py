import sys, os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw

def components(path, thresh=128):
    a = np.array(Image.open(path).convert('L'))
    h, w = a.shape
    ink = a < thresh
    label = np.zeros((h, w), dtype=int)
    cur = 0
    for r in range(h):
        for c in range(w):
            if ink[r, c] and label[r, c] == 0:
                cur += 1
                label[r, c] = cur
                q = deque([(r, c)])
                while q:
                    rr, cc = q.popleft()
                    for dr in (-1, 0, 1):
                        for dc in (-1, 0, 1):
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = rr + dr, cc + dc
                            if 0 <= nr < h and 0 <= nc < w and ink[nr, nc] and label[nr, nc] == 0:
                                label[nr, nc] = cur
                                q.append((nr, nc))
    comps = []
    for i in range(1, cur + 1):
        ys, xs = np.where(label == i)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        comps.append((x0, y0, x1, y1, i))
    comps.sort(key=lambda t: (t[0], t[1]))
    return a, label, comps, h, w

def is_border(x0, y0, x1, y1, h, w):
    return (x1 - x0 + 1) >= w - 4 and (y1 - y0 + 1) >= h - 4

def comp_mask(label, y0, x0, y1, x1, i):
    return (label[y0:y1+1, x0:x1+1] == i)

def render_comp(label, y0, x0, y1, x1, i, scale, pad=2):
    m = comp_mask(label, y0, x0, y1, x1, i)
    H, W = m.shape
    c = np.zeros((H + 2*pad, W + 2*pad), dtype=np.uint8)
    c[pad:pad+H, pad:pad+W] = m.astype(np.uint8) * 255
    img = Image.fromarray(c, 'L')
    return img.resize((c.shape[1]*scale, c.shape[0]*scale), Image.NEAREST)

def montage_crops(label1, comps1, h1, w1, scale, outpath, label2=None, comps2=None, h2=0, w2=0):
    # Row 1: Q1 all comps (non-border) in x order; Row 2: Q2 all comps
    comps = [(c, 1) for c in comps1 if not is_border(c[0], c[1], c[2], c[3], h1, w1)]
    if label2 is not None and comps2 is not None:
        comps += [(c, 2) for c in comps2 if not is_border(c[0], c[1], c[2], c[3], h2, w2)]
    imgs = []
    for (x0, y0, x1, y1, i), src in comps:
        lab = label1 if src == 1 else label2
        imgs.append((i, src, render_comp(lab, y0, x0, y1, x1, i, scale)))
    padx = 12
    cell_h = max(im.width for _, _, im in imgs)
    total_w = sum(im.width for _, _, im in imgs) + padx * (len(imgs) + 1)
    total_h = cell_h + 40
    canvas = Image.new('L', (total_w, total_h), 255)
    d = ImageDraw.Draw(canvas)
    x = padx
    for i, src, im in imgs:
        canvas.paste(im, (x, 16))
        d.text((x, 2), 'Q%d c%d' % (src, i), fill=0)
        x += im.width + padx
    canvas.save(outpath)
    print('saved', outpath, canvas.size)

a1, lab1, comps1, h1, w1 = components(sys.argv[1])
a2, lab2, comps2, h2, w2 = components(sys.argv[2])
out = sys.argv[3]
os.makedirs(out, exist_ok=True)

# Full-image scale-ups
for path, tag, ax in ((sys.argv[1], 'q1full', a1), (sys.argv[2], 'q2full', a2)):
    im = Image.fromarray(ax).resize((ax.shape[1]*3, ax.shape[0]*3), Image.NEAREST)
    im.save(os.path.join(out, tag + 'x3.png'))

# Left-four region + right region of Q1 at 3x
im = Image.fromarray(a1)
im.crop((0, 180, 310, 360)).resize((930, 540), Image.NEAREST).save(os.path.join(out, 'q1left_x3.png'))
im.crop((320, 0, 890, 320)).resize((1710, 960), Image.NEAREST).save(os.path.join(out, 'q1right_x3.png'))

# Per-component big renders for Q1 left four
for (x0, y0, x1, y1, i) in comps1:
    if is_border(x0, y0, x1, y1, h1, w1):
        continue
    if x0 < 320:  # left region
        render_comp(lab1, y0, x0, y1, x1, i, 4).save(os.path.join(out, 'q1c%02d_x4.png' % i))

montage_crops(lab1, comps1, h1, w1, 2, os.path.join(out, 'montage_q1.png'))
montage_crops(lab1, comps1, h1, w1, 2, os.path.join(out, 'montage_all.png'), lab2, comps2, h2, w2)