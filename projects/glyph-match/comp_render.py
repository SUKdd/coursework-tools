import sys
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

def render_upscaled(ink, y0, x0, y1, x1, H):
    """Upscale nearest 3x, threshold to 2 levels, then resize to height H preserving ratio."""
    sub = ink[y0:y1+1, x0:x1+1].astype(np.uint8) * 255
    sh, sw = sub.shape
    W = max(1, round(sw * H / max(1, sh)))
    img = Image.fromarray(sub).resize((sw*3, sh*3), Image.NEAREST)
    img = img.resize((W*2, H*2), Image.LANCZOS)
    a = np.array(img)
    a = a >= 140  # LANCZOS smoothing: keep brighter ink
    lines = []
    for r in range(H):
        lines.append(''.join('#' if a[r, c] else '.' for c in range(W*2)))
    return lines

def main(path):
    a, label, comps, h, w = components(path)
    print('image', w, 'x', h, 'components:', len(comps))
    out = []
    for (x0, y0, x1, y1, i) in comps:
        ww, hh = x1 - x0 + 1, y1 - y0 + 1
        # classify
        if ww >= w - 4 and hh >= h - 4:
            continue  # outer border
        H = 30 if hh >= ww else 22
        lines = render_upscaled(label == i, y0, x0, y1, x1, H)
        out.append('## comp %d: pos(%d,%d)-(%d,%d) size %dx%d' % (i, x0, y0, x1, y1, ww, hh))
        out.extend(lines)
        out.append('')
    print('\n'.join(out))

if __name__ == '__main__':
    main(sys.argv[1])