# Derives N test photos from a few real photos of one sheet: the same paper photographed worse.
# The real photos carry a patient's personal data: keep them, the variants and the expected values OUT of git.
# usage: python3 variants.py OUT_DIR N photo1.jpg photo2.jpg ...
# Writes OUT_DIR/vNNN.jpg and OUT_DIR/variants.json ([{id, font, deg: [...]}]).
import json, math, os, random, sys
import cv2
import numpy as np

OUT, N, SRCS = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
MAX = 2000  # phones hand the recogniser about this size; bigger only slows the test


def fit(im, side):
    h, w = im.shape[:2]
    k = side / max(h, w)
    return cv2.resize(im, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA) if k < 1 else im


def rotate(im, ang, rnd):
    h, w = im.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1)
    c, s = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * s + w * c), int(h * c + w * s)
    M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
    bg = tuple(int(v) for v in rnd.choice([(60, 55, 50), (200, 200, 205), (120, 90, 70)]))
    return cv2.warpAffine(im, M, (nw, nh), borderValue=bg)


def perspective(im, k, rnd):
    h, w = im.shape[:2]
    j = lambda: rnd.uniform(0, k)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[w * j(), h * j()], [w * (1 - j()), h * j()], [w * (1 - j()), h * (1 - j())], [w * j(), h * (1 - j())]])
    return cv2.warpPerspective(im, cv2.getPerspectiveTransform(src, dst), (w, h), borderValue=(70, 65, 60))


def blur(im, r):
    k = int(r) * 2 + 1
    return cv2.GaussianBlur(im, (k, k), 0)


def motion(im, n, rnd):
    k = np.zeros((n, n), np.float32); k[n // 2, :] = 1
    M = cv2.getRotationMatrix2D((n / 2 - 0.5, n / 2 - 0.5), rnd.uniform(0, 180), 1)
    k = cv2.warpAffine(k, M, (n, n)); k /= k.sum()
    return cv2.filter2D(im, -1, k)


def noise(im, s, rnd):
    g = np.random.default_rng(rnd.randint(0, 1 << 30)).normal(0, s, im.shape)
    return np.clip(im.astype(np.float32) + g, 0, 255).astype(np.uint8)


def light(im, gain, gamma, rnd):
    f = im.astype(np.float32) / 255
    f = np.power(f, gamma) * gain
    return np.clip(f * 255, 0, 255).astype(np.uint8)


def shadow(im, rnd):
    h, w = im.shape[:2]
    ang = rnd.uniform(0, 2 * math.pi)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = ((xx / w - 0.5) * math.cos(ang) + (yy / h - 0.5) * math.sin(ang)) + rnd.uniform(-0.2, 0.2)
    m = np.clip(0.45 + 0.55 / (1 + np.exp(-t * 12)), 0, 1)
    return (im.astype(np.float32) * m[..., None]).astype(np.uint8)


def glare(im, rnd):
    h, w = im.shape[:2]
    cx, cy, r = rnd.uniform(0.2, 0.8) * w, rnd.uniform(0.2, 0.8) * h, rnd.uniform(0.1, 0.25) * max(h, w)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    m = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)) * rnd.uniform(0.5, 0.9)
    return np.clip(im.astype(np.float32) + m[..., None] * 255, 0, 255).astype(np.uint8)


def scribbles(im, n, rnd):
    h, w = im.shape[:2]
    out = im.copy()
    col = rnd.choice([(160, 60, 20), (40, 40, 40), (30, 30, 160)])  # blue, black, red pen (BGR)
    for _ in range(n):
        pts, x, y = [], rnd.uniform(0, w), rnd.uniform(0, h)
        a = rnd.uniform(0, 2 * math.pi)
        for _ in range(rnd.randint(8, 30)):
            a += rnd.uniform(-0.6, 0.6); st = rnd.uniform(0.01, 0.05) * max(w, h)
            x, y = x + math.cos(a) * st, y + math.sin(a) * st
            pts.append((int(x), int(y)))
        cv2.polylines(out, [np.array(pts, np.int32)], False, col, max(1, int(max(w, h) / 900)), cv2.LINE_AA)
    return out


