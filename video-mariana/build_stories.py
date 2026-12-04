"""Stories da Mari: legenda queimada no vídeo, identidade Mariana Brumatti, área segura dos Stories."""
import subprocess, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "raw/stories/IMG_0530.mov"
OUT = "out/stories_legendado.mp4"
W, H = 1080, 1920
K = r"{\fnMB Lora Medium Italic\fs86}"   # palavra em destaque
N = r"{\fnMB Montserrat SemiBold\fs72}"

# (início, fim, texto) — tempos da transcrição por palavra
CAPS = [
    (0.00, 2.34, f"Só injeção na {K}testa{N}."),
    (2.40, 3.90, "Hoje em dia nem\\Ninjeção na testa"),
    (3.90, 5.10, f"é de {K}graça{N}…"),
    (5.18, 6.77, f"Não, a gente\\Ntem que {K}pagar{N}."),
]

def t(s):
    return f"{int(s // 3600)}:{int(s // 60 % 60):02d}:{s % 60:05.2f}"

ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,MB Montserrat SemiBold,72,&H00ECF0F7,&H00ECF0F7,&H002A2C3A,&H782A2C3A,0,0,0,0,100,100,0.5,0,1,3.6,2.5,2,90,90,400,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for a, b, txt in CAPS:
    ass += f"Dialogue: 0,{t(a)},{t(b)},Leg,,0,0,0,,{{\\fad(90,70)\\fscx92\\fscy92\\t(0,140,\\fscx100\\fscy100)}}{txt}\n"
open("out/stories.ass", "w", encoding="utf-8").write(ass)

# SRT para quem quiser usar a legenda automática/CapCut
import re
def srt(s):
    ms = int(round(s * 1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
with open("out/stories_legendas.srt", "w", encoding="utf-8") as f:
    for i, (a, b, txt) in enumerate(CAPS, 1):
        f.write(f"{i}\n{srt(a)} --> {srt(b)}\n{re.sub(r'{[^}]*}', '', txt).replace(chr(92) + 'N', ' ')}\n\n")

subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-i", SRC,
    "-vf", f"scale={W}:{H}:flags=lanczos,format=yuv420p,ass=out/stories.ass:fontsdir=fonts",
    "-af", "highpass=f=90,afftdn=nf=-30,acompressor=threshold=-24dB:ratio=3:attack=8:release=150:makeup=3,loudnorm=I=-16:TP=-1.5:LRA=8",
    "-map", "0:v:0", "-map", "0:a:0", "-map_metadata", "-1",
    "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-r", "30",
    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT], check=True)
print("OK", OUT)
