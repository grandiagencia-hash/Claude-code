"""Corte TikTok dinâmico: trechos escolhidos, pausas removidas, punch-ins, legenda palavra a palavra, SFX."""
import json, os, re, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

SRC, OUT, W, H, FPS = "raw/proxy.mp4", "out", 1080, 1920, 30
FX = "../video-mariana/out"
FONTS = "../video-mariana/fonts"
WORDS = json.load(open("raw/words.json"))

# (início, fim, zoom, centro x, centro y) — zoom alterna para dar ritmo de "duas câmeras"
PHRASES = [
    (66.00, 73.95, 1.22, 520, 620),   # HOOK: pra algumas pessoas eu sou útil só quando convém
    (46.25, 49.75, 1.00, 540, 960),   # às vezes as pessoas pedem favores pra gente
    (53.10, 54.60, 1.15, 540, 760),   # pedem algo emprestado
    (56.10, 58.85, 1.00, 540, 960),   # mas não têm coragem de convidar a gente pra ir
    (82.75, 88.40, 1.15, 540, 760),   # eu não sou o tipo de pessoa que consegue manter contato sempre
    (93.80, 98.25, 1.00, 540, 960),   # me dá um desânimo absurdo de responder no WhatsApp
    (299.55, 301.50, 1.00, 540, 960), # eu me tornei a pessoa que eu mais temia
    (308.70, 310.50, 1.30, 540, 700), # Prazer, eu.  (punch)
    (164.05, 170.40, 1.00, 540, 960), # mas isso não quer dizer que eu não ame minhas amigas, amo
    (176.25, 178.90, 1.15, 540, 760), # as conquistas delas são as minhas
    (203.15, 209.85, 1.00, 540, 960), # a gente deixa de mandar mensagem... mas pode ser tudo
    (324.40, 329.40, 1.12, 540, 800), # eu chamo as pessoas pra lugares mesmo sabendo que não vão
    (337.10, 341.80, 1.00, 540, 960), # eu quero sua presença mesmo sabendo que você não vai poder ir
]
if os.path.exists("centers.json"):  # centros ajustados à mão após olhar os quadros
    for i, (cx, cy) in json.load(open("centers.json")).items():
        a, b, z, _, _ = PHRASES[int(i)]; PHRASES[int(i)] = (a, b, z, cx, cy)

GAP, PRE, POST = 0.28, 0.07, 0.10
KEY = {"útil", "convém", "favores", "emprestado", "coragem", "convidar", "desânimo", "absurdo", "whatsapp",
       "julgava", "prazer", "eu.", "amo", "conquistas", "minhas", "nada", "tudo", "presença", "sempre"}

def run(c): subprocess.run(c, check=True)

# ---------- 1. subclipes sem pausas ----------
SIL = json.load(open("raw/silences.json"))
NOCUT = {6, 7}  # "me tornei a pessoa que eu mais temia" / "Prazer, eu": fala baixa, manter inteiro
SPEED = 1.10  # leve aceleração, ritmo TikTok
clips = []  # (src_a, src_b, phrase_idx): trecho menos os silêncios reais do áudio
for pi, (a, b, *_ ) in enumerate(PHRASES):
    keep = [[a, b]]
    for s0, s1 in ([] if pi in NOCUT else SIL):
        s0, s1 = s0 + PRE, s1 - PRE   # mantém respiro curto nas bordas
        if s1 - s0 < 0.12: continue
        nk = []
        for ka, kb in keep:
            if s1 <= ka or s0 >= kb: nk.append([ka, kb]); continue
            if s0 > ka: nk.append([ka, s0])
            if s1 < kb: nk.append([s1, kb])
        keep = nk
    for ka, kb in keep:
        if kb - ka > 0.12: clips.append((ka, kb, pi))

