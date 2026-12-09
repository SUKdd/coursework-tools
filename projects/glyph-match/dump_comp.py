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

def main(path):
    a, label, comps, h, w = components(path)
    print('image', w, 'x', h, 'components:', len(comps))
    out = []
    for (x0, y0, x1, y1, i) in comps:
        ww, hh = x1 - x0 + 1, y1 - y0 + 1
        if ww >= w - 4 and hh >= h - 4:
            print('## border component %d: pos(%d,%d)-(%d,%d) %dx%d' % (i, x0, y0, x1, y1, ww, hh))
            continue
        print('## comp %d: pos(%d,%d)-(%d,%d) size %dx%d' % (i, x0, y0, x1, y1, ww, hh))
        for r in range(y0, y1 + 1):
            row = ''
            for c in range(x0, x1 + 1):
                row += '#' if label[r, c] == i else '.'
            print(row)
        print()
        sys.stdout.flush()

if __name__ == '__main__':
    main(sys.argv[1])