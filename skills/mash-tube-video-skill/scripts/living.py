"""Make a still picture ready to move: cut the people out, rebuild the background behind them, measure depth, find eyes."""
import base64, json, os
import cv2, numpy as np

W, H = 1920, 1080
_S = {}


def _run(path, x):
    import onnxruntime as ort
    if path not in _S:
        so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2; _S[path] = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    s = _S[path]; return s.run(None, {s.get_inputs()[0].name: x.astype("f")})[0]


def cover(im, fy=.42):
    """Fill 16:9. When height must go, keep the upper part: faces live there."""
    h, w = im.shape[:2]; s = max(W / w, H / h); im = cv2.resize(im, (max(W, round(w * s)), max(H, round(h * s))), interpolation=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA)
    y = int((im.shape[0] - H) * fy); x = (im.shape[1] - W) // 2; im = im[y:y + H, x:x + W]
    return cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.6), -.35, 0) if s > 1.05 else im


def grade(im):
    """Cinematic light: about half a stop darker, a gentle film S-curve, highlights that roll off instead of glowing,
    cool teal shadows and warm highlights, a little less saturation. Calm and rich, never too bright."""
    x = im.astype("f") / 255
    lum = x @ np.array([.114, .587, .299], "f")
    x = x * .80                                                     # exposure down, about a third of a stop
    x = np.where(x > .62, .62 + (x - .62) * .55, x)                 # highlights roll off instead of glowing
    x = np.clip(.42 + (x - .42) * 1.10, 0, 1)                       # mild contrast around the mid-tones
    g = x @ np.array([.114, .587, .299], "f")
    x = g[..., None] + (x - g[..., None]) * .88                     # slightly less saturation
    sh = np.clip(1 - lum * 1.8, 0, 1)[..., None]; hi = np.clip((lum - .55) * 2.2, 0, 1)[..., None]
    x = x + sh * np.array([.035, .012, -.02], "f") + hi * np.array([-.025, .0, .03], "f")   # BGR: teal shadows, warm highlights
    return (np.clip(x, 0, 1) * 255 + .5).astype("u1")


