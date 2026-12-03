"""Monta o pacote para finalizar no CapCut a partir do que build.py gerou (rode build.py antes)."""
import json, os, re, shutil, subprocess, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OUT, PKG = "out", "out/pacote-capcut"
W, H = 1080, 1920
edl = json.load(open(f"{OUT}/edl.json"))
TOTAL, offsets, SFX = edl["total"], edl["offsets"], edl["sfx"]
shutil.rmtree(PKG, ignore_errors=True)
for d in ("1-video", "2-legendas", "3-artes", "4-efeitos-sonoros/avulsos", "5-fontes"):
    os.makedirs(f"{PKG}/{d}", exist_ok=True)

def run(cmd): subprocess.run(cmd, check=True)
def tc(t):  # 00:00:00.00 (tempo da timeline)
    return f"{int(t//60):02d}:{t%60:05.2f}"

# 1. Vídeo limpo (cortes, zooms e transições; sem legendas, artes ou efeitos) com a voz tratada
run(["ffmpeg", "-v", "error", "-y", "-i", f"{OUT}/cutz.mov", "-t", f"{TOTAL:.3f}",
     "-af", "highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2,loudnorm=I=-15.5:TP=-2:LRA=9",
     "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-r", "30",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
     "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", f"{PKG}/1-video/video_limpo.mp4"])

