import sys
from PIL import Image
import numpy as np

def load_ink(path):
    img = Image.open(path).convert('L')
    arr = np.array(img)
    ink = arr < 128
    return ink, arr.shape

def components(ink):
    h, w = ink.shape
    seen = np.zeros_like(ink, dtype=bool)
    comps = []
    for y in range(h):
        for x in range(w):
            if ink[y, x] and not seen[y, x]:
                stack = [(y, x)]
                seen[y, x] = True
                pts = []
                while stack:
                    cy, cx = stack.pop()
                    pts.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and ink[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                stack.append((ny, nx))
                ys = [p[0] for p in pts]; xs = [p[1] for p in pts]
                comps.append((min(ys), min(xs), max(ys), max(xs), len(pts)))
    comps.sort(key=lambda c: (c[1], c[0]))
    return comps

def render(ink, y0, x0, y1, x1, H=16):
    sub = ink[y0:y1+1, x0:x1+1]
    sh, sw = sub.shape
    W = max(1, round(sw * H / max(1, sh)))
    # nearest upscale 4x then downscale via PIL LANCZOS for anti-aliased threshold
    img = Image.fromarray((sub * 255).astype(np.uint8)).resize((W*4, H*4), Image.NEAREST)
    img = img.resize((W, H), Image.LANCZOS)
    a = np.array(img)
    a = a >= 128
    lines = []
    for r in range(H):
        lines.append(''.join('#' if a[r, c] else '.' for c in range(W)))
    return lines

def main(path, H=16):
    ink, (h, w) = load_ink(path)
    comps = components(ink)
    print(f"== {path} {w}x{h} comps={len(comps)} ==")
    out = []
    for i, (y0, x0, y1, x1, npix) in enumerate(comps):
        lines = render(ink, y0, x0, y1, x1, H)
        out.append(f"--{i}: bbox x{x0}-{x1} y{y0}-{y1} px{npix} --")
        out.extend(lines)
    print('\n'.join(out))

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 16)