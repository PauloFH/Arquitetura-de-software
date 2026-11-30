#!/usr/bin/env python3
"""Extrai equacoes e contagens de ../EstacionamentoSystem.sysadl para equacoes.js.
O deck le window.MODELO (nada de numeros ou equacoes digitados a mao)."""
import json, re, pathlib

aqui = pathlib.Path(__file__).resolve().parent
src = (aqui.parent / "EstacionamentoSystem.sysadl").read_text(encoding="utf-8")

equacoes = {}
for m in re.finditer(r"constraint\s+(\w+)\s*\([^{]*\{\s*equation\s*=\s*(.+?)\s*\}", src, re.S):
    equacoes[m.group(1)] = " ".join(m.group(2).split())

reqs = re.findall(r"^\s*Requirement\s+(\w+)\s*\(\s*([\d.]+)\s*\)", src, re.M)
bloco_req = src[src.index("REQUISITOS"):]
satisfied = len(re.findall(r"^\s*satisfied by\b", bloco_req, re.M))
comps = re.findall(r"^\s*(boundary\s+)?component def (\w+)", src, re.M)
boundary = [n for b, n in comps if b]
controladores = [n for b, n in comps if not b and not n.startswith(("Modulo", "Sistema"))]
modulos = [n for b, n in comps if not b and n.startswith("Modulo")]

contagens = {
    "reqTotal": len(reqs),
    "reqFR": sum(1 for _, i in reqs if i.startswith("1")),
    "reqNFR": sum(1 for _, i in reqs if i.startswith("2")),
    "reqSatisfied": satisfied,
    "pacotes": len(re.findall(r"^package\s+\S+\s*\{", src, re.M)),
    "modulos": len(modulos),
    "controladores": len(controladores),
    "boundary": len(boundary),
    "atividades": len(re.findall(r"activity def\s+\w+", src)),
    "acoes": len(re.findall(r"action def\s+\w+", src)),
    "restricoes": len(equacoes),
}

saida = "// GERADO por gerar-equacoes.py a partir de ../EstacionamentoSystem.sysadl. Nao editar a mao.\n"
saida += "window.MODELO = " + json.dumps({"contagens": contagens, "equacoes": equacoes}, ensure_ascii=False, indent=1) + ";\n"
(aqui / "equacoes.js").write_text(saida, encoding="utf-8")
print(contagens)
for k in ("CalcularTarifaEQ", "VerificarLiberacaoEntradaEQ", "VerificarLiberacaoSaidaEQ", "RegistrarPagamentoEQ", "RegistrarSaidaEQ"):
    assert k in equacoes, k