os.makedirs(f"{OUT}/seg", exist_ok=True)
off, timeline, offsets = 0.0, [], []
for k, (s, e, pi) in enumerate(clips):
    _, _, z, cx, cy = PHRASES[pi]
    d = e - s
    zw, zh = 2 * round(W * z / 2), 2 * round(H * z / 2)
    x = min(max(round(cx * z - W / 2), 0), zw - W); y = min(max(round(cy * z - H / 2), 0), zh - H)
    vf = f"setpts=PTS/{SPEED},scale={zw}:{zh}:flags=lanczos,crop={W}:{H}:{x}:{y},setsar=1,fps={FPS}"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", SRC, "-t", f"{d:.3f}", "-vf", vf,
         "-af", f"atempo={SPEED},afade=t=in:d=0.012,afade=t=out:st={max(0, d / SPEED - 0.015):.3f}:d=0.015",
         "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-pix_fmt", "yuv420p",
         "-c:a", "pcm_s16le", "-ar", "48000", f"{OUT}/seg/{k:03d}.mov"])
    real = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                          f"{OUT}/seg/{k:03d}.mov"]))
    timeline.append((s, e, off, pi)); offsets.append(off)
    off += real
TOTAL = off
with open(f"{OUT}/list.txt", "w") as f:
    for k in range(len(clips)): f.write(f"file 'seg/{k:03d}.mov'\n")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt", "-c", "copy", f"{OUT}/cut.mov"])

# ---------- 2. legendas palavra a palavra ----------
def to_out(t):
    for s, e, o, _ in timeline:
        if s - 0.001 <= t < e: return o + (t - s)
    return None

items = []
for k, (s, e, o, pi) in enumerate(timeline):
    pa, pb = PHRASES[pi][0], PHRASES[pi][1]
    prev_e = timeline[k - 1][1] if k and timeline[k - 1][3] == pi else pa - 1
    for w in WORDS:
        st = w[0]
        if pa - 0.02 <= st < pb and (s <= st < e or prev_e <= st < s):
            st = max(st, s)  # palavra caiu num silêncio removido: entra no início do próximo trecho
            items.append((o + (st - s) / SPEED, o + (min(max(w[1], st + 0.1), e) - s) / SPEED, w[2].strip(), pi))
items.sort(key=lambda x: x[0])
chunks, cur = [], []
for it in items:
    cur.append(it)
    if len(cur) == 3 or re.search(r"[.,?!]$", it[2]) or it is items[-1] or items[items.index(it) + 1][3] != it[3]:
        chunks.append(cur); cur = []

def ts(t): return f"0:{int(t // 60):02d}:{t % 60:05.2f}"
def clean(wd): return re.sub(r"[.,]$", "", wd).upper().replace("PARA", "PRA") if wd.lower() == "para" else re.sub(r"[.,]$", "", wd).upper()
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,MB Montserrat Bold,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,7,3,2,70,70,640,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for ci, ch in enumerate(chunks):
    a = ch[0][0]; b = chunks[ci + 1][0][0] if ci + 1 < len(chunks) else TOTAL
    b = min(b, ch[-1][1] + 0.6)
    for wi, (wa, wb, wd, _) in enumerate(ch):  # palavra ativa em amarelo
        sa = wa if wi else a
        sb = ch[wi + 1][0] if wi + 1 < len(ch) else b
        parts = []
        for wj, (_, _, w2, _) in enumerate(ch):
            word = clean(w2)
            key = re.sub(r"[^\wà-ú]", "", w2.lower()) in {re.sub(r"[^\wà-ú]", "", k) for k in KEY}
            col = "&H004DE1FF&" if (wj == wi or key) else "&H00FFFFFF&"
            parts.append(f"{{\\c{col}}}{word}")
        pop = "\\fscx80\\fscy80\\t(0,90,\\fscx106\\fscy106)\\t(90,160,\\fscx100\\fscy100)" if wi == 0 else ""
        ass += f"Dialogue: 0,{ts(sa)},{ts(sb)},Cap,,0,0,0,,{{{pop}}}{' '.join(parts)}\n"
open(f"{OUT}/caps.ass", "w", encoding="utf-8").write(ass)

