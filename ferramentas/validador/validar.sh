#!/usr/bin/env bash
# Uso: validar.sh validate <arquivo.sysadl>  |  validar.sh xrefs <arquivo> <linha_ini> <linha_fim>
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
P="${SYSADL_PLUGINS:-/home/paulorh/opt/eclipse-sysadl/plugins}"
CP="$(ls "$P"/*.jar | grep -v source | grep -E 'org\.sysadl[._]|org\.eclipse\.xtext_|org\.eclipse\.xtext\.util|org\.eclipse\.xtext\.xbase\.lib|org\.eclipse\.xtend\.lib|org\.eclipse\.emf\.(ecore|common|ecore\.xmi)_|com\.google\.(guava|inject)_|guava\.failure|jakarta\.inject|javax\.inject|aopalliance|antlr\.runtime_3|log4j|equinox\.common_|core\.runtime_|org\.eclipse\.osgi_|org\.eclipse\.xtext\.common\.types_' | paste -sd:)"
cmd="${1:?validate|xrefs}"; shift
case "$cmd" in
  validate) exec java -cp "$CP" "$DIR/Validate.java" "$@" ;;
  xrefs)    exec java -cp "$CP" "$DIR/XRefs.java" "$@" ;;
  *) echo "uso: validar.sh validate <arq> | xrefs <arq> <ini> <fim>" >&2; exit 2 ;;
esac
