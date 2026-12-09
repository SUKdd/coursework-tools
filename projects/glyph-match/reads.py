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

def is_border(x0, y0, x1, y1, h, w):
    return (x1 - x0 + 1) >= w - 4 and (y1 - y0 + 1) >= h - 4

def compact(label, y0, x0, y1, x1, i, wcol=64):
    m = label[y0:y1+1, x0:x1+1] == i
    H, W = m.shape
    lines = []
    for r in range(H):
        row = m[r]
        runs = []
        c = 0
        while c < W:
            if row[c]:
                s = c
                while c < W and row[c]:
                    c += 1
                runs.append('%d-%d' % (s, c - 1))
            else:
                c += 1
        runs_s = ','.join(runs) if runs else '-'
        # downsampled ascii (block = ink if mean>=0.5)
        bw = min(wcol, W)
        cols = []
        for cc in range(bw):
            c0 = cc * W // bw
            c1 = max(c0 + 1, (cc + 1) * W // bw)
            seg = row[c0:c1]
            cols.append('#' if seg.mean() >= 0.5 else '.')
        lines.append('%2d|%s|%s' % (r, ''.join(cols), runs_s))
    return '\n'.join(lines)

def main(path, wcol=64, only_left=None):
    a, label, comps, h, w = components(path)
    print('== %s %dx%d comps=%d ==' % (path, w, h, len(comps)))
    for (x0, y0, x1, y1, i) in comps:
        if is_border(x0, y0, x1, y1, h, w):
            print('## comp %d: BORDER pos(%d,%d)-(%d,%d) %dx%d' % (i, x0, y0, x1, y1, x1-x0+1, y1-y0+1))
            continue
        print('## comp %d: pos(%d,%d)-(%d,%d) %dx%d' % (i, x0, y0, x1, y1, x1-x0+1, y1-y0+1))
        art = compact(label, y0, x0, y1, x1, i, wcol)
        if len(art) > 260:
            half = len(art.split('\n')) // 2
            lines = art.split('\n')
            print('\n'.join(lines[:half]))
            print('--- mid ---')
            print('\n'.join(lines[half:]))
        else:
            print(art)
        print()

if __name__ == '__main__':
    wcol = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    main(sys.argv[1], wcol)