# ---------- 3. texto-gancho no topo (estilo nativo TikTok) ----------
def hook_png(path):
    f = ImageFont.truetype(f"{FONTS}/MB-Montserrat-Bold.ttf", 58)
    ef = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    lines = ["ninguém te convida,", "mas todo mundo te pede favor"]
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    im = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y = 20
    for i, l in enumerate(lines):
        tw = tmp.textlength(l, font=f); extra = 100 if i == 1 else 0
        x0 = (W - tw - extra) / 2 - 26
        d.rounded_rectangle([x0, y, x0 + tw + extra + 52, y + 84], radius=18, fill=(255, 255, 255, 255))
        d.text((x0 + 26, y + 10), l, font=f, fill=(0, 0, 0))
        if i == 1:
            e = Image.new("RGBA", (160, 160)); ImageDraw.Draw(e).text((8, 8), "👀", font=ef, embedded_color=True)
            e = e.crop(e.getbbox()); e = e.resize((84, int(84 * e.height / e.width)), Image.LANCZOS)
            im.alpha_composite(e, (int(x0 + 26 + tw + 10), y + 42 - e.height // 2))
        y += 94
    im.save(path)
hook_png(f"{OUT}/hook.png")
HOOK_END = offsets[1]  # some quando entra o segundo trecho

# ---------- 4. efeitos ----------
fx = []
starts = [timeline[i][2] for i in range(len(timeline)) if i == 0 or timeline[i][3] != timeline[i - 1][3]]
for i, st in enumerate(starts[1:], 1):
    fx.append(("fx_swish_lr" if i % 2 else "fx_swish_rl", st - 0.08, -17))
pz = next(o for s, e, o, pi in timeline if pi == 7)
fx += [("fx_impact", 0.0, -12), ("fx_tick", 0.05, -10), ("fx_impact", pz, -8), ("fx_bell", pz + 0.25, -14)]
last = next(o for s, e, o, pi in timeline if pi == len(PHRASES) - 2)
fx += [("fx_riser", last - 1.6, -20), ("fx_sparkle", TOTAL - 1.2, -16)]
ins, fc, mx = [], [], []
for k, (n, at, db) in enumerate(fx):
    ins += ["-i", f"{FX}/{n}.wav"]; ms = max(0, int(at * 1000))
    fc.append(f"[{k + 2}:a]volume={db}dB,adelay={ms}|{ms}[s{k}]"); mx.append(f"[s{k}]")

# ---------- 5. final ----------
filt = (f"[0:v]ass={OUT}/caps.ass:fontsdir={FONTS}[c];"
        f"[1:v]format=rgba,fade=t=in:st=0:d=0.15:alpha=1,fade=t=out:st={HOOK_END - 0.2:.2f}:d=0.2:alpha=1[h];"
        f"[c][h]overlay=0:210:enable='lt(t,{HOOK_END:.2f})',eq=contrast=1.05:saturation=1.08,format=yuv420p[v];"
        "[0:a]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=6:release=120:makeup=2,"
        "loudnorm=I=-14:TP=-1.5:LRA=7[voz];" + ";".join(fc) + ";"
        f"[voz]{''.join(mx)}amix=inputs={len(mx) + 1}:normalize=0:duration=first,alimiter=limit=0.9[a]")
run(["ffmpeg", "-v", "error", "-y", "-i", f"{OUT}/cut.mov", "-loop", "1", "-t", f"{TOTAL:.3f}", "-i", f"{OUT}/hook.png", *ins,
     "-filter_complex", filt, "-map", "[v]", "-map", "[a]", "-t", f"{TOTAL:.3f}",
     "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-profile:v", "high", "-r", str(FPS),
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
     "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", f"{OUT}/tiktok_final.mp4"])
json.dump({"total": TOTAL, "timeline": timeline}, open(f"{OUT}/edl.json", "w"))
print(f"OK {OUT}/tiktok_final.mp4 {TOTAL:.1f}s {len(clips)} cortes")
