"""Stories da Mari, versão com humor: título manuscrito, emojis, zoom no clímax, congelamento final e efeitos cômicos."""
import math, subprocess, sys, numpy as np, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = sys.argv[1] if len(sys.argv) > 1 else "raw/stories/IMG_0530.mov"
OUT = "out/stories_humor.mp4"
W, H, FPS = 1080, 1920, 30
SRC_DUR = 6.77
FREEZE = 1.7
TOTAL = SRC_DUR + FREEZE
NF = int(round(TOTAL * FPS))
BROWN, CREAM, BLUSH = (58, 44, 42), (247, 240, 236), (232, 213, 206)
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# ---------- artes ----------
def caveat(size, wght=700):
    f = ImageFont.truetype("fonts/Caveat.ttf", size)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f

def emoji(ch, px):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((8, 8), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((px, int(px * im.height / im.width)), Image.LANCZOS)

def shadow(im, r=10, op=170):
    a = im.split()[3]; sh = Image.new("RGBA", im.size, BROWN + (0,))
    sh.putalpha(a.point(lambda v: v * op // 255)); sh = sh.filter(ImageFilter.GaussianBlur(r))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 5)); out.alpha_composite(im); return out

def hand_text(lines, size, emo=None, emo_px=96, angle=-4, box=False):
    f = caveat(size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    ws = [tmp.textlength(l, font=f) for l in lines]
    lh = int(size * 1.02)
    w = int(max(ws) + (emo_px + 20 if emo else 0) + 80); h = lh * len(lines) + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if box: d.rounded_rectangle([6, 6, w - 6, h - 6], radius=36, fill=BROWN + (205,), outline=BLUSH + (200,), width=3)
    for i, (l, lw) in enumerate(zip(lines, ws)):
        x = (w - lw - (emo_px + 20 if emo and i == len(lines) - 1 else 0)) / 2
        d.text((x, 20 + i * lh), l, font=f, fill=CREAM, stroke_width=3, stroke_fill=BROWN)
        if emo and i == len(lines) - 1:
            e = emoji(emo, emo_px); im.alpha_composite(e, (int(x + lw + 20), int(20 + i * lh + size * 0.18)))
    return shadow(im).rotate(angle, resample=Image.BICUBIC, expand=True)

HOOK = hand_text(["nem o botox", "escapou da", "inflação"], 88, "😅", 84, angle=-3, box=True)
ENDT = hand_text(["nada é de graça,", "amiga"], 104, "😂", 104, angle=3)
THINK = emoji("🤔", 130)
MONEY = emoji("💸", 120)

# ---------- animação ----------
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def pop(t, t0, dur=0.28):
    """Escala com 'mola': 0 -> 1.15 -> 1."""
    x = (t - t0) / dur
    if x <= 0: return 0
    if x >= 1: return 1
    return 1.15 * math.sin(x * math.pi / 2) if x < 0.6 else 1.15 - 0.15 * (x - 0.6) / 0.4

def zoom_at(t):
    z = 1.0 + 0.10 * ease((t - 3.9) / 0.5)          # aproxima devagar no "é de graça"
    z += 0.14 * ease((t - 5.85) / 0.12)             # soco de zoom no "pagar"
    z += 0.06 * ease((t - SRC_DUR) / FREEZE)        # continua no congelamento
    return z
CX, CY = 560, 860  # entre o rosto da Mari e o da paciente

def shake(t):
    if 5.85 <= t < 6.15:
        k = (6.15 - t) / 0.3; return 10 * k * math.sin(t * 90), 8 * k * math.cos(t * 75)
    return 0, 0

def paste_scaled(canvas, im, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0: return
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
    e = im.resize((w, h), Image.BICUBIC)
    if alpha < 1: e.putalpha(e.split()[3].point(lambda v: int(v * alpha)))
    canvas.alpha_composite(e, (int(cx - w / 2), int(cy - h / 2)))

# ---------- vídeo ----------
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-t", f"{SRC_DUR}", "-vf", f"scale={W}:{H}:flags=lanczos",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-r", str(FPS), "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-c:v", "ffv1", "out/stories_humor_v.mkv"], stdin=subprocess.PIPE)
last = None
for n in range(NF):
    t = n / FPS
    buf = dec.stdout.read(W * H * 3) if t < SRC_DUR else b""
    if len(buf) == W * H * 3: last = Image.frombytes("RGB", (W, H), buf)
    fr = last
    z = zoom_at(t); dx, dy = shake(t)
    cw, ch = W / z, H / z
    x0 = min(max(CX - cw / 2 + dx, 0), W - cw); y0 = min(max(CY - ch / 2 + dy, 0), H - ch)
    img = fr.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
    if t >= SRC_DUR:  # congelado: leve escurecida para o texto final
        k = ease((t - SRC_DUR) / 0.25)
        img.alpha_composite(Image.new("RGBA", (W, H), BROWN + (int(95 * k),)))
    # título manuscrito (some no congelamento)
    if t < SRC_DUR + 0.15:
        a = min(1, (SRC_DUR + 0.15 - t) / 0.15)
        paste_scaled(img, HOOK, 285, 745 + 4 * math.sin(t * 2.2), pop(t, 0.05, 0.35), a)
    # 🤔 no "é de graça"
    if 3.9 <= t < 5.15:
        paste_scaled(img, THINK, 860, 1330, pop(t, 3.95), min(1, (5.15 - t) / 0.12))
    # 💸 voando no "pagar"
    for i, (t0, x, vx) in enumerate([(5.88, 300, -90), (5.98, 790, 110), (6.10, 560, 20)]):
        if t >= t0:
            u = t - t0
            paste_scaled(img, MONEY.rotate(-15 + 15 * i + u * 40 * (1 if i % 2 else -1), expand=True),
                         x + vx * u, 1180 - 420 * u + 120 * u * u, pop(t, t0, 0.22), max(0, 1 - max(0, u - 1.0) / 0.5))
    # texto final
    if t >= SRC_DUR + 0.1:
        paste_scaled(img, ENDT, W / 2, 860, pop(t, SRC_DUR + 0.1, 0.35))
    enc.stdin.write(img.convert("RGB").tobytes())
enc.stdin.close(); enc.wait(); dec.wait()

# ---------- efeitos sonoros ----------
SR = 48000
def tone_env(n, a=0.005, r=0.08):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e

def fx_pop():
    n = int(0.07 * SR); tt = np.arange(n) / SR
    f = 900 * np.exp(-tt * 25) + 260
    return 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 45)

def fx_kaching():
    tt = np.arange(int(1.1 * SR)) / SR
    click = np.random.default_rng(1).normal(0, 1, len(tt)) * np.exp(-tt * 120) * 0.35
    bell = np.zeros_like(tt)
    for f, a in [(2637, 1), (3520, .7), (4186, .5), (5274, .3)]:
        bell += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5.5)
    bell = np.concatenate([np.zeros(int(0.07 * SR)), bell])[:len(tt)]
    return 0.32 * (click + bell * 0.45)

def fx_trombone():
    out = []
    for f, d in [(293.7, .30), (277.2, .30), (261.6, .30), (246.9, .85)]:
        n = int(d * SR); tt = np.arange(n) / SR
        vib = 1 + (0.025 * np.sin(2 * np.pi * 6 * tt) * np.clip(tt / 0.2, 0, 1) if d > .5 else 0)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        s = sum(np.sin(k * ph) / k ** 1.3 for k in range(1, 9))
        out.append(s * tone_env(n, 0.02, 0.06 if d < .5 else 0.25))
    s = np.concatenate(out)
    s = np.convolve(s, np.ones(6) / 6, "same")
    return 0.16 * s / np.abs(s).max()

def fx_whoosh(d=0.25):
    n = int(d * SR); tt = np.arange(n) / SR
    nz = np.random.default_rng(2).normal(0, 1, n); nz = np.convolve(nz, np.ones(14) / 14, "same")
    return 0.25 * nz * np.sin(np.pi * tt / d) ** 2

mix = np.zeros(int(TOTAL * SR) + SR)
def put(sig, at, db=0):
    i = int(at * SR); s = sig * 10 ** (db / 20); mix[i:i + len(s)] += s[:len(mix) - i]
for at in (0.0, 2.40, 3.90, 5.18): put(fx_pop(), at, -6)
put(fx_pop(), 0.05, -3)                 # título
put(fx_whoosh(0.4), 3.75, -8)           # aproximação lenta
put(fx_kaching(), 5.86, -2)             # "pagar"
put(fx_trombone(), SRC_DUR + 0.05, -3)  # congelamento
mix = mix[:int(TOTAL * SR)]
with wave.open("out/stories_humor_fx.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())

# ---------- legendas com "pulo" ----------
K = r"{\fnMB Lora Medium Italic\fs88}"; N = r"{\fnMB Montserrat SemiBold\fs74}"
CAPS = [(0.00, 2.34, f"Só injeção na {K}testa{N}."),
        (2.40, 3.90, "Hoje em dia nem\\Ninjeção na testa"),
        (3.90, 5.10, f"é de {K}graça{N}…"),
        (5.18, SRC_DUR, f"Não, a gente\\Ntem que {K}pagar{N}.")]
def ts(s): return f"0:{int(s // 60):02d}:{s % 60:05.2f}"
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,MB Montserrat SemiBold,74,&H00ECF0F7,&H00ECF0F7,&H002A2C3A,&H782A2C3A,0,0,0,0,100,100,0.5,0,1,3.8,2.5,2,90,90,400,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for a, b, txt in CAPS:
    ass += (f"Dialogue: 0,{ts(a)},{ts(b)},Leg,,0,0,0,,"
            f"{{\\fad(40,60)\\fscx55\\fscy55\\t(0,110,\\fscx112\\fscy112)\\t(110,210,\\fscx100\\fscy100)}}{txt}\n")
open("out/stories_humor.ass", "w", encoding="utf-8").write(ass)

# ---------- final ----------
subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-i", "out/stories_humor_v.mkv", "-i", SRC, "-i", "out/stories_humor_fx.wav",
    "-filter_complex",
    "[0:v]ass=out/stories_humor.ass:fontsdir=fonts,format=yuv420p[v];"
    f"[1:a]atrim=0:{SRC_DUR},highpass=f=90,afftdn=nf=-30,acompressor=threshold=-24dB:ratio=3:attack=8:release=150:makeup=3,"
    f"loudnorm=I=-17:TP=-2:LRA=8,aresample=48000,apad=whole_dur={TOTAL:.3f}[voz];"
    "[2:a]aresample=48000[fx];[voz][fx]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.85[a]",
    "-map", "[v]", "-map", "[a]", "-t", f"{TOTAL:.3f}", "-map_metadata", "-1",
    "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-r", str(FPS),
    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print("OK", OUT, f"{TOTAL:.2f}s")
