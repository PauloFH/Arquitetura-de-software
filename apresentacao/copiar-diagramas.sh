#!/usr/bin/env bash
# Copia os PNGs da entrega final (../entrega-final/imagens) para img/ e roda gerar-equacoes.py.
# Rode de novo sempre que as imagens ou o modelo mudarem. Requer python3 com PIL (so para a grade da fig06a).
set -euo pipefail
cd "$(dirname "$0")"
ORIGEM="../entrega-final/imagens"
mkdir -p img
rm -f img/*.png img/*.svg

# so as figuras que o deck usa
for f in fig01_requisitos fig02_pacotes fig06_modulos fig07_ibd_sistema fig14_ac_entrada fig15_ac_pagamento fig16_ac_saida fig18_validacao; do
  [ -f "$ORIGEM/$f.png" ] || { echo "FALTA: $ORIGEM/$f.png" >&2; exit 1; }
  cp "$ORIGEM/$f.png" "img/$f.png"
  echo "ok  img/$f.png"
done

# A fig06a (componentes simples) e uma faixa de 16307x413 px (39:1), ilegivel num slide. A grade redistribui a MESMA
# imagem em linhas de no maximo 4300 px (cortes em vaos brancos largos, sem partir nenhum elemento) e remove a faixa vazia entre eles.
python3 - "$ORIGEM/fig06a_componentes.png" img/fig06a_componentes_grade.png <<'PY'
import sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
im = Image.open(sys.argv[1]).convert("RGB")
w, h = im.size
LARG = 4300  # largura maxima de cada linha da grade, em px
Y0, Y1 = 140, h  # abaixo da aba de titulo do diagrama
g = im.crop((0, Y0, w, Y1)).convert("L")
vazia = [g.crop((x, 0, x + 1, g.size[1])).getextrema()[0] >= 250 for x in range(w)]
# vaos: faixas de >= 50 colunas brancas (maiores que o espaco entre letras e entre rotulos)
vaos, ini = [], None
for x in range(w + 1):
    if x < w and vazia[x]:
        ini = x if ini is None else ini
    elif ini is not None:
        if x - ini >= 50: vaos.append((ini + x) // 2)
        ini = None
cortes = [0]
while w - cortes[-1] > LARG:  # corta no ultimo vao que ainda cabe numa linha
    cortes.append(max(v for v in vaos if cortes[-1] < v <= cortes[-1] + LARG))
cortes.append(w)
linhas = [im.crop((a, Y0, b, Y1)) for a, b in zip(cortes, cortes[1:])]
W = max(l.size[0] for l in linhas)
saida = Image.new("RGB", (W, sum(l.size[1] for l in linhas)), "white")
y = 0
for l in linhas:
    saida.paste(l, (0, y)); y += l.size[1]
saida.save(sys.argv[2], optimize=True)
print("ok  %s %dx%d (cortes em x=%s)" % (sys.argv[2], saida.size[0], saida.size[1], cortes[1:-1]))
PY

# equacoes, alocacoes, cenarios e contagens do modelo (usados pelo deck)
python3 gerar-equacoes.py
