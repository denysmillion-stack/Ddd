"""Збирає MiniMaxH3_V18_1.json (3 режими) з нуля. Запуск: python3 build_h3_v18.py"""
import json, pathlib

HERE = pathlib.Path(__file__).parent
PROMPT = (HERE / "h3_v18_prompt.txt").read_text(encoding="utf-8").strip()
PINK, ORANGE, CYAN, BLUE, VIOLET, YELLOW = "#ff2bd6", "#ffa31a", "#00e5ff", "#3d8bff", "#9d6bff", "#f5ff14"
nodes, links = {}, []


def node(nid, typ, title, pos, size, color, inputs=(), outputs=(), widgets=None, mode=0, cnr="comfy-core"):
    """inputs: (name, type) - сокет; (name, type, 'w') - віджет; 'o' у третьому полі - необов'язковий сокет."""
    ins = []
    for i in inputs:
        flags = i[2] if len(i) > 2 else ""
        d = {"label": i[0], "name": i[0], "type": i[1], "link": None}
        if "o" in flags:
            d["shape"] = 7
        if "w" in flags:
            d["widget"] = {"name": i[0]}
        ins.append(d)
    n = {"id": nid, "type": typ, "pos": list(pos), "size": list(size), "flags": {}, "order": 0, "mode": mode,
         "properties": {"Node name for S&R": typ, **({"cnr_id": cnr} if cnr else {})},
         "inputs": ins, "outputs": [{"label": o[0], "name": o[0], "type": o[1], "links": []} for o in outputs],
         "title": title, "color": color}
    if widgets is not None:
        n["widgets_values"] = widgets
    nodes[nid] = n


def link(src, slot, dst, name):
    lid = len(links) + 1
    di = next(k for k, i in enumerate(nodes[dst]["inputs"]) if i["name"] == name)
    out = nodes[src]["outputs"][slot]
    assert nodes[dst]["inputs"][di]["link"] is None, (dst, name)
    nodes[dst]["inputs"][di]["link"] = lid
    out["links"].append(lid)
    links.append([lid, src, slot, dst, di, out["type"]])


def prim(nid, typ, title, pos, value, color, size=(280, 82)):
    k = "INT" if typ == "PrimitiveInt" else "FLOAT"
    node(nid, typ, title, pos, size, color, [("value", k, "w")], [(k, k)],
         [value, "fixed"] if k == "INT" else [value])


def math(nid, title, pos, expr, a, b=None, size=(280, 128)):
    node(nid, "ComfyMathExpression", title, pos, size, CYAN,
         [("expression", "STRING", "w"), ("values", "COMFY_AUTOGROW_V3"),
          ("values.a", "FLOAT,INT,BOOLEAN", "o"), ("values.b", "FLOAT,INT,BOOLEAN", "o")],
         [("FLOAT", "FLOAT"), ("INT", "INT"), ("BOOL", "BOOLEAN")], [expr])
    link(*a, nid, "values.a")
    if b:
        link(*b, nid, "values.b")


# ---------- 01 керування ----------
prim(4001, "PrimitiveInt", "РЕЖИМ: 1 = ШВИДКИЙ · 2 = БАЛАНС · 3 = МАКС", (60, 90), 2, PINK, (580, 82))
node(138, "PrimitiveStringMultiline", "ПРОМПТ", (60, 235), (580, 290), ORANGE,
     [("value", "STRING", "w")], [("STRING", "STRING")], [PROMPT])
prim(129, "PrimitiveInt", "Seed (fixed · для нового варіанта зміни число)", (60, 565), 944663000358477, ORANGE, (580, 82))
prim(981, "PrimitiveInt", "Режим 1: кроки в малому розмірі (4)", (60, 690), 4, PINK)
prim(3028, "PrimitiveInt", "Режим 1: кроки у повному розмірі (4)", (360, 690), 4, PINK)
prim(4004, "PrimitiveInt", "Режим 2: кроки (8)", (60, 815), 8, CYAN)
prim(4005, "PrimitiveInt", "Режим 3: кроки (10)", (360, 815), 10, ORANGE)
prim(132, "PrimitiveFloat", "Тривалість, сек (11 → 11.54)", (60, 940), 11, YELLOW, (280, 60))
prim(3026, "PrimitiveFloat", "Режим 1: малий розмір (0.667)", (360, 940), 0.667, PINK, (280, 60))
node(2003, "ResolutionSelector", "Роздільність (0.98 = 768x1344, не вище)", (60, 1040), (310, 170), YELLOW,
     [("aspect_ratio", "COMBO", "w"), ("megapixels", "FLOAT", "w"), ("multiple", "INT", "w")],
     [("width", "INT"), ("height", "INT")], ["9:16 (Portrait Widescreen)", 0.98, 32])
