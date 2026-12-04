"""Stories da Mari, humor leve e elegante: legenda da fala + uma frase espirituosa no fim, sem efeitos."""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = sys.argv[1] if len(sys.argv) > 1 else "raw/stories/IMG_0530.mov"
OUT = "out/stories_leve.mp4"
W, H, DUR = 1080, 1920, 6.77
BROWN, BLUSH, CREAM = (58, 44, 42), (232, 213, 206), (247, 240, 236)
WIT, WIT_AT = "mas o resultado compensa", 5.75

# frase espirituosa: Lora itálico creme + um emoji
f = ImageFont.truetype("fonts/MB-Lora-MediumItalic.ttf", 58)
ef = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
e = Image.new("RGBA", (160, 160)); ImageDraw.Draw(e).text((8, 8), "✨", font=ef, embedded_color=True)
e = e.crop(e.getbbox()); e = e.resize((52, int(52 * e.height / e.width)), Image.LANCZOS)
tw = ImageDraw.Draw(e).textlength(WIT, font=f)
im = Image.new("RGBA", (W, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
x = (W - tw - 66) / 2
d.text((x, 30), WIT, font=f, fill=CREAM, stroke_width=2, stroke_fill=BROWN)
im.alpha_composite(e, (int(x + tw + 14), 44))
sh = Image.new("RGBA", im.size, BROWN + (0,)); sh.putalpha(im.split()[3].point(lambda v: v * 150 // 255))
out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (0, 4)); out.alpha_composite(im)
out.save("out/stories_leve_wit.png")

K = r"{\fnMB Lora Medium Italic\fs86}"; N = r"{\fnMB Montserrat SemiBold\fs72}"
CAPS = [(0.00, 2.34, f"Só injeção na {K}testa{N}."),
        (2.40, 3.90, "Hoje em dia nem\\Ninjeção na testa"),
        (3.90, 5.10, f"é de {K}graça{N}…"),
        (5.18, DUR, f"Não, a gente\\Ntem que {K}pagar{N}.")]
def ts(s): return f"0:{int(s // 60):02d}:{s % 60:05.2f}"
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,MB Montserrat SemiBold,72,&H00ECF0F7,&H00ECF0F7,&H002A2C3A,&H782A2C3A,0,0,0,0,100,100,0.5,0,1,3.6,2.5,2,90,90,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for a, b, txt in CAPS:
    ass += f"Dialogue: 0,{ts(a)},{ts(b)},Leg,,0,0,0,,{{\\fad(120,80)}}{txt}\n"
open("out/stories_leve.ass", "w", encoding="utf-8").write(ass)

# leve aproximação contínua (2%) + frase entrando suave abaixo da legenda
z = f"(1+0.02*t/{DUR})"
subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-i", SRC, "-loop", "1", "-t", f"{DUR}", "-i", "out/stories_leve_wit.png",
    "-filter_complex",
    f"[0:v]scale={W}:{H}:flags=lanczos,scale=w='2*trunc({W}*{z}/2)':h='2*trunc({H}*{z}/2)':eval=frame,"
    f"crop={W}:{H}:'(iw-{W})/2':'(ih-{H})/2',ass=out/stories_leve.ass:fontsdir=fonts[b];"
    f"[1:v]format=rgba,fade=t=in:st={WIT_AT}:d=0.35:alpha=1[w];"
    f"[b][w]overlay=0:1515:enable='gte(t,{WIT_AT})',format=yuv420p[v];"
    "[0:a]highpass=f=90,afftdn=nf=-30,acompressor=threshold=-24dB:ratio=3:attack=8:release=150:makeup=3,"
    "loudnorm=I=-16:TP=-1.5:LRA=8[a]",
    "-map", "[v]", "-map", "[a]", "-t", f"{DUR}", "-map_metadata", "-1",
    "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-r", "30",
    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT], check=True)
print("OK", OUT)
