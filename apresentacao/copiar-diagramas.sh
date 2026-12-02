#!/usr/bin/env bash
# Copia os PNGs da entrega final (../entrega-final/imagens) para img/ e roda gerar-equacoes.py.
# Rode de novo sempre que as imagens ou o modelo mudarem. Requer python3 com PIL (recorte das atividades).
set -euo pipefail
cd "$(dirname "$0")"
ORIGEM="../entrega-final/imagens"
mkdir -p img
rm -f img/*.png img/*.svg

# so as figuras que o deck usa
for f in fig01_requisitos fig02_pacotes fig06_modulos fig06a_componentes fig07_ibd_sistema fig14_ac_entrada fig15_ac_pagamento fig16_ac_saida fig18_validacao; do
  [ -f "$ORIGEM/$f.png" ] || { echo "FALTA: $ORIGEM/$f.png" >&2; exit 1; }
  cp "$ORIGEM/$f.png" "img/$f.png"
  echo "ok  img/$f.png"
done

# Nas atividades, tira a aba de titulo solta no topo e a margem branca (o quadro da atividade ja traz o titulo): o diagrama ocupa mais do slide.
python3 - img/fig14_ac_entrada.png img/fig15_ac_pagamento.png img/fig16_ac_saida.png <<'PY'
import sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
for f in sys.argv[1:]:
    im = Image.open(f).convert("RGB")
    w, h = im.size
    g = im.convert("L").point(lambda p: 255 if p < 245 else 0)
    linhas = [g.crop((0, y, w, y + 1)).getbbox() is not None for y in range(h)]
    y = next(i for i, v in enumerate(linhas) if v)          # topo da aba
    while y < h and linhas[y]: y += 1                       # fim da aba
    while y < h and not linhas[y]: y += 1                   # vao branco: comeco do quadro
    x0, y0, x1, y1 = g.crop((0, y, w, h)).getbbox()
    P = 12
    box = (max(x0 - P, 0), y + y0 - P, min(x1 + P, w), min(y + y1 + P, h))
    im.crop(box).save(f, optimize=True)
    print("ok  %s recortada %s de %dx%d" % (f, box, w, h))
PY

# equacoes, alocacoes, cenarios e contagens do modelo (usados pelo deck)
python3 gerar-equacoes.py