math(131, "Секунди → кадри (17k+5)", (385, 1040),
     "max(5, round(a * 24)) + (5 - (max(5, round(a * 24)) % 17)) % 17", (132, 0), size=(255, 128))

# ---------- 02 референси ----------
for nid, x, t, f, m in (
        (137, 700, "Picture 1 · ракурс 3/4 і постать", "c011dc2115bdfb7395d4ea3d903d8255dd531245736bb758526fdd901c3781e1.png", 0),
        (723, 990, "Picture 2 · ОБЛИЧЧЯ крупно", "ee50c99ea64930192d3269d7427f9db73a9299b71c19d8eecc94578f2cbfad55.jpeg", 0),
        (727, 1280, "Picture 3 (вимкнено · Ctrl+M)", "None", 2)):
    node(nid, "LoadImage", t, (x, 90), (270, 380), BLUE, [("image", "COMBO", "w"), ("upload", "IMAGEUPLOAD", "w")],
         [("IMAGE", "IMAGE"), ("MASK", "MASK")], [f, "image"], m)

# ---------- 03 моделі ----------
X = 1610
node(1262, "UNETLoader", "MiniMax H3 (PRISM_DMAD)", (X, 90), (560, 90), VIOLET,
     [("unet_name", "COMBO", "w"), ("weight_dtype", "COMBO", "w")], [("MODEL", "MODEL")], ["PRISM_DMAD.safetensors", "default"])
