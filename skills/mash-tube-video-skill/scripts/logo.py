"""A channel logo for the corner of the video: flat background taken away, edges soft, empty border cut."""
import cv2, numpy as np


def clean(src, out):
    im = cv2.imdecode(np.fromfile(src, "u1"), cv2.IMREAD_UNCHANGED)
    if im is None: raise SystemExit("cannot open the logo: " + src)
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 4 and im[..., 3].min() < 250: x, a = im[..., :3].astype("f"), im[..., 3].astype("f") / 255          # already see-through
    else:
        x = im[..., :3].astype("f"); edge = np.concatenate([x[:3].reshape(-1, 3), x[-3:].reshape(-1, 3), x[:, :3].reshape(-1, 3), x[:, -3:].reshape(-1, 3)]); bg = np.median(edge, 0)
        d = np.abs(x - bg).max(2); a = np.clip((d - 26) / 90, 0, 1); x = np.clip(np.where(a[..., None] > .02, (x - (1 - a[..., None]) * bg) / np.maximum(a[..., None], .02), x), 0, 255)
    ys, xs = np.where(a > .2)
    if not len(ys): raise SystemExit("nothing left of the logo, please give a PNG with a see-through background")
    y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3; r = np.dstack([x, a * 255])[y0:y1, x0:x1]
    if r.shape[0] < 400: r = np.dstack([cv2.resize(r[..., :3] * (r[..., 3:] / 255), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), cv2.resize(r[..., 3], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)]); k = np.maximum(r[..., 3:] / 255, .02); r = np.dstack([r[..., :3] / k, r[..., 3]])
    cv2.imencode(".png", np.clip(r, 0, 255).astype("u1"))[1].tofile(out); return out
