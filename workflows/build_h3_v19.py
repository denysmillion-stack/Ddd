"""Збирає V19: одна база, один семплер, три зв'язки LoRA.
python3 build_h3_v19.py      -> MiniMaxH3_V19.json (Singularity V2)
python3 build_h3_v19.py v3   -> MiniMaxH3_V19_SingularityV3.json"""
import json, pathlib, sys

V3 = sys.argv[1:] == ["v3"]
BASE = f"Minimax-h3_Singularity_ref2va_{'v3' if V3 else 'v2'}_int8.safetensors"
NAME = "MiniMaxH3_V19_SingularityV3" if V3 else "MiniMaxH3_V19"

HERE = pathlib.Path(__file__).parent
PROMPT = (HERE / "h3_v19_prompt.txt").read_text(encoding="utf-8").strip()
PINK, ORANGE, CYAN, BLUE, VIOLET, YELLOW, GREEN = "#6b1458", "#6b3d05", "#0b4a55", "#173a73", "#3d2475", "#55560c", "#2f5a10"
nodes, links = {}, []


def node(nid, typ, title, pos, size, color, inputs=(), outputs=(), widgets=None, mode=0, cnr="comfy-core"):
    """inputs: (name, type[, прапорці]); 'w' - віджет, 'o' - необов'язковий сокет."""
    ins = []
    for i in inputs:
        flags = i[2] if len(i) > 2 else ""
        ins.append({"label": i[0], "name": i[0], "type": i[1], "link": None,
                    **({"shape": 7} if "o" in flags else {}), **({"widget": {"name": i[0]}} if "w" in flags else {})})
    nodes[nid] = {"id": nid, "type": typ, "pos": list(pos), "size": list(size), "flags": {}, "order": 0, "mode": mode,
                  "properties": {"Node name for S&R": typ, **({"cnr_id": cnr} if cnr else {})}, "inputs": ins,
                  "outputs": [{"label": n, "name": n, "type": t, "links": []} for n, t in outputs],
                  "title": title, "color": color, **({"widgets_values": widgets} if widgets is not None else {})}


def link(src, slot, dst, name):
    di = next(k for k, i in enumerate(nodes[dst]["inputs"]) if i["name"] == name)
    out, inp = nodes[src]["outputs"][slot], nodes[dst]["inputs"][di]
    assert inp["link"] is None, (dst, name)
    inp["link"] = lid = len(links) + 1
    out["links"].append(lid)
    links.append([lid, src, slot, dst, di, out["type"]])


def prim(nid, typ, title, pos, value, color, size=(280, 82)):
    k = "INT" if typ == "PrimitiveInt" else "FLOAT"
    node(nid, typ, title, pos, size, color, [("value", k, "w")], [(k, k)], [value, "fixed"] if k == "INT" else [value])


def math(nid, title, pos, expr, *src, size=(280, 150)):
    names = ["values." + "abcd"[i] for i in range(len(src) + 1)]
    node(nid, "ComfyMathExpression", title, pos, size, CYAN,
         [("expression", "STRING", "w"), ("values", "COMFY_AUTOGROW_V3"), *((n, "FLOAT,INT,BOOLEAN", "o") for n in names)],
         [("FLOAT", "FLOAT"), ("INT", "INT"), ("BOOL", "BOOLEAN")], [expr])
    for s, n in zip(src, names):
        link(s, 0, nid, n)


def lora(nid, title, pos, color, src, name, strength):
    node(nid, "LoraLoaderModelOnly", title, pos, (520, 90), color,
         [("model", "MODEL"), ("lora_name", "COMBO", "w"), ("strength_model", "FLOAT", "w")], [("MODEL", "MODEL")], [name, strength])
    link(src, 0, nid, "model")


def switch(nid, title, pos, typ, cond, on_false, on_true):
    node(nid, "ComfySwitchNode", title, pos, (250, 100), PINK,
         [("switch", "BOOLEAN", "w"), ("on_false", typ, "o"), ("on_true", typ, "o")], [("output", typ)], [False])
    link(cond, 2, nid, "switch"); link(on_false, 0, nid, "on_false"); link(on_true, 0, nid, "on_true")


# ---------- 01 керування ----------
prim(1, "PrimitiveInt", "РЕЖИМ: 1 = ПОРТРЕТ · 2 = БАЛАНС · 3 = РУХ", (60, 90), 2, PINK, (580, 82))
node(2, "PrimitiveStringMultiline", "ПРОМПТ (слово r34l1sm додасться саме)", (60, 220), (580, 360), ORANGE,
     [("value", "STRING", "w")], [("STRING", "STRING")], [PROMPT])
