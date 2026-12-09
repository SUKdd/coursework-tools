import sys
from PIL import Image
import numpy as np

def ascii_region(path, x0, x1, y0, y1, scale=1):
    img = Image.open(path).convert('L')
    arr = np.array(img)
    arr = arr[y0:y1, x0:x1]
    ink = arr < 128
    h, w = ink.shape
    # 2x2 block downsample: block is ink if any pixel ink (preserve thin strokes), but use majority for dense
    bw = w // scale
    bh = h // scale
    lines = []
    for r in range(bh):
        line = []
        for c in range(bw):
            block = ink[r*scale:(r+1)*scale, c*scale:(c+1)*scale]
            frac = block.mean() if block.size else 0
            line.append('#' if frac > 0.18 else ('.' if frac == 0 else '+'))
        lines.append(''.join(line))
    return lines

def main(path, mode):
    if mode == 'q2':
        lines = ascii_region(path, 0, 160, 0, 30, 1)
        print(f"== {path} q2 160x30 ==")
        print('\n'.join(lines))
    elif mode == 'q1':
        img = Image.open(path).convert('L')
        arr = np.array(img)
        h, w = arr.shape
        print(f"== {path} {w}x{h} ==")
        full = ascii_region(path, 0, w, 0, h, 1)
        half = w // 2
        left = ascii_region(path, 0, half, 0, h, 1)
        right = ascii_region(path, half, w, 0, h, 1)
        print("--- LEFT half ---")
        print('\n'.join(left))
        print("--- RIGHT half ---")
        print('\n'.join(right))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])