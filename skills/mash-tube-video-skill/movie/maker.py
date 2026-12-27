"""Makes every picture and clip of one film on your own ComfyUI. Needs only Python. What is ready is kept: stop it and start it again when you like.
   python maker.py models | pictures | clips | one shot: python maker.py clips 12"""
import glob, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__)); URL = os.environ.get("COMFYUI", "http://127.0.0.1:8188"); HF = "https://huggingface.co/"
WAN22, WAN21 = HF + "Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/", HF + "Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/"
MODELS = {"flux-2-klein-4b-fp8.safetensors": ("diffusion_models", 4.1, HF + "black-forest-labs/FLUX.2-klein-4b-fp8/resolve/main/flux-2-klein-4b-fp8.safetensors"),
          "qwen_3_4b_fp4_flux2.safetensors": ("text_encoders", 3.8, HF + "Comfy-Org/flux2-klein/resolve/main/split_files/text_encoders/qwen_3_4b_fp4_flux2.safetensors"),
          "flux2-vae.safetensors": ("vae", .34, HF + "Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
          "wan2.2_ti2v_5B_fp16.safetensors": ("diffusion_models", 10.0, WAN22 + "diffusion_models/wan2.2_ti2v_5B_fp16.safetensors"),
          "umt5_xxl_fp8_e4m3fn_scaled.safetensors": ("text_encoders", 6.7, WAN21 + "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
          "wan2.2_vae.safetensors": ("vae", 1.4, WAN22 + "vae/wan2.2_vae.safetensors"),
          "Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors": ("loras", .33, HF + "Kijai/WanVideo_comfy/resolve/main/LoRAs/Wan22-Turbo/Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors")}


def get(p, raw=False):
    with urllib.request.urlopen(URL + p, timeout=60) as r: b = r.read(); return b if raw else json.loads(b)


def up():
    try: get("/system_stats"); return True
    except OSError: return False


def upload(f):
    b = uuid.uuid4().hex; name = "mash_" + uuid.uuid5(uuid.NAMESPACE_URL, HERE).hex[:8] + "_" + os.path.relpath(f, HERE).replace(os.sep, "_")
    body = f'--{b}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{b}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + open(f, "rb").read() + f"\r\n--{b}--\r\n".encode()
    with urllib.request.urlopen(urllib.request.Request(URL + "/upload/image", body, {"Content-Type": "multipart/form-data; boundary=" + b}), timeout=120) as r: return json.loads(r.read())["name"]


def run(job):
    g = job["graph"]
    for n, f in job["needs"]: g[n]["inputs"]["image"] = upload(os.path.join(HERE, f))
    try:
        with urllib.request.urlopen(urllib.request.Request(URL + "/prompt", json.dumps({"prompt": g}).encode(), {"Content-Type": "application/json"}), timeout=60) as r: i = json.loads(r.read())["prompt_id"]
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode("utf8", "replace")[:900])
    while True:
        time.sleep(2); h = get("/history/" + i).get(i)
        if not h: continue
        st = h.get("status", {})
        if st.get("status_str") == "error": raise RuntimeError(next((m[1].get("exception_message", "") for m in st.get("messages", []) if m[0] == "execution_error"), "ComfyUI error")[:600])
        fs = [x for o in h.get("outputs", {}).values() for v in o.values() if isinstance(v, list) for x in v if isinstance(x, dict) and "filename" in x]
        if fs: return get("/view?" + urllib.parse.urlencode({k: fs[0].get(k, "") for k in ("filename", "subfolder", "type")}), True)
        if st.get("completed"): raise RuntimeError("ComfyUI finished without a file")


def used(kinds):
    J = [json.load(open(f, encoding="utf8")) for f in sorted(glob.glob(HERE + "/jobs/*.json"))]; return {v for j in J if j["kind"] in kinds for n in j["graph"].values() for k, v in n["inputs"].items() if k in ("unet_name", "clip_name", "vae_name", "lora_name", "ckpt_name")}


def missing(kinds):
    have = set()
    for d in ("diffusion_models", "text_encoders", "vae", "loras", "checkpoints"):
        try: have |= {os.path.basename(x.replace("\\", "/")) for x in get("/models/" + d)}
        except OSError: pass
    return sorted(used(kinds) - have)


def main():
    a = sys.argv[1:] or ["pictures"]; kinds = {"pictures": ("cast", "place", "frame"), "clips": ("clip",), "models": ("cast", "place", "frame", "clip")}.get(a[0])
    if not kinds: return print(__doc__)
    if not up() and shutil.which("comfy"): print("starting ComfyUI ..."); subprocess.run([shutil.which("comfy"), "launch", "--background"]); [time.sleep(3) for _ in range(30) if not up()]
    if not up(): return print("ComfyUI is not running. Open ComfyUI, wait until it is ready, then double-click this file again.")
    miss = missing(kinds)
    if miss or a[0] == "models":
        if not miss: return print("All models are there.")
        print("ComfyUI still needs these files. Nothing was downloaded.\n"); known = [m for m in miss if m in MODELS]
        for m in miss: d, gb, u = MODELS.get(m, ("checkpoints", 0, "unknown source")); print(f"  {m}\n     {gb} GB, goes to ComfyUI/models/{d}\n     {u}\n")
        return print(f"Together {sum(MODELS[m][1] for m in known):.1f} GB. Check that the disk has this much free.")
    J = [(f, json.load(open(f, encoding="utf8"))) for f in sorted(glob.glob(HERE + "/jobs/*.json"))]; J = [(f, j) for f, j in J if j["kind"] in kinds and (len(a) < 2 or any(int(x) == int(re.findall(r"\d+", os.path.basename(j["out"]))[0]) for x in a[1:] if re.search(r"\d", os.path.basename(j["out"]))))]
    todo = [j for _, j in J if not os.path.exists(os.path.join(HERE, j["out"]))]; print(f"{len(J) - len(todo)} ready, {len(todo)} to make"); t0 = time.time(); bad = 0
    for i, j in enumerate(todo):
        if any(not os.path.exists(os.path.join(HERE, f)) for _, f in j["needs"]): print("  waits for", [f for _, f in j["needs"]], "->", j["out"]); bad += 1; continue
        t = time.time()
        try: b = run(j)
        except Exception as e:
            print(f"  FAILED {j['out']}: {e}"); bad += 1
            if not up(): return print("ComfyUI stopped, most often because memory ran out. Close other programs, start ComfyUI and double-click again: it goes on where it was.")
            continue
        o = os.path.join(HERE, j["out"]); open(o + ".part", "wb").write(b); os.replace(o + ".part", o); left = (time.time() - t0) / (i + 1) * (len(todo) - i - 1); print(f"  {j['out']}  {time.time() - t:.0f} s   about {left / 60:.0f} min left", flush=True)
    print("done." if not bad else f"{bad} not made. Start again to retry.", "Now look at the pictures. Delete one you do not like and start again: only that one is made anew (change its seed or words first)." if a[0] == "pictures" else "")


if __name__ == "__main__": main()
