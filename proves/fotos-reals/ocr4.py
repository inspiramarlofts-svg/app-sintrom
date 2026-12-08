# Text recognition of each photo as it is and turned 90/180/270 degrees (the app turns a photo it cannot read and
# reads it again). Same output shape as ML Kit: vNNN.ocr.json and vNNN.gNN.ocr.json next to each photo.
# usage: python3 ocr4.py DIR [workers]
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fotos'))

D = sys.argv[1]
eng = None
GIRS = {0: None, 90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


def words_of(box, text):
    import numpy as np
    p = np.array(box, np.float32)
    x0, y0 = p[0]; x1, y1 = p[1]; x3, y3 = p[3]
    out, pos, n = [], 0, max(1, len(text))
    for w in text.split(' '):
        if w:
            a, b = pos / n, (pos + len(w)) / n
            ax, ay = x0 + (x1 - x0) * a, y0 + (y1 - y0) * a
            bx, by = x0 + (x1 - x0) * b, y0 + (y1 - y0) * b
            dx, dy = x3 - x0, y3 - y0
            xs = [ax, bx, ax + dx, bx + dx]; ys = [ay, by, ay + dy, by + dy]
            out.append({'text': w, 'boundingBox': {'left': float(min(xs)), 'top': float(min(ys)), 'right': float(max(xs)), 'bottom': float(max(ys))}})
        pos += len(w) + 1
    return out


def one(name):
    global eng
    if eng is None:
        from rapidocr_onnxruntime import RapidOCR
        eng = RapidOCR()
    im = cv2.imread(os.path.join(D, name))
    for g, code in GIRS.items():
        dest = os.path.join(D, name.replace('.jpg', ('.g%d' % g if g else '') + '.ocr.json'))
        if os.path.exists(dest): continue
        # ML Kit does not read upside-down text: no angle classifier, so a wrong turn gives little text, as on the phone
        res, _ = eng(im if code is None else cv2.rotate(im, code), use_cls=False)
        blocks = [{'text': t, 'lines': [{'text': t, 'elements': words_of(b, t)}]} for b, t, s in res or []]
        json.dump({'text': '\n'.join(b['text'] for b in blocks), 'blocks': blocks}, open(dest, 'w'), ensure_ascii=False)
    return name


if __name__ == '__main__':
    names = sorted(n for n in os.listdir(D) if n.endswith('.jpg') and '.g' not in n)
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as ex:
        for i, n in enumerate(ex.map(one, names)):
            if i % 10 == 0: print(i, n, flush=True)
    print('fet')