prim(3, "PrimitiveInt", "Seed (fixed · для нового варіанта зміни число)", (60, 625), 944663000358477, ORANGE, (580, 82))
prim(4, "PrimitiveInt", "Кроки режиму 1 (6)", (60, 755), 6, PINK)
prim(5, "PrimitiveInt", "Кроки режимів 2 і 3 (8)", (360, 755), 8, CYAN)
prim(6, "PrimitiveFloat", "Тривалість, сек (11 → 11.54)", (60, 885), 11, YELLOW, (280, 60))
node(7, "ResolutionSelector", "Роздільність (0.98 = 768x1344)", (360, 885), (280, 170), YELLOW,
     [("aspect_ratio", "COMBO", "w"), ("megapixels", "FLOAT", "w"), ("multiple", "INT", "w")],
     [("width", "INT"), ("height", "INT")], ["9:16 (Portrait Widescreen)", 0.98, 32])

# ---------- 02 фото ----------
for nid, x, t, f, m in (
        (11, 700, "Picture 1 · ракурс 3/4 і постать", "c011dc2115bdfb7395d4ea3d903d8255dd531245736bb758526fdd901c3781e1.png", 0),
        (12, 990, "Picture 2 · ОБЛИЧЧЯ крупно", "ee50c99ea64930192d3269d7427f9db73a9299b71c19d8eecc94578f2cbfad55.jpeg", 0),
        (13, 1280, "Picture 3 (вимкнено · Ctrl+M)", "None", 2)):
    node(nid, "LoadImage", t, (x, 90), (270, 380), BLUE, [("image", "COMBO", "w"), ("upload", "IMAGEUPLOAD", "w")],
         [("IMAGE", "IMAGE"), ("MASK", "MASK")], [f, "image"], m)

# ---------- 03 моделі ----------
X = 1610
node(20, "UNETLoader", f"БАЗА · Singularity {'V3' if V3 else 'V2'}", (X, 90), (520, 90), VIOLET,
     [("unet_name", "COMBO", "w"), ("weight_dtype", "COMBO", "w")], [("MODEL", "MODEL")],
     [BASE, "default"])