def depth(im, model):
    x = cv2.cvtColor(cv2.resize(im, (518, 518), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype("f") / 255
    d = _run(model, ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None])[0]
    lo, hi = np.percentile(d, [1, 99]); return cv2.resize(np.clip((d - lo) / (hi - lo + 1e-6), 0, 1), (W // 2, H // 2), interpolation=cv2.INTER_CUBIC)


def people(im, model):
    x = cv2.cvtColor(cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype("f") / 255
    m = np.clip(cv2.resize(_run(model, x.transpose(2, 0, 1)[None])[0, 0], (W, H), interpolation=cv2.INTER_CUBIC), 0, 1)
    return np.clip((m - .12) / .76, 0, 1)


def firm(im, m, tip=None):
    """No half-seen people: every unsure spot is decided by colour and edges, so nobody turns into a ghost and a flower in the hand stays."""
    k = 2; s = cv2.resize(im, (W // k, H // k), interpolation=cv2.INTER_AREA); q = cv2.resize(m, (W // k, H // k), interpolation=cv2.INTER_AREA)
    tip = tip or {}; must = np.zeros((H // k, W // k), "u1")
    for a in tip.get("add", []): cv2.fillPoly(must, [np.array(a, "i4")], 1)
    for w, a in tip.get("strokes", []): cv2.polylines(must, [np.array(a, "i4")], False, 1, int(w), cv2.LINE_AA)
    if tip.get("only"): o = np.zeros_like(must); cv2.fillPoly(o, [np.array(tip["only"], "i4")], 1); q = np.where(o > 0, np.minimum(q, .84), 0); q[cv2.erode(o, np.ones((41, 41), "u1")) > 0] = 1
    if not (q > .85).any(): return m
    g = np.where(q > .85, 1, np.where(q > .30, 3, np.where(q > .06, 2, 0))).astype("u1")
    near = cv2.dilate((q > .5).astype("u1"), np.ones((9, 9), "u1")); g[(g == 0) & (near > 0)] = 2
    b, f = np.zeros((1, 65)), np.zeros((1, 65)); cv2.grabCut(s, g, None, b, f, 4, cv2.GC_INIT_WITH_MASK); r = ((g == 1) | (g == 3)).astype("u1")
    r = cv2.morphologyEx(cv2.morphologyEx(r, cv2.MORPH_OPEN, np.ones((3, 3), "u1")), cv2.MORPH_CLOSE, np.ones((5, 5), "u1")); r[q > .85] = 1
    n, lab, st, _ = cv2.connectedComponentsWithStats(r); big = st[1:, 4].max() if n > 1 else 0
    for i in range(1, n):
        if st[i, 4] < max(60, big * .004) or st[i, 4] < big * .05 and (q[lab == i] > .85).mean() < .3: r[lab == i] = 0
    inv, il, ist, _ = cv2.connectedComponentsWithStats(1 - r)            # close pinholes inside a person
    for i in range(1, inv):
        if ist[i, 4] < 250 and q[il == i].mean() > .2: r[il == i] = 1
    r = np.maximum(r, must)
    return np.clip((cv2.GaussianBlur(cv2.resize(r.astype("f"), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 1.5) - .25) / .6, 0, 1)


def faces(im, model):
    d = cv2.FaceDetectorYN.create(model, "", (W, H), .55, .3, 20); _, f = d.detect(im); out = []
    for r in (f if f is not None else []):
        r = [float(v) for v in r]; eyes, mouth = [r[4:6], r[6:8]], [r[10:12], r[12:14]]; px = []
        for e, m in zip(eyes, mouth):                         # cheek: halfway from eye to mouth corner
            x, y = int((e[0] + m[0]) / 2), int((e[1] + m[1]) / 2); k = max(2, int(r[2] * .03)); q = im[max(0, y - k):y + k + 1, max(0, x - k):x + k + 1].reshape(-1, 3)
            if len(q): px.append(np.median(q, 0))
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); gap = np.hypot(eyes[1][0] - eyes[0][0], eyes[1][1] - eyes[0][1])
        for e in eyes:                                        # settle on the dark iris, the detector is a few pixels off on drawings
            k = max(4, int(gap * .2)); x0, y0 = max(0, int(e[0]) - k), max(0, int(e[1]) - k); q = g[y0:y0 + 2 * k, x0:x0 + 2 * k].astype("f")
            if q.size: w = np.clip(np.percentile(q, 22) - q, 0, None); t = w.sum(); yy, xx = np.mgrid[:q.shape[0], :q.shape[1]]
            if q.size and t > 0: e[0], e[1] = float(x0 + (w * xx).sum() / t), float(y0 + (w * yy).sum() / t)
        c = np.mean(px, 0) if px else np.array([90, 130, 190.]); out.append(dict(box=r[:4], eyes=eyes, skin=[round(float(v) / 255, 3) for v in c[::-1]], score=round(r[14], 2)))
    return sorted(out, key=lambda q: -q["box"][2])[:5]


def prepare(path, out, models, flat=False):
    """flat=True: a view without people (one layer, depth only)."""
    os.makedirs(out, exist_ok=True); name = os.path.splitext(os.path.basename(path))[0]; j = os.path.join(out, name + ".json")
    if os.path.exists(j) and os.path.getmtime(j) > os.path.getmtime(path): return json.load(open(j))
    im = grade(cover(cv2.imdecode(np.fromfile(path, "u1"), 1))); f = faces(im, models["face"]); m = people(im, models["cut"]) if f and not flat else None
    if m is not None:
        hp = os.path.join(os.path.dirname(path), "helpers.json"); tip = json.load(open(hp, encoding="utf8")).get(name) if os.path.exists(hp) else None
        m = firm(im, m, tip); on = lambda q: m[int(max(0, q["box"][1])):int(q["box"][1] + q["box"][3]), int(max(0, q["box"][0])):int(q["box"][0] + q["box"][2])]
        f = [q for q in f if on(q).size and on(q).mean() > .6]            # a face outside the cut-out is a false find
        if not .03 < (m > .5).mean() < .8: m = None
    d = depth(im, models["depth"]); info = dict(name=name, faces=[], layers=1 if m is None else 2)
    if m is not None:
        # rebuild what is behind the people at half size with only a light soften: crisp, never a dull smear
        k = 2; hole = cv2.dilate((m > .04).astype("u1"), np.ones((25, 25), "u1")); s = cv2.resize(im, (W // k, H // k), interpolation=cv2.INTER_AREA); hs = cv2.resize(hole, (W // k, H // k), interpolation=cv2.INTER_NEAREST)
        fill = cv2.GaussianBlur(cv2.inpaint(s, hs, 6, cv2.INPAINT_TELEA), (0, 0), .8); fill = cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC)
        a = cv2.GaussianBlur(hole.astype("f"), (0, 0), 5)[..., None]; bg = (im * (1 - a) + fill * a).astype("u1")
        # colour bleeds out of the person's edge, not the old background's
        inside = (m > .97).astype("u1"); near = cv2.resize(cv2.inpaint(s, 1 - cv2.erode(cv2.resize(inside, (W // k, H // k), interpolation=cv2.INTER_NEAREST), np.ones((2, 2), "u1")), 3, cv2.INPAINT_NS), (W, H)) if inside.any() else im
        soft = np.clip((m - .5) * 2, 0, 1)[..., None]; rgb = np.where(m[..., None] > .97, im, im * soft + near * (1 - soft)).astype("u1")
        cv2.imwrite(os.path.join(out, name + "_fg.png"), np.dstack([rgb, (m * 255).astype("u1")]))
        dh = cv2.resize(hole, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST); db = cv2.inpaint((np.clip(d, 0, 1) * 255).astype("u1"), dh, 5, cv2.INPAINT_TELEA)
        ys, xs = np.where(m > .5); info["person"] = [float(xs.min() / W), float(ys.min() / H), float(xs.max() / W), float(ys.max() / H)]
    else: bg = im; db = (np.clip(d, 0, 1) * 255).astype("u1")
    cv2.imwrite(os.path.join(out, name + "_bg.jpg"), bg, [1, 94]); cv2.imwrite(os.path.join(out, name + "_d.png"), cv2.GaussianBlur(db, (0, 0), 3))
    for q in f:
        (x1, y1), (x2, y2) = q["eyes"]; e = float(np.hypot(x2 - x1, y2 - y1)); bx, by, bw, bh = q["box"]
        # blink only when both eyes face us: a side view has eyes too close together for the face width
        info["faces"].append(dict(c=[(bx + bw / 2) / W, (by + bh / 2) / H], r=bw / W, eyes=[[x1 / W, y1 / H], [x2 / W, y2 / H]], gap=e / W, tilt=float(np.arctan2(y2 - y1, x2 - x1)), skin=q["skin"], blink=bool(e > .30 * bw and bw > 90)))
    json.dump(info, open(j, "w")); return info


def pack(info, out):
    """Everything the page needs, as data links, so nothing is blocked by file rules."""
    u = lambda f, t: f"data:image/{t};base64," + base64.b64encode(open(os.path.join(out, f), "rb").read()).decode()
    p = dict(info, bg=u(info["name"] + "_bg.jpg", "jpeg"), d=u(info["name"] + "_d.png", "png"))
    if info["layers"] == 2: p["fg"] = u(info["name"] + "_fg.png", "png")
    return p