node(128, "CLIPLoader", "Текст-енкодер (Qwen3-VL 32B)", (X, 220), (560, 110), VIOLET,
     [("clip_name", "COMBO", "w"), ("type", "COMBO", "w"), ("device", "COMBO", "ow")], [("CLIP", "CLIP")],
     ["qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "minimax", "default"])
node(119, "VAELoader", "Video VAE (fp16)", (X, 370), (560, 60), VIOLET, [("vae_name", "COMBO", "w")], [("VAE", "VAE")],
     ["minimax_h3_video_vae_fp16.safetensors"])
node(120, "VAELoader", "Audio VAE (fp32)", (X, 470), (560, 60), VIOLET, [("vae_name", "COMBO", "w")], [("VAE", "VAE")],
     ["minimax_h3_audio_vae_fp32.safetensors"])
node(1125, "ModelAttentionBackend", "Attention Backend", (X, 570), (560, 60), VIOLET,
     [("model", "MODEL"), ("attention", "COMBO", "w")], [("model", "MODEL")], ["comfy kitchen attention"])
node(3017, "LoraLoaderModelOnly", "LoRA 1 · кіно (вимкнено · Ctrl+B)", (X, 670), (560, 90), VIOLET,
     [("model", "MODEL"), ("lora_name", "COMBO", "w"), ("strength_model", "FLOAT", "w")], [("MODEL", "MODEL")],
     ["H3电影感V2.safetensors", 0.5], 4)
node(3022, "LoraLoaderModelOnly", "LoRA 2 · текстура шкіри (0.7)", (X, 800), (560, 90), VIOLET,
     [("model", "MODEL"), ("lora_name", "COMBO", "w"), ("strength_model", "FLOAT", "w")], [("MODEL", "MODEL")],
     ["pussy4nus-000035.safetensors", 0.7])
node(1774, "MiniMaxH3SigmaShift", "SigmaShift (12 / 3)", (X, 930), (560, 85), VIOLET,
     [("model", "MODEL"), ("shift_video", "FLOAT", "w"), ("shift_audio", "FLOAT", "w")], [("MODEL", "MODEL")], [12, 3])
node(1775, "BlockSparseAttention", "sol-attn для режимів 1 і 2 (фінальні 3 кроки повні)", (X, 1055), (560, 260), PINK,
     [("model", "MODEL"), ("selection", "COMFY_DYNAMICCOMBO_V3", "w"), ("start_percent", "FLOAT", "w"),
      ("end_percent", "FLOAT", "w"), ("dense_blocks", "STRING", "w"), ("min_tokens", "INT", "w"),
      ("extra_tokens", "INT", "w"), ("sink_conditioning", "COMBO", "w"), ("verbose", "BOOLEAN", "w")],
     [("model", "MODEL")], ["sol-attn", 1.0, 0.1, 0.6, "0-2, 47-49", 12288, 256, "exact_kv_and_rows", False])
node(4050, "LatentUpscaleModelLoader", "Апскейлер латента (тільки режим 1)", (X, 1355), (560, 60), PINK,
     [("model_name", "COMBO", "w")], [("LATENT_UPSCALE_MODEL", "LATENT_UPSCALE_MODEL")], ["h3_upscaler_lms_v0.1_fp32.safetensors"])
for a, b in ((1262, 1125), (1125, 3017), (3017, 3022), (3022, 1774), (1774, 1775)):
    link(a, 0, b, "model")

node(1487, "MiniMaxH3ReferenceToVideo", "H3 · промпт + фото", (60, 1300), (580, 420), ORANGE,
     [("clip", "CLIP"), ("vae", "VAE", "o"), ("audio_vae", "VAE", "o"), ("prompt", "STRING", "w"), ("width", "INT", "w"),
      ("height", "INT", "w"), ("length", "INT", "w"), ("ref_image_size", "COMBO", "w"), ("ref_images", "COMFY_AUTOGROW_V3"),
      ("ref_images.ref_image_0", "IMAGE", "o"), ("ref_images.ref_image_1", "IMAGE", "o"), ("ref_images.ref_image_2", "IMAGE", "o"),
      ("ref_images.ref_image_3", "IMAGE", "o"),
      ("ref_videos", "COMFY_AUTOGROW_V3"), ("ref_videos.ref_video_0", "IMAGE", "o"),
      ("ref_video_audios", "COMFY_AUTOGROW_V3"), ("ref_video_audios.ref_video_audio_0", "AUDIO", "o"),
      ("ref_audios", "COMFY_AUTOGROW_V3"), ("ref_audios.ref_audio_0", "AUDIO", "o")],
     [("positive", "CONDITIONING"), ("LATENT", "LATENT")], ["", 768, 1344, 277, "max"])
for s, sl, n in ((128, 0, "clip"), (119, 0, "vae"), (120, 0, "audio_vae"), (138, 0, "prompt"), (2003, 0, "width"), (2003, 1, "height"),
                 (131, 1, "length"), (137, 0, "ref_images.ref_image_0"), (723, 0, "ref_images.ref_image_1"),
                 (727, 0, "ref_images.ref_image_2")):
    link(s, sl, 1487, n)


def guider(nid, title, pos, model):
    node(nid, "BasicGuider", title, pos, (260, 60), CYAN, [("model", "MODEL"), ("conditioning", "CONDITIONING")], [("GUIDER", "GUIDER")])
    link(model, 0, nid, "model"); link(1487, 0, nid, "conditioning")


def sched(nid, title, pos, model, steps):
    node(nid, "BasicScheduler", title, pos, (260, 115), CYAN,
         [("model", "MODEL"), ("scheduler", "COMBO", "w"), ("steps", "INT", "w"), ("denoise", "FLOAT", "w")],
         [("SIGMAS", "SIGMAS")], ["simple", 8, 1])
    link(model, 0, nid, "model"); link(*steps, nid, "steps")


def noise(nid, title, pos, seed):
    node(nid, "RandomNoise", title, pos, (260, 82), CYAN, [("noise_seed", "INT", "w")], [("NOISE", "NOISE")], [0, "fixed"])
    link(*seed, nid, "noise_seed")


def sampler(nid, title, pos, color, nz, gd, sg, lat):
    node(nid, "SamplerCustomAdvanced", title, pos, (280, 130), color,
         [("noise", "NOISE"), ("guider", "GUIDER"), ("sampler", "SAMPLER"), ("sigmas", "SIGMAS"), ("latent_image", "LATENT")],
         [("output", "LATENT"), ("denoised_output", "LATENT")])
    for s, n in ((nz, "noise"), (gd, "guider"), ((977, 0), "sampler"), (sg, "sigmas"), (lat, "latent_image")):
        link(*s, nid, n)


# ---------- 04 режим 1 ----------
node(977, "KSamplerSelect", "Sampler для всіх режимів (lcm)", (60, 1760), (280, 60), CYAN,
     [("sampler_name", "COMBO", "w")], [("SAMPLER", "SAMPLER")], ["lcm"])
noise(4010, "Noise", (360, 1760), (129, 0))
guider(4011, "Guider · режими 1 і 2", (60, 1860), 1775)
math(4002, "режим == 1", (700, 1000), "a == 1", (4001, 0), size=(260, 128))
math(3029, "1 · усього кроків", (980, 1000), "max(2, a + b)", (981, 0), (3028, 0), (260, 128))
sched(4051, "1 · Scheduler", (1260, 1000), 1775, (3029, 1))
math(4053, "1 · мала ширина", (700, 1170), "max(64, round(a * b / 32) * 32)", (2003, 0), (3026, 0), (260, 128))
math(4054, "1 · мала висота", (980, 1170), "max(64, round(a * b / 32) * 32)", (2003, 1), (3026, 0), (260, 128))
node(4052, "SplitSigmas", "1 · поділ кроків", (1260, 1170), (260, 80), CYAN, [("sigmas", "SIGMAS"), ("step", "INT", "w")],
     [("high_sigmas", "SIGMAS"), ("low_sigmas", "SIGMAS")], [4])
link(4051, 0, 4052, "sigmas"); link(981, 0, 4052, "step")
node(4055, "EmptyMiniMaxH3LatentAV", "1 · порожній малий латент", (700, 1340), (260, 110), CYAN,
     [("width", "INT", "w"), ("height", "INT", "w"), ("length", "INT", "w")], [("LATENT", "LATENT")], [512, 896, 277])
link(4053, 1, 4055, "width"); link(4054, 1, 4055, "height"); link(131, 1, 4055, "length")
sampler(4056, "1a · малий розмір (рух і композиція)", (980, 1340), PINK, (4010, 0), (4011, 0), (4052, 0), (4055, 0))
node(4057, "MiniMaxH3LatentUpscaleWithModel", "1 · апскейл чистого x0", (1280, 1340), (260, 100), PINK,
     [("model", "LATENT_UPSCALE_MODEL"), ("samples", "LATENT"), ("width", "INT", "w"), ("height", "INT", "w")],
     [("LATENT", "LATENT")], [768, 1344])
link(4050, 0, 4057, "model"); link(4056, 1, 4057, "samples"); link(2003, 0, 4057, "width"); link(2003, 1, 4057, "height")
math(4058, "1 · другий seed", (700, 1510), "a + 1", (129, 0), size=(260, 128))
noise(4059, "1 · Noise 2", (980, 1510), (4058, 1))
sampler(4060, "1b · повний розмір (лице і деталі)", (1260, 1510), PINK, (4059, 0), (4011, 0), (4052, 1), (4057, 0))

# ---------- 05 режими 2 і 3 ----------
math(4003, "режим == 2", (700, 1730), "a == 2", (4001, 0), size=(260, 128))
sched(4012, "2 · Scheduler", (980, 1730), 1775, (4004, 0))
sampler(4013, "2 · БАЛАНС: один прохід", (1260, 1730), CYAN, (4010, 0), (4011, 0), (4012, 0), (1487, 1))
guider(4021, "3 · Guider (повна увага)", (700, 1900), 1774)
sched(4022, "3 · Scheduler", (980, 1900), 1774, (4005, 0))
sampler(4023, "3 · МАКС: повна увага на всіх кроках", (1260, 1900), ORANGE, (4010, 0), (4021, 0), (4022, 0), (1487, 1))


# ---------- 06 вибір режиму і декод ----------
def switch(nid, title, pos, cond, on_false, on_true):
    node(nid, "ComfySwitchNode", title, pos, (260, 100), PINK,
         [("switch", "BOOLEAN", "w"), ("on_false", "LATENT", "o"), ("on_true", "LATENT", "o")], [("output", "LATENT")], [False])
    link(cond, 2, nid, "switch"); link(*on_false, nid, "on_false"); link(*on_true, nid, "on_true")


switch(4030, "2 (true) / 3 (false)", (1610, 1520), 4003, (4023, 0), (4013, 0))
switch(4031, "1 (true) / 2|3 (false)", (1910, 1520), 4002, (4030, 0), (4060, 0))
node(948, "VAEDecode", "Декод відео", (1610, 1680), (260, 60), CYAN, [("samples", "LATENT"), ("vae", "VAE")], [("IMAGE", "IMAGE")])
node(980, "VAEDecodeAudio", "Декод звуку", (1910, 1680), (260, 60), CYAN, [("samples", "LATENT"), ("vae", "VAE")], [("AUDIO", "AUDIO")])
link(4031, 0, 948, "samples"); link(119, 0, 948, "vae"); link(4031, 0, 980, "samples"); link(120, 0, 980, "vae")
node(1332, "VHS_VideoCombine", "ФІНАЛЬНЕ ВІДЕО", (2240, 90), (520, 1200), "#ffe03a",
     [("images", "IMAGE"), ("audio", "AUDIO", "o"), ("meta_batch", "VHS_BatchManager", "o"), ("vae", "VAE", "o"),
      ("frame_rate", "FLOAT", "w"), ("loop_count", "INT", "w"), ("filename_prefix", "STRING", "w"), ("format", "COMBO", "w"),
      ("pingpong", "BOOLEAN", "w"), ("save_output", "BOOLEAN", "w")],
     [("Filenames", "VHS_FILENAMES")],
     {"frame_rate": 24, "loop_count": 0, "filename_prefix": "H3_V18_1", "format": "video/h264-mp4", "pix_fmt": "yuv420p",
      "crf": 17, "save_metadata": False, "trim_to_audio": False, "pingpong": False, "save_output": True}, cnr=None)
link(948, 0, 1332, "images"); link(980, 0, 1332, "audio")

NOTE = """### V18 · три режими, поле «РЕЖИМ»
**1 · ШВИДКИЙ** - 4 кроки в 512x896, апскейл латента, 4 кроки в 768x1344. Для проб і вибору seed.
**2 · БАЛАНС** - 8 кроків одразу в 768x1344. Основний.
**3 · МАКС** - 10 кроків, повна увага на кожному. Для фінального рендера.

### Важливо
- Sampler тільки **lcm**: на euler швидкі рухи розмазуються.
- Роздільність **0.98**, не 1.2: вище за рідний розмір моделі.
- Промпт має збігатися з форматом і тривалістю вузлів.
- Picture 2 = крупне лице, Picture 1 = ракурс. Обидва фото однієї людини, коротка сторона близько 1280 px.

### Якщо
- Лице ще пливе в режимі 2: end_percent 0.6 -> 0.4.
- Шкіра блищить або пластикова: LoRA 2 має бути ввімкнена, 0.7 -> 0.8.
- Рух ще змазаний: режим 3, кроки 12.
- Режим 1 міняє лице: малих кроків 3, повних 5."""
node(3027, "MarkdownNote", "V18 · як користуватись", (700, 510), (850, 420), "#a1ff2b", widgets=[NOTE])

# ---------- порядок виконання і збереження ----------
done, order = set(), 0
while len(done) < len(nodes):
    ready = [n for i, n in nodes.items() if i not in done and all(l[1] in done for l in links if l[3] == i)]
    assert ready, "цикл у графі"
    for n in ready:
        n["order"] = order; order += 1
    done |= {n["id"] for n in ready}

groups = [("01 // КЕРУВАННЯ", (40, 40, 620, 1190), PINK), ("02 // РЕФЕРЕНСИ", (680, 40, 890, 450), BLUE),
          ("03 // МОДЕЛІ", (1590, 40, 600, 1395), VIOLET), ("04 // КОНДИЦІЯ + СПІЛЬНЕ", (40, 1250, 620, 690), ORANGE),
          ("05 // РЕЖИМ 1: ШВИДКИЙ", (680, 950, 890, 720), PINK), ("06 // РЕЖИМИ 2 І 3", (680, 1680, 890, 360), CYAN),
          ("07 // ВИБІР + ДЕКОД", (1590, 1470, 600, 290), PINK), ("08 // РЕЗУЛЬТАТ", (2220, 40, 560, 1265), "#ffe03a")]
wf = {"id": "0b9f6c3e-5d0b-4d0e-9a4f-18a0c0de0018", "revision": 0, "last_node_id": max(nodes), "last_link_id": len(links),
      "nodes": list(nodes.values()), "links": links,
      "groups": [{"id": i + 1, "title": t, "bounding": list(b), "color": c, "flags": {}} for i, (t, b, c) in enumerate(groups)],
      "config": {}, "extra": {"ds": {"scale": 0.45, "offset": [0, 0]}}, "version": 0.4}
(HERE / "MiniMaxH3_V18_1.json").write_text(json.dumps(wf, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(nodes), "nodes", len(links), "links")
