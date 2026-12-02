#!/usr/bin/env python3
"""Extrai equacoes, contagens, alocacoes e cenarios da VERSAO FINAL do projeto
(../entrega-final/EstacionamentoSystemRevisado.sysadl e execution/scenarios.json) para equacoes.js.
O deck le window.MODELO (nada de numeros, nomes ou equacoes digitados a mao). Os asserts abaixo
conferem os valores contra o relatorio final (Relatorio_Arquitetura_Estacionamento.pdf): se o modelo mudar, o script avisa."""
import json, re, pathlib

aqui = pathlib.Path(__file__).resolve().parent
final = aqui.parent / "entrega-final"
src = (final / "EstacionamentoSystemRevisado.sysadl").read_text(encoding="utf-8")

# ---- restricoes (constraint ... { equation = ... })
equacoes = {}
for m in re.finditer(r"^constraint\s+(\w+)\s*\([^{]*\{\s*equation\s*=\s*(.+?)\s*\}", src, re.S | re.M):
    equacoes[m.group(1)] = " ".join(m.group(2).split())

# ---- requisitos: atributos de cada um ficam entre o seu cabecalho e o proximo Requirement
bloco_req = src[src.index("REQUISITOS"):src.index("allocations {")]
partes = re.split(r"^\s*Requirement\s+(\w+)\s*\(\s*([\d.]+)\s*\)", bloco_req, flags=re.M)
reqs = []  # (nome, id, [satisfied by], [derive])
for nome, rid, corpo in zip(partes[1::3], partes[2::3], partes[3::3]):
    sat = [t.strip().split(".")[-1] for s in re.findall(r"satisfied by\s+([^;]+);", corpo) for t in s.split(",")]
    der = [d.strip().split(".")[-1] for d in re.findall(r"^\s*derive\s+([^;]+);", corpo, re.M)]
    reqs.append((nome, rid, sat, der))
derivacoes = {n: d for n, _, _, d in reqs if d}

# ---- componentes
comps = re.findall(r"^\s*(boundary\s+)?component def (\w+)", src, re.M)
boundary = [n for b, n in comps if b]
controladores = [n for b, n in comps if not b and not n.startswith(("Modulo", "Sistema"))]
modulos = [n for b, n in comps if not b and n.startswith("Modulo")]

# ---- cardinalidades das instancias (nome : Tipo [1,N] { ... })
card = {n: int(c) for n, c in re.findall(r"^\s*(\w+)\s*:\s*\w+\s*\[1,(\d+)\]\s*\{", src, re.M)}
# cancelas: instancias EXPLICITAS no SistemaEstacionamentoCP (entrada, entrada2..6 / saida, saida2..6), nao cardinalidade
card["entrada"] = len(re.findall(r"^\s*entrada\d*\s*:\s*ModuloEntradaCP\s*\{", src, re.M))
card["saida"] = len(re.findall(r"^\s*saida\d*\s*:\s*ModuloSaidaCP\s*\{", src, re.M))

# ---- alocacao atividade -> controlador -> modulo
aloc = re.findall(r"^\s*activity\s+(\w+)\s+to\s+(\w+)", src, re.M)
corpo_comp = re.split(r"^\s*(?:boundary\s+)?component def (\w+)", src, flags=re.M)
modulo_de = {}
for nome, corpo in zip(corpo_comp[1::2], corpo_comp[2::2]):
    if nome.startswith("Modulo"):
        for _, tipo in re.findall(r"^\s*(\w+)\s*:\s*(\w+)\s*(?:\[[^\]]*\])?\s*\{", corpo, re.M):
            modulo_de[tipo] = nome
alocacoes = [{"atividade": a, "controlador": c, "modulo": modulo_de[c]} for a, c in aloc]

# ---- cenarios (execution/scenarios.json)
cen = json.loads((final / "execution" / "scenarios.json").read_text(encoding="utf-8"))
lista = next(iter(cen["models"].values()))["scenarios"]
cenarios = []
for s in lista:
    cid, nome = s["name"].split(" ", 1)
    exp = s["expected"]
    cenarios.append({
        "id": cid, "nome": nome,
        "entrada": next(v for k, v in exp.items() if k.endswith("cmdCancelaEntrada")),
        "saida": next(v for k, v in exp.items() if k.endswith("cmdCancelaSaida")),
    })

contagens = {
    "reqTotal": len(reqs),
    "reqFR": sum(1 for _, i, _, _ in reqs if i.startswith("1")),
    "reqNFR": sum(1 for _, i, _, _ in reqs if i.startswith("2")),
    "reqSatisfied": sum(1 for *_, s, _ in reqs if s),
    "reqComRestricao": sum(1 for *_, s, _ in reqs if any(t.endswith("EQ") for t in s)),
    "pacotes": len(re.findall(r"^package\s+\S+\s*\{", src, re.M)),
    "modulos": len(modulos),
    "controladores": len(controladores),
    "boundary": len(boundary),
    "atividades": len(re.findall(r"^activity def\s+\w+", src, re.M)),
    "acoes": len(re.findall(r"^action def\s+\w+", src, re.M)),
    "restricoes": len(equacoes),
    "executaveis": len(re.findall(r"^\s*executable def\s+\w+", src, re.M)),
    "cenarios": len(cenarios),
    "cEntrada": card["entrada"], "cSaida": card["saida"], "cPagamento": card["pagamento"],
    "cSensorVaga": card["sensorVaga"], "cPainelVagas": card["painelVagas"],
}

# ---- conferencia com o relatorio final (Relatorio_Arquitetura_Estacionamento.pdf)
esperado = dict(reqTotal=31, atividades=6, acoes=15, restricoes=19, executaveis=15, cenarios=8,
                cEntrada=6, cSaida=6, cPagamento=4, cSensorVaga=100)
for k, v in esperado.items():
    assert contagens[k] == v, (k, contagens[k], v)
assert len(alocacoes) == 6 and alocacoes[-1] == {"atividade": "MonitorOperacaoAC", "controlador": "MonitorOperacaoCP", "modulo": "ModuloAdministracaoCP"}, alocacoes
assert [(c["entrada"], c["saida"]) for c in cenarios] == [("Abrir", "Abrir"), ("Fechar", "Abrir"), ("Abrir", "Abrir"), ("Abrir", "Fechar"), ("Abrir", "Abrir"), ("Abrir", "Fechar"), ("Abrir", "Abrir"), ("Fechar", "Abrir")]
assert derivacoes == {"ExibirVagasFR": ["AtualizarVagasFR"], "CobrarExcedenteToleranciaFR": ["LiberarSaidaFR"]}, derivacoes
for k in ("CalcularTarifaEQ", "VerificarLiberacaoEntradaEQ", "VerificarLiberacaoSaidaEQ", "RegistrarPagamentoEQ",
          "IdentificarSessaoEQ", "RegistrarSaidaEQ", "AtualizarOcupacaoEQ"):
    assert k in equacoes, k

saida = "// GERADO por gerar-equacoes.py a partir de ../entrega-final/. Nao editar a mao.\n"
saida += "window.MODELO = " + json.dumps(
    {"contagens": contagens, "equacoes": equacoes, "alocacoes": alocacoes, "cenarios": cenarios, "derivacoes": derivacoes},
    ensure_ascii=False, indent=1) + ";\n"
(aqui / "equacoes.js").write_text(saida, encoding="utf-8")
print(contagens)
print(alocacoes)
print(cenarios)
print(derivacoes)