# 2. Legendas .srt (texto puro) a partir do .ass usado na versão final
def srt_t(t):
    ms = int(round(t * 1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
def ass_t(s):
    h, m, sec = s.split(":"); return int(h) * 3600 + int(m) * 60 + float(sec)
subs, keys = [], []
for line in open(f"{OUT}/legendas.ass", encoding="utf-8"):
    if not line.startswith("Dialogue:") or ",Leg," not in line:
        continue
    parts = line.rstrip("\n").split(",", 9)
    raw = parts[9]
    k = re.search(r"\\fnMB Lora Medium Italic\\fs\d+\}([^{]+)\{", raw)
    text = re.sub(r"\{[^}]*\}", "", raw).strip()
    subs.append((ass_t(parts[1]), ass_t(parts[2]), text)); keys.append(k.group(1) if k else "")
with open(f"{PKG}/2-legendas/legendas.srt", "w", encoding="utf-8") as f:
    for i, (a, b, t) in enumerate(subs, 1):
        f.write(f"{i}\n{srt_t(a)} --> {srt_t(b)}\n{t}\n\n")
with open(f"{PKG}/2-legendas/palavras_em_destaque.txt", "w", encoding="utf-8") as f:
    f.write("Palavras para destacar em Lora itálico (uma por legenda), com o tempo de entrada:\n\n")
    for (a, _, t), k in zip(subs, keys):
        if k: f.write(f"{tc(a)}  {k:<16}  (na legenda: \"{t}\")\n")

# 3. Artes em tela cheia 1080x1920 transparente: é só arrastar para uma faixa de sobreposição em 0,0 e 100%
seg = lambda i: offsets[i]
ARTES = [("01_titulo_gancho.png", "hook.png", 0, 240, 0.0, seg(1)),
         ("02_selo_passo1.png", "selo1.png", None, 250, seg(1), seg(4)),
         ("03_lower_third_nome.png", "lower.png", 30, 560, seg(1) + 0.35, seg(2) - 0.05),
         ("04_selo_passo2.png", "selo2.png", None, 250, seg(4), seg(12)),
         ("05_selo_antes_depois.png", "selo3.png", None, 250, seg(12), TOTAL)]
for name, src, x, y, a, b in ARTES:
    el = Image.open(f"{OUT}/gfx/{src}").convert("RGBA")
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(el, ((W - el.width) // 2 if x is None else x, y))
    canvas.save(f"{PKG}/3-artes/{name}")

# 4. Efeitos: avulsos + uma faixa única já sincronizada (arrastar em 00:00)
NOMES = {"fx_impact": "impacto", "fx_tick": "tick", "fx_riser": "subida_tensao", "fx_whoosh_lr": "whoosh_esq_dir",
         "fx_whoosh_rl": "whoosh_dir_esq", "fx_swish_lr": "swish_esq_dir", "fx_swish_rl": "swish_dir_esq",
         "fx_reveal": "whoosh_revelacao", "fx_sparkle": "brilho", "fx_bell": "sino"}
used = sorted({s[0] for s in SFX})
for n in used:
    shutil.copy(f"{OUT}/{n}.wav", f"{PKG}/4-efeitos-sonoros/avulsos/{NOMES.get(n, n)}.wav")
ins, fc, mix = [], [], []
for k, (n, at, db) in enumerate(SFX):
    ins += ["-i", f"{OUT}/{n}.wav"]; ms = max(0, int(at * 1000))
    fc.append(f"[{k}:a]volume={db}dB,adelay={ms}|{ms},apad=whole_dur={TOTAL:.3f}[s{k}]"); mix.append(f"[s{k}]")
fc.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=longest,atrim=0:{TOTAL:.3f},alimiter=limit=0.89[a]")
run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[a]", "-ar", "48000",
     f"{PKG}/4-efeitos-sonoros/faixa_efeitos_sincronizada.wav"])

# 5. Fontes (licença SIL OFL, podem ser instaladas e distribuídas)
for f in sorted(os.listdir("fonts/static")):
    shutil.copy(f"fonts/static/{f}", f"{PKG}/5-fontes/{f}")
open(f"{PKG}/5-fontes/LICENCA.txt", "w").write("Montserrat (Julieta Ulanovsky) e Lora (Cyreal) são distribuídas sob a SIL Open Font License 1.1: uso livre, inclusive comercial.\n")

# Guia
sfx_rows = "\n".join(f"| {tc(max(0, at))} | {NOMES.get(n, n)} | {db} dB |" for n, at, db in sorted(SFX, key=lambda s: s[1]))
arte_rows = "\n".join(f"| {name} | {tc(a)} | {tc(b)} |" for name, _, _, _, a, b in ARTES)
guia = f"""# Reels Mariana Brumatti · pacote para o CapCut

Duração: {tc(TOTAL)} · 1080×1920 · 30 fps · SDR

## Pastas
- **1-video/video_limpo.mp4**: cortes, zooms e transições prontos, com a voz já tratada. Sem legendas, artes ou efeitos.
- **2-legendas/legendas.srt**: legendas sincronizadas (texto puro).
- **2-legendas/palavras_em_destaque.txt**: qual palavra destacar em cada legenda.
- **3-artes/**: PNGs transparentes em tela cheia (1080×1920), já na posição certa.
- **4-efeitos-sonoros/faixa_efeitos_sincronizada.wav**: todos os efeitos numa faixa só, já no tempo certo.
- **4-efeitos-sonoros/avulsos/**: cada efeito separado, para trocar ou mover.
- **5-fontes/**: Montserrat e Lora. Instale no computador antes de abrir o CapCut.

## Montagem no CapCut (computador)
1. Instale as fontes da pasta 5-fontes (duplo clique em cada arquivo > Instalar) e abra o CapCut.
2. Novo projeto. Importe `video_limpo.mp4` e coloque na faixa principal em 00:00. A proporção fica 9:16.
3. **Legendas:** aba Texto/Legendas > Importar legendas (ou "Legendas locais") > `legendas.srt`.
   - Fonte Montserrat SemiBold, cor creme #F7F0EC, contorno marrom #3A2C2A fino e sombra suave.
   - Tamanho para ocupar no máximo duas linhas. Posição: ~76% da altura (acima da área do nome e dos botões do Reels).
   - Em cada legenda, troque a palavra indicada em `palavras_em_destaque.txt` para **Lora Medium Italic** (um pouco maior).
4. **Artes:** arraste cada PNG da pasta 3-artes para uma faixa de sobreposição. Escala 100%, posição 0,0. Entrada e saída:

| Arte | Entra | Sai |
|---|---|---|
{arte_rows}

   Use uma animação de entrada/saída "Desvanecer" de 0,2 s em cada uma.
5. **Efeitos sonoros:** arraste `faixa_efeitos_sincronizada.wav` para uma faixa de áudio em 00:00. Pronto, todos os efeitos já estão no tempo certo.
   Para ajustar um efeito específico, use os avulsos no lugar da faixa única (tabela abaixo).
6. **Exportar:** 1080p, 30 fps, taxa de bits Recomendada, HDR desligado.

## Efeitos sonoros (tempo na timeline)
| Tempo | Efeito | Volume aplicado |
|---|---|---|
{sfx_rows}

## Cores da identidade
Marrom #3A2C2A · Rosa blush #E8D5CE · Taupe #948B85 · Creme #F7F0EC
"""
open(f"{PKG}/GUIA_CAPCUT.md", "w", encoding="utf-8").write(guia)

zp = f"{OUT}/pacote-capcut-mariana-brumatti.zip"
if os.path.exists(zp): os.remove(zp)
run(["bash", "-c", f"cd {OUT} && zip -qr -X {os.path.basename(zp)} pacote-capcut"])
print("OK", zp, os.path.getsize(zp) // 1_000_000, "MB", len(subs), "legendas", len(SFX), "efeitos")