def crop(im, rnd):
    h, w = im.shape[:2]
    s = [rnd.uniform(0, 0.08) for _ in range(4)]
    side = rnd.randrange(4)
    s[side] = rnd.uniform(0.05, 0.14)  # one edge cut harder: part of the sheet may be lost
    return im[int(h * s[0]):int(h * (1 - s[2])), int(w * s[3]):int(w * (1 - s[1]))]


def lowres(im, side):
    small = fit(im, side)
    return small


def jpeg(im, q):
    ok, b = cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, q])
    return cv2.imdecode(b, cv2.IMREAD_COLOR)


KINDS = ['original', 'gir90', 'gir180', 'inclinada', 'perspectiva', 'desenfocada', 'moguda', 'soroll', 'jpeg', 'fosca',
         'clara', 'ombra', 'reflex', 'baixa', 'gargots', 'tallada', 'combinada']

srcs = [fit(cv2.imread(p), MAX) for p in SRCS]
names = [os.path.splitext(os.path.basename(p))[0] for p in SRCS]
meta = []
for i in range(N):
    rnd = random.Random(1000 + i)
    si = i % len(srcs)
    im, kind, deg = srcs[si].copy(), KINDS[(i // len(srcs)) % len(KINDS)], []

    def do(name, f):
        global im
        im = f(im); deg.append(name)

    def apply(k):
        if k == 'original': pass
        elif k == 'gir90': do('gir90', lambda x: cv2.rotate(x, rnd.choice([cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE])))
        elif k == 'gir180': do('gir180', lambda x: cv2.rotate(x, cv2.ROTATE_180))
        elif k == 'inclinada': a = rnd.choice([-1, 1]) * rnd.uniform(4, 25); do(f'inclinada{a:.0f}', lambda x: rotate(x, a, rnd))
        elif k == 'perspectiva': p = rnd.uniform(0.05, 0.16); do(f'perspectiva{p:.2f}', lambda x: perspective(x, p, rnd))
        elif k == 'desenfocada': r = rnd.uniform(1, 3.5); do(f'desenfocada{r:.1f}', lambda x: blur(x, r))
        elif k == 'moguda': n = rnd.randint(5, 13); do(f'moguda{n}', lambda x: motion(x, n, rnd))
        elif k == 'soroll': s = rnd.uniform(10, 35); do(f'soroll{s:.0f}', lambda x: noise(x, s, rnd))
        elif k == 'jpeg': q = rnd.randint(6, 25); do(f'jpeg{q}', lambda x: jpeg(x, q))
        elif k == 'fosca': g = rnd.uniform(0.3, 0.55); do(f'fosca{g:.2f}', lambda x: light(x, g, rnd.uniform(1.1, 1.6), rnd))
        elif k == 'clara': g = rnd.uniform(1.3, 1.8); do(f'clara{g:.2f}', lambda x: light(x, g, rnd.uniform(0.6, 0.9), rnd))
        elif k == 'ombra': do('ombra', lambda x: shadow(x, rnd))
        elif k == 'reflex': do('reflex', lambda x: glare(x, rnd))
        elif k == 'baixa': s = rnd.choice([1000, 1150, 1300, 1450]); do(f'baixa{s}', lambda x: lowres(x, s))
        elif k == 'gargots': n = rnd.randint(4, 14); do(f'gargots{n}', lambda x: scribbles(x, n, rnd))
        elif k == 'tallada': do('tallada', lambda x: crop(x, rnd))

    if kind == 'combinada':
        for k in rnd.sample(KINDS[3:-1], rnd.randint(2, 4)): apply(k)
    else:
        apply(kind)
    q = rnd.randint(70, 92)
    im = jpeg(im, q) if kind != 'jpeg' else im
    vid = f'v{i:03d}'
    cv2.imwrite(os.path.join(OUT, vid + '.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 95])
    meta.append({'id': vid, 'font': names[si], 'tipus': kind, 'deg': deg, 'mida': [im.shape[1], im.shape[0]]})
json.dump(meta, open(os.path.join(OUT, 'variants.json'), 'w'), indent=1)
print(len(meta), 'variants')
