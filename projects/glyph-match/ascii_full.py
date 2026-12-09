import sys
import numpy as np
from PIL import Image

def main(png, out, x0=0, y0=0, x1=None, y1=None, xs=1, ys=1):
    a = np.array(Image.open(png).convert('L'))
    h, w = a.shape
    x1 = x1 if x1 is not None else w
    y1 = y1 if y1 is not None else h
    ink = a < 128
    lines = []
    for r in range(y0, y1, ys):
        line = ''
        for c in range(x0, x1, xs):
            block = ink[r:min(r+ys, y1), c:min(c+xs, x1)]
            line += '#' if block.any() else '.'
        lines.append(line.rstrip())
    open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f"{out}: {len(lines)} rows, {len(lines[0]) if lines else 0} cols")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("usage: ascii_full.py <png> <out.txt> [x0 y0 x1 y1 xs ys]")
        sys.exit(1)
    raw = sys.argv[3:9]
    while len(raw) < 6:
        raw.append(None)
    def g(s, default):
        return default if s is None or s == '-' else int(s)
    kwargs = dict(x0=g(raw[0], 0), y0=g(raw[1], 0), x1=g(raw[2], None),
                  y1=g(raw[3], None), xs=g(raw[4], 1), ys=g(raw[5], 1))
    main(sys.argv[1], sys.argv[2], **kwargs)