#!/usr/bin/env bash
# Copia os SVGs de ../diagramas para img/ com nomes seguros (sem espacos).
# Rode de novo sempre que os SVGs mudarem.
set -euo pipefail
cd "$(dirname "$0")"
ORIGEM="../diagramas"
mkdir -p img

# destino|origem (sem .svg)
MAPA='requisitos|Requirements Diagram
pacotes|Package Diagram
bdd-componentes|Block Definition Diagram (Structural BDD)_4
bdd-modulos|Block Definition Diagram (Structural BDD)_1
ibd-sistema|Internal Block Diagram (Structural IBD)_3
ad-entrada|AD EntradaAC
ad-pagamento|AD PagamentoAC
ad-saida|AD SaidaAC
pd-tarifa|PD CalcularTarifaAN
pd-liberacao-saida|PD VerificarLiberacaoSaidaAN
pd-registrar-saida|PD RegistrarSaidaAN'

while IFS='|' read -r destino origem; do
  [ -f "$ORIGEM/$origem.svg" ] || { echo "FALTA: $ORIGEM/$origem.svg" >&2; exit 1; }
  cp "$ORIGEM/$origem.svg" "img/$destino.svg"
  echo "ok  img/$destino.svg"
done <<< "$MAPA"

# equacoes e contagens do modelo (usadas pelo deck)
python3 gerar-equacoes.py
