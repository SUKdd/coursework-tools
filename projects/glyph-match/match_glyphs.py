import sys, os
from collections import deque
import numpy as np
from PIL import Image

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

def crop_component_png(a, label, x0, y0, x1, y1, i, pad=2, scale=1, outpath=None):
    # ink bits for this component only
    sub = (label[y0:y1+1, x0:x1+1] == i)
    H, W = sub.shape
    canvas = np.zeros((H + 2*pad, W + 2*pad), dtype=np.uint8)
    canvas[pad:pad+H, pad:pad+W] = sub.astype(np.uint8) * 255
    img = Image.fromarray(canvas, 'L')
    if scale != 1:
        img = img.resize((canvas.shape[1]*scale, canvas.shape[0]*scale), Image.NEAREST)
    if outpath:
        img.save(outpath)
    return canvas  # 0/255

def similarity(maskA, maskB):
    # masks are 0/255 numpy bool conv; normalize both to 64x64 NEAREST after ink-bbox trim
    a = maskA > 0
    b = maskB > 0
    if a.size == 0 or b.size == 0:
        return 0.0
    def trim(m):
        ys, xs = np.where(m)
        return m[ys.min():ys.max()+1, xs.min():xs.max()+1]
    ta, tb = trim(a), trim(b)
    SIZE = 64
    def to64(m):
        h, w = m.shape
        img = Image.fromarray((m.astype(np.uint8) * 255).astype(np.uint8), 'L')
        img = img.resize((SIZE, SIZE), Image.NEAREST)
        return np.array(img) > 0
    A, B = to64(ta), to64(tb)
    inter = (A & B).sum()
    union = (A | B).sum()
    return inter / union if union else 0.0

def main(q1path, q2path, outdir):
    os.makedirs(outdir, exist_ok=True)
    a1, lab1, comps1, h1, w1 = components(q1path)
    a2, lab2, comps2, h2, w2 = components(q2path)

    # Build Q2 library (skip border)
    lib = []
    for (x0, y0, x1, y1, i) in comps2:
        if is_border(x0, y0, x1, y1, h2, w2):
            continue
        m = crop_component_png(a2, lab2, x0, y0, x1, y1, i, pad=1)
        lib.append((i, (x0, y0, x1, y1), m))

    # Match each Q1 component
    rows = []
    for (x0, y0, x1, y1, i) in comps1:
        if is_border(x0, y0, x1, y1, h1, w1):
            continue
        m1 = crop_component_png(a1, lab1, x0, y0, x1, y1, i, pad=1)
        scores = []
        for (j, box2, m2) in lib:
            s = similarity(m1, m2)
            scores.append((s, j, box2))
        scores.sort(reverse=True)
        top3 = scores[:3]
        rows.append((i, (x0, y0, x1, y1), top3))
        print('Q1 comp %d pos(%d,%d)-(%d,%d) %dx%d' % (i, x0, y0, x1, y1, x1-x0+1, y1-y0+1))
        for s, j, b2 in top3:
            print('   -> Q2 comp %d pos(%d,%d)-(%d,%d) sim=%.3f' % (j, b2[0], b2[1], b2[2], b2[3], s))
        # save cropped 1:1 png
        crop_component_png(a1, lab1, x0, y0, x1, y1, i, pad=3, outpath=os.path.join(outdir, 'q1c%02d_%d-%d-%d-%d.png' % (i, x0, y0, x1, y1)))
    # Also save every Q2 library piece for reference
    for (j, box2, m2) in lib:
        x0, y0, x1, y1 = box2
        crop_component_png(a2, lab2, x0, y0, x1, y1, j, pad=3, outpath=os.path.join(outdir, 'q2c%02d_%d-%d-%d-%d.png' % (j, x0, y0, x1, y1)))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'glyphs')