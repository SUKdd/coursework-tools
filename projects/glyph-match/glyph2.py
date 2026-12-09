import sys
from PIL import Image
import numpy as np

def components(path, thresh=128):
    a = np.array(Image.open(path).convert('L'))
    h, w = a.shape
    ink = a < thresh
    label = np.zeros((h, w), dtype=int)
    cur = 0
    # 8-connectivity BFS
    from collections import deque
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
    comps.sort(key=lambda t: (t[0], t[1]))  # left to right, then top
    return a, label, comps, h, w

def ascii_of(a, label, i, x0, x1, y0, y1):
    lines = []
    for r in range(y0, y1 + 1):
        row = ''
        for c in range(x0, x1 + 1):
            row += '#' if label[r, c] == i else '.'
        lines.append(row)
    return '\n'.join(lines)

if __name__ == '__main__':
    path = sys.argv[1]
    wmax = int(sys.argv[2]) if len(sys.argv) > 2 else 48
    a, label, comps, h, w = components(path)
    print('image', w, 'x', h, 'components:', len(comps))
    # full-width labeled layout map (row-wise), groups of 80 cols
    for x0 in range(0, w, 80):
        x1 = min(x0 + 80, w)
        print('== layout cols %d-%d ==' % (x0, x1 - 1))
        for r in range(h):
            row = ''
            for c in range(x0, x1):
                l = label[r, c]
                row += ('.' if l == 0 else ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'[(l - 1) % 62]))
            print('%3d|%s|' % (r, row))
    print()
    for i, (x0, y0, x1, y1, lab) in enumerate(comps):
        ww, hh = x1 - x0 + 1, y1 - y0 + 1
        print('## comp %d: pos(%d,%d)-(%d,%d) size %dx%d px=%d' % (i + 1, x0, y0, x1, y1, ww, hh, (label[y0:y1+1, x0:x1+1] == lab).sum()))
        art = ascii_of(a, label, lab, x0, x1, y0, y1)
        if ww <= wmax:
            print(art)
        else:
            # split wide art
            half = (ww + 1) // 2
            lines = art.split('\n')
            for part_label, lo, hi in (('left', 0, half), ('right', half, ww)):
                print('--- %s half ---' % part_label)
                for ln in lines:
                    print(ln[lo:hi])
    print('END')