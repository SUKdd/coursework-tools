import sys
from PIL import Image
import numpy as np

def dump(path, out_path, seg=60):
    a = np.array(Image.open(path).convert('L'))
    h, w = a.shape
    lines = []
    for x0 in range(0, w, seg):
        x1 = min(x0 + seg, w)
        width = x1 - x0
        header = '    ' + ''.join(str((c // 10) % 10) for c in range(x0, x1)) + '\n' + \
                 '    ' + ''.join(str(c % 10) for c in range(x0, x1))
        lines.append('===== cols %d-%d =====' % (x0, x1 - 1))
        lines.append(header)
        for r in range(h):
            row = ''.join('#' if a[r, c] < 110 else '.' for c in range(x0, x1))
            lines.append('%3d|%s|' % (r, row))
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print('wrote', out_path, len(lines), 'lines')

if __name__ == '__main__':
    base = r'C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\qs'
    dump(base + r'\q1.png', base + r'\q1-dump.txt', 60)
    dump(base + r'\q2.png', base + r'\q2-dump.txt', 50)