node(21, "CLIPLoader", "Текст-енкодер", (X, 225), (520, 110), VIOLET,
     [("clip_name", "COMBO", "w"), ("type", "COMBO", "w"), ("device", "COMBO", "ow")], [("CLIP", "CLIP")],
     ["qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "minimax", "default"])
for nid, y, t, f in ((22, 380, "Video VAE", "minimax_h3_video_vae_fp16.safetensors"), (23, 485, "Audio VAE", "minimax_h3_audio_vae_fp32.safetensors")):
    node(nid, "VAELoader", t, (X, y), (520, 60), VIOLET, [("vae_name", "COMBO", "w")], [("VAE", "VAE")], [f])
node(24, "ModelAttentionBackend", "Attention", (X, 590), (520, 60), VIOLET,
     [("model", "MODEL"), ("attention", "COMBO", "w")], [("model", "MODEL")], ["comfy kitchen attention"])
link(20, 0, 24, "model")

# ---------- 04 рецепти режимів ----------
PEOPLE, TURBO = "h3-realism-people-t2v-i2v-r2v.safetensors", "minimax_h3_ref2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors"
lora(30, "РЕЖИМ 1 · швидкість: Turbo v4 EMA (1.0)", (700, 590), PINK, 24, "minimax_h3_turbo_v4_step600_ema.safetensors", 1.0)
lora(31, "РЕЖИМ 1 · шкіра: Realism People (1.0)", (700, 730), PINK, 30, PEOPLE, 1.0)
lora(32, "РЕЖИМИ 2 і 3 · швидкість: Ref2V Turbo 8 (1.0)", (700, 870), CYAN, 24, TURBO, 1.0)
lora(33, "РЕЖИМ 2 · шкіра: Realism People (1.0)", (700, 1010), CYAN, 32, PEOPLE, 1.0)
lora(34, "РЕЖИМ 3 · шкіра: твоя LoRA (0.7)", (700, 1150), ORANGE, 32, "pussy4nus-000035.safetensors", 0.7)
math(40, "режим == 1", (1260, 590), "a == 1", 1, size=(260, 128))
math(41, "режим == 3", (1260, 770), "a == 3", 1, size=(260, 128))
switch(42, "режим 3 чи 2", (1260, 950), "MODEL", 41, 33, 34)
switch(43, "режим 1 чи 2|3", (1260, 1110), "MODEL", 40, 42, 31)

# ---------- 05 генерація (одна на всі режими) ----------
G = 1610
node(50, "MiniMaxH3SigmaShift", "SigmaShift (12 / 3)", (G, 770), (250, 85), VIOLET,
     [("model", "MODEL"), ("shift_video", "FLOAT", "w"), ("shift_audio", "FLOAT", "w")], [("MODEL", "MODEL")], [12, 3])
link(43, 0, 50, "model")
math(51, "Кроки для режиму", (G + 270, 770), "b if a == 1 else c", 1, 4, 5, size=(250, 150))
math(52, "Секунди → кадри (17k+5)", (60, 1100), "max(5, round(a * 24)) + (5 - (max(5, round(a * 24)) % 17)) % 17", 6, size=(280, 128))
node(53, "StringConcatenate", "r34l1sm + промпт (режими 1, 2)", (60, 1290), (280, 160), ORANGE,
     [("string_a", "STRING", "w"), ("string_b", "STRING", "w"), ("delimiter", "STRING", "w")], [("STRING", "STRING")], ["r34l1sm\n\n", "", ""])
link(2, 0, 53, "string_b")
switch(54, "режим 3: без r34l1sm", (375, 1290), "STRING", 41, 53, 2)
node(55, "MiniMaxH3ReferenceToVideo", "H3 · промпт + фото", (700, 1330), (820, 420), ORANGE,
     [("clip", "CLIP"), ("vae", "VAE", "o"), ("audio_vae", "VAE", "o"), ("prompt", "STRING", "w"), ("width", "INT", "w"),
      ("height", "INT", "w"), ("length", "INT", "w"), ("ref_image_size", "COMBO", "w"), ("ref_images", "COMFY_AUTOGROW_V3"),
      *((f"ref_images.ref_image_{i}", "IMAGE", "o") for i in range(4)),
      ("ref_videos", "COMFY_AUTOGROW_V3"), ("ref_videos.ref_video_0", "IMAGE", "o"),
      ("ref_video_audios", "COMFY_AUTOGROW_V3"), ("ref_video_audios.ref_video_audio_0", "AUDIO", "o"),
      ("ref_audios", "COMFY_AUTOGROW_V3"), ("ref_audios.ref_audio_0", "AUDIO", "o")],
     [("positive", "CONDITIONING"), ("LATENT", "LATENT")], ["", 768, 1344, 277, "max"])
for s, sl, n in ((21, 0, "clip"), (22, 0, "vae"), (23, 0, "audio_vae"), (54, 0, "prompt"), (7, 0, "width"), (7, 1, "height"), (52, 1, "length"),
                 (11, 0, "ref_images.ref_image_0"), (12, 0, "ref_images.ref_image_1"), (13, 0, "ref_images.ref_image_2")):
    link(s, sl, 55, n)
node(56, "BasicGuider", "Guider", (G, 910), (250, 60), CYAN, [("model", "MODEL"), ("conditioning", "CONDITIONING")], [("GUIDER", "GUIDER")])
node(57, "BasicScheduler", "Scheduler (simple)", (G + 270, 975), (250, 115), CYAN,
     [("model", "MODEL"), ("scheduler", "COMBO", "w"), ("steps", "INT", "w"), ("denoise", "FLOAT", "w")], [("SIGMAS", "SIGMAS")], ["simple", 8, 1])
node(58, "RandomNoise", "Noise", (G, 1025), (250, 82), CYAN, [("noise_seed", "INT", "w")], [("NOISE", "NOISE")], [0, "fixed"])
node(59, "KSamplerSelect", "Sampler (euler)", (G, 1160), (250, 60), CYAN, [("sampler_name", "COMBO", "w")], [("SAMPLER", "SAMPLER")], ["euler"])
node(60, "SamplerCustomAdvanced", "ГЕНЕРАЦІЯ · один прохід", (G + 270, 1160), (250, 130), GREEN,
     [("noise", "NOISE"), ("guider", "GUIDER"), ("sampler", "SAMPLER"), ("sigmas", "SIGMAS"), ("latent_image", "LATENT")],
     [("output", "LATENT"), ("denoised_output", "LATENT")])
node(61, "VAEDecode", "Декод відео", (G, 1400), (250, 60), CYAN, [("samples", "LATENT"), ("vae", "VAE")], [("IMAGE", "IMAGE")])
node(62, "VAEDecodeAudio", "Декод звуку", (G + 270, 1400), (250, 60), CYAN, [("samples", "LATENT"), ("vae", "VAE")], [("AUDIO", "AUDIO")])
node(63, "VHS_VideoCombine", "ФІНАЛЬНЕ ВІДЕО", (2210, 90), (520, 1200), YELLOW,
     [("images", "IMAGE"), ("audio", "AUDIO", "o"), ("meta_batch", "VHS_BatchManager", "o"), ("vae", "VAE", "o"),
      ("frame_rate", "FLOAT", "w"), ("loop_count", "INT", "w"), ("filename_prefix", "STRING", "w"), ("format", "COMBO", "w"),
      ("pingpong", "BOOLEAN", "w"), ("save_output", "BOOLEAN", "w")], [("Filenames", "VHS_FILENAMES")],
     {"frame_rate": 24, "loop_count": 0, "filename_prefix": "H3_V19_S3" if V3 else "H3_V19", "format": "video/h264-mp4", "pix_fmt": "yuv420p",
      "crf": 17, "save_metadata": False, "trim_to_audio": False, "pingpong": False, "save_output": True}, cnr=None)
for s, sl, d, n in ((50, 0, 56, "model"), (55, 0, 56, "conditioning"), (50, 0, 57, "model"), (51, 1, 57, "steps"), (3, 0, 58, "noise_seed"),
                    (58, 0, 60, "noise"), (56, 0, 60, "guider"), (59, 0, 60, "sampler"), (57, 0, 60, "sigmas"), (55, 1, 60, "latent_image"),
                    (60, 0, 61, "samples"), (22, 0, 61, "vae"), (60, 0, 62, "samples"), (23, 0, 62, "vae"), (61, 0, 63, "images"), (62, 0, 63, "audio")):
    link(s, sl, d, n)

NOTE = """### V19 · один прохід, без апскейлера
- **1 · ПОРТРЕТ** - 6 кроків, найшвидший. Найкраща шкіра, крупне лице, спокійний кадр. Фон м'якший, складний промпт слухає гірше.
- **2 · БАЛАНС** - 8 кроків. Людина говорить у камеру. Починай з нього.
- **3 · РУХ** - 8 кроків + твоя LoRA шкіри. Танець, швидкі руки, складний промпт.

### Правила
- Одна швидка LoRA за раз. Не став Turbo на Turbo.
- Більше 8 кроків не став: ці LoRA вчили на 8, далі картинка стає надто різкою.
- У промпті НЕ пиши glow, dewy, shimmer, flawless, wet skin: одразу масна шкіра. "no oily skin" теж не пиши.
- Шкіру й риси лиця словами не описуй: це сперечається з фото і лице пливе. Шкіру робить LoRA.
- Світло м'яке і спереду. Прожектор згори дає бліки.

### Якщо
- Шкіра надто груба: People 1.0 -> 0.7.
- Швидкий рух змазаний у режимі 1: кроки 8 або режим 3.
- Файл червоний: вибери схожу назву зі списку (People буває як minimax-h3-people, EMA як ..._ema_comfyui).

### Спробувати потім (якщо файли є в списку)
- База: Minimax-h3_Singularity_ref2va_v3_int8. Кращі рух і картинка, але автор сам міряв гіршу схожість з фото. НЕ бери pruned: Turbo v4 EMA на неї не лягає.
- Режими 2 і 3: замість Ref2V Turbo 8 - minimax_h3_ref2v_turbo_fusion_8step_v1.0_comfyui."""
if V3:
    head, tail = NOTE.split("- База: ")
    NOTE = head.replace("### V19 ·", "### V19 на Singularity V3 ·") + tail[tail.index("- Режими 2 і 3"):] + """

### База V3
- Потрібен саме Minimax-h3_Singularity_ref2va_v3_int8. НЕ бери pruned: Turbo v4 EMA на неї не лягає.
- Рух, картинка і звук кращі, але автор сам міряв гіршу схожість з фото і стабільність. Якщо лице пливе, вертайся на V2."""
node(70, "MarkdownNote", "V19 · як користуватись", (60, 1520), (580, 640), GREEN, widgets=[NOTE])

done, order = set(), 0
while len(done) < len(nodes):
    ready = [i for i in nodes if i not in done and all(l[1] in done for l in links if l[3] == i)]
    assert ready, "цикл у графі"
    for i in ready:
        nodes[i]["order"] = order; order += 1
    done |= set(ready)

groups = [("01 // КЕРУВАННЯ", (40, 40, 620, 1200), PINK), ("02 // ФОТО", (680, 40, 890, 450), BLUE), ("03 // МОДЕЛІ", (1590, 40, 560, 630), VIOLET),
          ("04 // РЕЦЕПТИ РЕЖИМІВ", (680, 540, 890, 730), PINK), ("05 // ГЕНЕРАЦІЯ", (1590, 720, 560, 590), GREEN),
          ("06 // ДЕКОД", (1590, 1350, 560, 130), CYAN), ("07 // РЕЗУЛЬТАТ", (2190, 40, 560, 1270), YELLOW)]
wf = {"id": f"0b9f6c3e-5d0b-4d0e-9a4f-18a0c0de00{'20' if V3 else '19'}", "revision": 0, "last_node_id": max(nodes), "last_link_id": len(links),
      "nodes": list(nodes.values()), "links": links,
      "groups": [{"id": i + 1, "title": t, "bounding": [b[0], b[1] - 18, b[2], b[3] + 18], "color": c, "flags": {}} for i, (t, b, c) in enumerate(groups)],
      "config": {}, "extra": {"ds": {"scale": 0.45, "offset": [0, 0]}}, "version": 0.4}
(HERE / f"{NAME}.json").write_text(json.dumps(wf, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(nodes), "nodes", len(links), "links")
