#!/usr/bin/env python3
"""Gera as tabelas do documento de mudancas a partir dos tres modelos SysADL.

Uso: python3 gerar-tabelas.py   (ou `make tabelas`)
Escreve tabelas/*.tex. Nao editar esses arquivos a mao.
Identificadores saem etiquetados por versao (\\ida = Entrega 1, \\idb = Entrega 2,
\\idf = Final); verificar.py confere cada um contra o modelo da versao.
"""
import re
import subprocess
from collections import Counter
from pathlib import Path

import modelo

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
SAIDA = AQUI / "tabelas"
SAIDA.mkdir(exist_ok=True)
FONTE = r"\fonte{Elaborado pelos autores (2026).}"
CAB = "% GERADO por gerar-tabelas.py a partir dos modelos SysADL. Nao editar a mao.\n"
TAG = {"e1": "a", "e2": "b", "fin": "f", "f": "f"}

E1, E2, F = (modelo.carregar(k) for k in ("e1", "e2", "fin"))


# ------------------------------------------------------------------ helpers
def i(v, nome):
    return r"\id%s{%s}" % (TAG[v], nome)


def il(v, nomes, sep=", "):
    return sep.join(i(v, n) for n in nomes) if nomes else "---"


def rq(v, num):
    return r"\rq%s{%s}" % (TAG[v], num)


def tabela(arq, caption, label, larguras, cols, linhas):
    spec = "|" + "|".join(r">{\raggedright\arraybackslash}p{%s\textwidth}" % w for w in larguras) + "|"
    cab = " & ".join(r"\cab{%s}" % c for c in cols)
    o = [CAB + r"\begin{tabelaabnt}", r"\begin{longtable}{%s}" % spec,
         r"\caption{%s}\label{%s}\\" % (caption, label), r"\hline", r"\cabtab %s \\ \hline" % cab,
         r"\endfirsthead", r"\hline", r"\cabtab %s \\ \hline" % cab, r"\endhead", r"\hline", r"\endfoot"]
    for l in linhas:
        if isinstance(l, str):          # linha de grupo
            o.append(r"\grp{%d}{%s} \\ \hline" % (len(cols), l))
        else:
            o.append(" & ".join(l) + r" \\ \hline")
    o += [r"\end{longtable}", r"\end{tabelaabnt}", FONTE, ""]
    (SAIDA / arq).write_text("\n".join(o), encoding="utf-8")


def estr(M):
    """Componentes sem as multiplicidades (a versao final so acrescenta multiplicidades)."""
    return {n: {**c, "pmult": {}, "inst": [(a, b, "", d) for a, b, _, d in c["inst"]]} for n, c in M["comps"].items()}


def ordem(num):
    return [int(x) for x in num.split(".")]


def n_sat(M):
    return sum(1 for r in M["reqs"] if r["sat"])


def curto(nome):                         # EstacionamentoModulos.X -> X
    return nome.split(".")[-1]


def tipo_comp(M, nome):
    c = M["comps"][nome]
    return "Boundary" if c["boundary"] else ("Composto" if c["inst"] else "Simples")


def n_dup_nomes(c):
    cont = Counter(pn for inst in c["inst"] for pn in inst[3])
    return sum(1 for v in cont.values() if v > 1)


def n_dup_bind(c):
    cont = Counter((a, b) for _, _, a, b in c["conn"])
    return sum(1 for v in cont.values() if v > 1)


def paginas(pdf):
    s = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    return re.search(r"Pages:\s+(\d+)", s).group(1)


def commit(trecho):
    """Hash curto do commit cujo assunto contem `trecho` (os hashes mudam se o historico for reescrito)."""
    h = subprocess.run(["git", "log", "-1", "--format=%h", "--grep", trecho], cwd=RAIZ,
                       capture_output=True, text=True, check=True).stdout.strip()
    assert h, trecho
    return h


def base(p):
    return re.sub(r"(IPT|OPT)$", "", p)


# ------------------------------------------------------------ 1. resumo
def resumo():
    def cont(M):
        comps = M["comps"]
        nb = sum(1 for c in comps.values() if c["boundary"])
        nc = sum(1 for c in comps.values() if c["inst"])
        return (len(comps), nb, nc)

    def f(M):
        c, b, cc = cont(M)
        return "%d (%d boundary, %d %s)" % (c, b, cc, "composto" if cc == 1 else "compostos")

    def pc(M):
        return "%d (%d compostas)" % (len(M["portas"]), sum(1 for p in M["portas"].values() if p["composta"]))

    def cn(M):
        return "%d (%d composto)" % (len(M["conectores"]), sum(1 for p in M["conectores"].values() if p["composto"])) \
            if any(p["composto"] for p in M["conectores"].values()) else "%d" % len(M["conectores"])

    def inst(M):
        return "%d conectores, %d delegações" % (
            sum(len(c["conn"]) for c in M["comps"].values()), sum(len(c["deleg"]) for c in M["comps"].values()))

    def rqs(M):
        return "%d (%d com \\textit{satisfied by})" % (len(M["reqs"]), n_sat(M))

    def comp(M):
        if not M["atividades"]:
            return "---"
        return "%d atividades, %d ações, %d restrições" % (
            len(M["atividades"]), len(M["acoes"]), len(M["restricoes"]))

    linhas = [
        ["Data e referência",
         "16/09/2026 (data dos arquivos)",
         "Relatório ``Outubro - 2026''; commit \\texttt{2f6e032} (07/10/2026)",
         "Relatório ``Dezembro - 2026''; árvore de trabalho após o commit \\texttt{%s} (30/11/2026)" % commit("layout legivel")],
        ["Pacotes", *(str(len(M["pacotes"])) for M in (E1, E2, F))],
        ["Componentes (\\textit{component def})", f(E1), f(E2), f(F)],
        ["Definições de porta", pc(E1), pc(E2), pc(F)],
        ["Definições de conector", cn(E1), cn(E2), cn(F)],
        ["Instâncias nas configurações", inst(E1), inst(E2), inst(F)],
        ["Datatypes e enumerações", *("%d e %d" % (len(M["datatypes"]), len(M["enums"])) for M in (E1, E2, F))],
        ["Requisitos", rqs(E1), rqs(E2), rqs(F)],
        ["Visão comportamental", comp(E1), comp(E2), comp(F)],
        ["Alocações (atividade para componente)", *(str(len(M["alocacoes"])) for M in (E1, E2, F))],
        ["Páginas do relatório", "12", "23", paginas(RAIZ / "relatorio" / "main.pdf")],
        ["Nota", "Não consta nas fontes", "9,0", "Ainda não avaliada"],
        ["Feedback do professor",
         "Requisitos bons; IBD com decisões fracas, sem módulos/hierarquia; relatório bom; forte referência ao Midway",
         "Ver seção \\ref{sec:matriz}", "---"],
    ]
    tabela("resumo.tex", "As três versões do projeto", "tab:resumo", [0.24, 0.20, 0.22, 0.21],
           ["Item", "Entrega 1", "Entrega 2", "Final"], linhas)


# ---------------------------------------------------------- 2. E1 -> E2
def pacotes():
    P = [
        ("SysADL.types", "SysADL.types", "SysADL.types", "mantido"),
        ("EstacionamentoSystemPorts", "EstacionamentoPorts", "EstacionamentoPorts", "renomeado (prefixo System retirado; provável)"),
        ("EstacionamentoSystemConnectors", "EstacionamentoConnectors", "EstacionamentoConnectors", "renomeado (provável)"),
        ("EstacionamentoSystemComponents", "EstacionamentoComponents", "EstacionamentoComponents", "renomeado (provável); passou a conter só componentes simples"),
        (None, "EstacionamentoModulos", "EstacionamentoModulos", "adicionado na Entrega 2: módulos e sistema raiz"),
        (None, None, "EstacionamentoComportamento", "adicionado na versão final: visão comportamental"),
    ]
    linhas = []
    for a, b, f, s in P:
        if a:
            assert a in E1["pacotes"]
        if b:
            assert b in E2["pacotes"]
        assert f in F["pacotes"]
        linhas.append([i("e1", a) if a else "---", i("e2", b) if b else "---", i("fin", f), s])
    assert set(E1["pacotes"]) | {p for _, p, _, _ in P if p} | {p for _, _, p, _ in P} >= set(F["pacotes"])
    tabela("pacotes.tex", "Pacotes nas três versões", "tab:pacotes", [0.23, 0.19, 0.22, 0.23],
           ["Entrega 1", "Entrega 2", "Final", "Situação"], linhas)


ORIGEM = {  # componente da Entrega 2 -> (componentes da Entrega 1, grau, observacao)
    "CameraPlacaCP": (["CameraPlacaEntradaCP", "CameraPlacaSaidaCP"], "evidente", "duas definições unificadas em uma, instanciada na entrada e na saída"),
    "CancelaCP": (["CancelaEntradaCP", "CancelaSaidaCP"], "evidente", "unificadas; perdeu as portas de placa e de informações, ficou só com o comando"),
    "SensorVagaCP": (["SensorVagaCP"], "evidente", "mantido; passou a boundary"),
    "GerenciadorVagasCP": (["GerenciadorVagasCP"], "evidente", "mantido; a porta de estatísticas saiu (foi para a administração, provável)"),
    "SensorPassagemCP": ([], "", "novo (requisito %s não tinha componente)" % rq("e1", "1.2.5")),
    "ImpressoraTicketCP": ([], "", "novo"),
    "LeitorQRCodeCP": (["TotemPagamentoCP"], "provável", "parte do totem (porta de leitura do QR Code)"),
    "InterfaceTotemCP": (["TotemPagamentoCP"], "provável", "parte do totem (tela, tarifa e comprovante)"),
    "PainelVagasCP": (["InterfaceUsuarioCP"], "provável", "parte da interface de usuário (exibição de vagas)"),
    "PainelOperadorCP": (["InterfaceUsuarioCP"], "provável", "parte da interface de usuário (estatísticas e comando)"),
    "BancoDadosCP": ([], "", "novo (o relatório da Entrega 1 citava um \\textit{Database} que não estava no modelo)"),
    "ControladorEntradaCP": (["SistemaTicketCP", "GerenciadorEstacionamentoCP"], "provável", "gera o ticket e decide a abertura da cancela de entrada"),
    "ControladorSaidaCP": (["GerenciadorEstacionamentoCP"], "provável", "decide a abertura da cancela de saída"),
    "ControladorPagamentoCP": (["SistemaPagamentoCP"], "provável", "calcula, registra e emite comprovante"),
    "ControladorAdministracaoCP": ([], "", "novo (valida a configuração e gera as estatísticas)"),
    "ModuloEntradaCP": ([], "", "novo: módulo composto"),
    "ModuloSaidaCP": ([], "", "novo: módulo composto"),
    "ModuloPagamentoCP": ([], "", "novo: módulo composto"),
    "ModuloVagasCP": ([], "", "novo: módulo composto"),
    "ModuloAdministracaoCP": ([], "", "novo: módulo composto"),
    "SistemaEstacionamentoCP": (["SistemaDeEstacionamento"], "evidente", "renomeado; agora raiz da hierarquia (continua sem portas)"),
}


def componentes():
    cobertos = set()
    linhas = []
    ordem_e2 = list(E2["comps"])
    for n in ordem_e2:
        a, grau, obs = ORIGEM[n]
        for x in a:
            assert x in E1["comps"], x
            cobertos.add(x)
        orig = il("e1", a, " + ") if a else "---"
        if a:
            orig += " (%s)" % grau
        linhas.append([i("e2", n), tipo_comp(E2, n), orig, obs])
    assert cobertos == set(E1["comps"]), set(E1["comps"]) - cobertos
    assert set(ORIGEM) == set(E2["comps"])
    assert estr(E2) == estr(F)
    tabela("componentes.tex", "Componentes: Entrega 2 e origem provável na Entrega 1", "tab:componentes",
           [0.23, 0.12, 0.26, 0.25], ["Componente (Entrega 2 = Final)", "Tipo", "Origem na Entrega 1", "Observação"], linhas)


def portas_conectores():
    def pares(M):
        return {base(p) for p in M["portas"] if not M["portas"][p]["composta"]}

    p1, p2 = pares(E1), pares(E2)
    for M, ps in ((E1, p1), (E2, p2)):
        for b in ps:
            assert b + "IPT" in M["portas"] and b + "OPT" in M["portas"]
    comp1 = {p for p, d in E1["portas"].items() if d["composta"]}
    comp2 = {p for p, d in E2["portas"].items() if d["composta"]}
    assert not comp1 and comp2 == {"ConsultaSessaoI2O", "ConsultaSessaoO2I"}
    c1, c2 = set(E1["conectores"]), set(E2["conectores"])

    def lst(v, bs):
        return ", ".join(i(v, b) for b in sorted(bs)) if bs else "---"

    linhas = [
        r"Portas simples (pares IPT/OPT, pelo nome-base)",
        ["Removidas", lst("e1", p1 - p2), "%d pares" % len(p1 - p2)],
        ["Adicionadas", lst("e2", p2 - p1), "%d pares" % len(p2 - p1)],
        ["Mantidas", lst("e2", p1 & p2), "%d pares" % len(p1 & p2)],
        "Portas compostas",
        ["Adicionadas", il("e2", sorted(comp2)), "%d" % len(comp2)],
        "Conectores",
        ["Removidos", il("e1", sorted(c1 - c2)), "%d" % len(c1 - c2)],
        ["Adicionados", il("e2", sorted(c2 - c1)), "%d" % len(c2 - c1)],
        ["Mantidos", il("e2", sorted(c1 & c2)), "%d" % len(c1 & c2)],
    ]
    assert E2["portas"] == F["portas"] and E2["conectores"] == F["conectores"]
    tabela("portas-conectores.tex", "Portas e conectores: Entrega 1 para Entrega 2 (Final idêntica à Entrega 2)",
           "tab:portas", [0.14, 0.63, 0.10], ["Situação", "Elementos", "Qtd."], linhas)


def tipos():
    d1, d2 = E1["datatypes"], E2["datatypes"]
    linhas = ["Datatypes"]
    for n in sorted(set(d1) - set(d2)):
        linhas.append([i("e1", n), "removido", "atributos: " + il("e1", d1[n])])
    for n in sorted(set(d2) - set(d1)):
        linhas.append([i("e2", n), "adicionado", "atributos: " + il("e2", d2[n])])
    for n in sorted(set(d1) & set(d2)):
        if d1[n] != d2[n]:
            add = [x for x in d2[n] if x not in d1[n]]
            rem = [x for x in d1[n] if x not in d2[n]]
            partes = []
            if add:
                partes.append("+ " + il("e2", add))
            if rem:
                partes.append("$-$ " + il("e1", rem))
            linhas.append([i("e2", n), "alterado", "; ".join(partes)])
    iguais = sorted(n for n in set(d1) & set(d2) if d1[n] == d2[n])
    linhas.append([il("e2", iguais), "mantidos", "sem mudança de atributos"])
    linhas.append("Enumerações")
    e1, e2 = E1["enums"], E2["enums"]
    for n in sorted(set(e1) - set(e2)):
        linhas.append([i("e1", n), "removida", il("e1", e1[n])])
    for n in sorted(set(e2) - set(e1)):
        linhas.append([i("e2", n), "adicionada", il("e2", e2[n])])
    for n in sorted(set(e1) & set(e2)):
        linhas.append([i("e2", n), "mantida" if e1[n] == e2[n] else "alterada", il("e2", e2[n])])
    assert E2["datatypes"] == F["datatypes"] and E2["enums"] == F["enums"]
    tabela("tipos.tex", "Datatypes e enumerações: Entrega 1 para Entrega 2 (Final idêntica à Entrega 2)",
           "tab:tipos", [0.30, 0.13, 0.44], ["Tipo", "Situação", "Atributos / literais"], linhas)


RENUM = {  # nome -> grau
    "ControleFluxoCatracaFR": ("ControleFluxoCancelaFR", "renomeado (catraca para cancela)"),
    "ValidarTicketFR": ("PersistirDadosFR", "substituído (provável; mesmo número %s, outro assunto)" % rq("e1", "1.6")),
}


def requisitos():
    r1 = {r["nome"]: r for r in E1["reqs"]}
    r2 = {r["nome"]: r for r in E2["reqs"]}
    por_id2 = {r["id"]: r for r in E2["reqs"]}
    linhas = []
    renum = []
    for n, r in r1.items():
        if n in r2 and r2[n]["id"] != r["id"]:
            renum.append((r["id"], r2[n]["id"], n))
    for a, b, n in sorted(renum, key=lambda x: ordem(x[0])):
        linhas.append([i("e2", n), rq("e1", a), rq("e2", b), "renumerado (%s estava livre na Entrega 1)" % rq("e2", "1.3.4")])
    for n, (novo, s) in RENUM.items():
        assert n in r1 and novo in r2
        linhas.append([i("e1", n) + r" \seta{} " + i("e2", novo), rq("e1", r1[n]["id"]), rq("e2", r2[novo]["id"]), s])
    rem = sorted((r for n, r in r1.items() if n not in r2 and n not in RENUM), key=lambda r: ordem(r["id"]))
    for r in rem:
        pai_nome = next(x["nome"] for x in E1["reqs"] if x["id"] == r["pai"])
        if r["nome"] == "RevalidarPagamentoSaidaFR":
            obs = "removido (provável: coberto por %s e %s)" % (rq("e2", "1.2.4"), rq("e2", "2.3"))
        elif pai_nome in r2:
            obs = "removido (provável: absorvido pelo pai %s, %s)" % (rq("e2", r["pai"]), i("e2", pai_nome))
        else:
            obs = "removido"
        linhas.append([i("e1", r["nome"]), rq("e1", r["id"]), "---", obs])
    novos = [r for n, r in r2.items() if n not in r1 and n not in {v[0] for v in RENUM.values()}]
    for r in sorted(novos, key=lambda r: ordem(r["id"])):
        linhas.append([i("e2", r["nome"]), "---", rq("e2", r["id"]), "adicionado"])
    mantidos = [n for n, r in r1.items() if n in r2 and r2[n]["id"] == r["id"] and n not in RENUM]
    assert len(r1) - len(rem) - len(RENUM) - len(renum) == len(mantidos)
    linhas.append(["%d requisitos" % len(mantidos), "igual", "igual", "mantidos com o mesmo número e nome"])
    sat2 = sum(1 for r in E2["reqs"] if r["sat"])
    tabela("requisitos-e1-e2.tex", "Requisitos: mudanças da Entrega 1 para a Entrega 2", "tab:req-e1-e2",
           [0.37, 0.09, 0.09, 0.32], ["Requisito", "ID E1", "ID E2", "Situação"], linhas)
    return len(r1), len(r2), len(mantidos) + len(renum), sat2


def ibd():
    linhas = []
    for v, M in (("e1", E1), ("e2", E2)):
        for n, c in M["comps"].items():
            if not c["inst"]:
                continue
            linhas.append([i(v, n), "E1" if v == "e1" else "E2", str(len(c["inst"])), str(len(c["conn"])),
                           str(len(c["deleg"])), str(len(c["portas"])),
                           "%d / %d" % (n_dup_nomes(c), n_dup_bind(c))])
    assert estr(E2) == estr(F)
    tabela("ibd.tex", "Hierarquia dos componentes compostos (Final idêntica à Entrega 2, a menos das multiplicidades). Repetidos: nomes de porta repetidos entre instâncias / pares de \\textit{bindings} repetidos", "tab:ibd",
           [0.17, 0.08, 0.13, 0.14, 0.14, 0.08, 0.12],
           ["Composto", "Versão", "Instâncias", "Conectores", "Delegações", "Portas", "Repetidos"], linhas)


# ------------------------------------------------------ 3. E2 -> Final
def multiplicidades():
    """Instancias e portas cuja multiplicidade difere da Entrega 2 (so a versao final as declara)."""
    def mu(s):
        return re.sub(r"\s+", "", s).strip("[]").replace(",", "..").replace("-1", "*") if s else "---"

    linhas = ["Instâncias"]
    ni = npt = 0
    for n, c in F["comps"].items():
        antes = {x[0]: x[2] for x in E2["comps"][n]["inst"]}
        for nome, tipo, m, _ in c["inst"]:
            if m and m != antes[nome]:
                linhas.append([i("f", n + "." + nome), mu(antes[nome]), mu(m)])
                ni += 1
    linhas.append("Portas")
    for n, c in F["comps"].items():
        for p, m in c["pmult"].items():
            assert p not in E2["comps"][n]["pmult"]
            linhas.append([i("f", n + "." + p), mu(""), mu(m)])
            npt += 1
    tabela("multiplicidades.tex", "Multiplicidades acrescentadas na versão final", "tab:mult",
           [0.52, 0.18, 0.18], ["Elemento", "Entrega 2", "Final"], linhas)
    return ni, npt


def comportamento():
    mod = {}
    for n, c in F["comps"].items():
        for _, tipo, _, _ in c["inst"]:
            if n.startswith("Modulo"):
                mod[tipo] = n
    linhas = []
    for a, ctrl in F["alocacoes"]:
        acoes = [t for _, t in F["atividades"][a]]
        linhas.append([i("f", a), i("f", ctrl), i("f", mod[ctrl]), il("f", acoes, ", ")])
    assert sum(len(v) for v in F["atividades"].values()) == len(F["acoes"]) == 13
    assert len(F["restricoes"]) == 16 and len(F["alocacoes"]) == len(F["atividades"]) == 5
    tabela("atividades.tex", "Atividades, alocação e ações (versão final)", "tab:atividades",
           [0.17, 0.20, 0.19, 0.30], ["Atividade", "Alocada a", "Módulo", "Ações"], linhas)

    linhas = []
    usadas = set()
    for a, acs in F["atividades"].items():
        for _, t in acs:
            d = F["acoes"][t]
            assert d["post"] in F["restricoes"]
            usadas.add(d["post"])
            pre = ""
            if d["pre"]:
                assert d["pre"] in F["restricoes"]
                usadas.add(d["pre"])
                pre = i("f", d["pre"])
            linhas.append([i("f", t), i("f", a), i("f", d["post"]), pre or "---"])
    assert usadas == set(F["restricoes"]), set(F["restricoes"]) - usadas
    tabela("acoes.tex", "Ações, pós-condições e pré-condições (versão final)", "tab:acoes",
           [0.26, 0.16, 0.27, 0.16], ["Ação", "Atividade", "Pós-condição", "Pré-condição"], linhas)


def rastreabilidade():
    r2 = {r["id"]: r for r in E2["reqs"]}
    rf = {r["id"]: r for r in F["reqs"]}
    assert set(r2) <= set(rf)
    linhas = []
    novos = 0
    for num in sorted(rf, key=ordem):
        b = rf[num]
        a = r2.get(num)
        if a is None:
            novos += 1
            linhas.append([rq("f", num) + " " + i("f", b["nome"]), "(requisito novo)", il("f", [curto(x) for x in b["sat"]])])
            continue
        assert a["nome"] == b["nome"]
        if a["sat"] != b["sat"]:
            ant = il("e2", [curto(x) for x in a["sat"]]) if a["sat"] else "---"
            linhas.append([rq("f", num) + " " + i("f", b["nome"]), ant, il("f", [curto(x) for x in b["sat"]])])
    assert len(linhas) == 7 and novos == 2, (len(linhas), novos)
    comp = sum(1 for r in F["reqs"] if r["sat"])
    tabela("rastreabilidade.tex", "Requisitos cujo \\textit{satisfied by} mudou ou que são novos na versão final",
           "tab:rastr", [0.34, 0.21, 0.32], ["Requisito", "Entrega 2", "Final"], linhas)
    return comp, len(F["reqs"]), [r["id"] for r in F["reqs"] if not r["sat"]]


def diagramas():
    out = subprocess.run(["git", "diff", "--name-status", "2f6e032", "--", "diagramas"],
                         cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    grupos = [("Diagramas de atividade (AD)", "diagramas/AD "), ("Diagramas paramétricos (PD)", "diagramas/PD "),
              ("BDD de comportamento", "diagramas/BDD Comportamento"),
              ("BDDs estruturais", "diagramas/Block Definition"), ("IBDs", "diagramas/Internal Block"),
              ("Diagrama de pacotes", "diagramas/Package"), ("Diagrama de requisitos", "diagramas/Requirements"),
              ("Cópia duplicada do diagrama de requisitos (requesitos/, removida)", "diagramas/requesitos/")]
    linhas = []
    tot = Counter()
    for nome, pre in grupos:
        st = Counter(l.split("\t")[0] for l in out.splitlines() if l.split("\t")[1].startswith(pre))
        linhas.append([nome, str(st["A"]), str(st["M"])])
        tot.update(st)
    assert sum(tot.values()) == len(out.splitlines())
    linhas.append([r"\cab{Total}", str(tot["A"]), str(tot["M"])])
    tabela("diagramas.tex", "Arquivos SVG em \\texttt{diagramas/} desde a Entrega 2 (\\texttt{git diff} contra \\texttt{2f6e032})",
           "tab:diagramas", [0.50, 0.14, 0.16], ["Grupo", "Novos", "Alterados"], linhas)
    return tot


def relatorio():
    rel = RAIZ / "relatorio"
    tabs = sorted((rel / "secoes").glob("tab-*.tex"))
    nsec = len(list((rel / "secoes").glob("[0-9][0-9]-*.tex")))
    figs = len(list((rel / "figuras").glob("*.pdf")))
    land = sum(p.read_text(encoding="utf-8").count(r"\begin{landscape}") for p in (rel / "secoes").glob("*.tex"))
    return len(tabs), nsec, figs, land


# ----------------------------------------------------------- checklist
def checklist():
    c = E2["comps"]
    cancela = c["CancelaCP"]["portas"]
    assert cancela == [("comandoCancela", "ComandoCancelaIPT")]
    assert len(E1["comps"]["CancelaEntradaCP"]["portas"]) == 3
    insts = [x for m in c.values() for x in m["inst"]]
    assert sum(1 for x in insts if x[1] == "CameraPlacaCP") == 2 and sum(1 for x in insts if x[1] == "CancelaCP") == 2
    ausentes = ["ControladorAcessoCP", "SubsistemaEntrada", "NucleoGestao", "BotaoTicketCP", "LeitorCartaoCP",
                "LeitorCodigoBarrasCP", "InterfoneCP", "Barcode", "BarcodeTotem"]
    for a in ausentes:
        assert a not in E2["tokens"] and a not in F["tokens"], a
    nb = sorted(n for n, x in c.items() if x["boundary"])
    assert len(nb) == 10
    assert "DeteccaoVeiculoIPT" in E2["portas"] and "DeteccaoVeiculoIPT" not in E1["portas"]
    mv = [x for x in c["ModuloVagasCP"]["inst"] if x[0] == "sensorVaga"][0]
    assert mv[2].replace(" ", "") == "[1,-1]"
    assert any(n == "placaParaControleEntrada" and a == "placaLidaEntrada" and b == "placaEntrada"
               for n, _, a, b in c["ModuloEntradaCP"]["conn"])
    assert any(n == "ticketParaImpressora" for n, _, _, _ in c["ModuloEntradaCP"]["conn"])
    assert any(n == "entradaParaBD" for n, _, _, _ in c["SistemaEstacionamentoCP"]["conn"])
    assert any(n == "emergenciaParaSaida" for n, _, _, _ in c["SistemaEstacionamentoCP"]["conn"])
    assert ("comandoEmergenciaOp", "emergenciaAdm") in c["ModuloAdministracaoCP"]["deleg"]
    r2 = {r["id"]: r for r in E2["reqs"]}
    assert r2["1.3.4"]["nome"] == "VisualizarPrecificacaoFR"
    assert r2["1.3.7"]["der"] == ["ControlarEntradaSaidaFR.LiberarSaidaFR"]
    assert r2["1.4.2"]["der"] == ["AtualizarVagasFR"] == {r["id"]: r for r in E1["reqs"]}["1.4.2"]["der"]
    assert r2["1.2.5"]["sat"] == ["EstacionamentoComponents.SensorPassagemCP"]
    assert "ConfiguracaoEstacionamentoCN" in E2["conectores"] and "configuracaoDB" in dict(c["BancoDadosCP"]["portas"])
    assert E2["enums"]["TipoOperacao"] == ["Publico", "Privado"] and "tipoOperacao" in E2["datatypes"]["ConfiguracaoEstacionamento"]
    assert "tipoOperacao" not in E1["datatypes"]["ConfiguracaoEstacionamento"]
    assert E2["enums"]["ComandoCancela"] == ["Abrir", "Fechar"] == [x for x in ["Abrir", "Fechar"]]
    assert E1["enums"]["Comando"] == E2["enums"]["ComandoEmergencia"] == ["Ativar", "Desativar"]
    assert "ConsultaSessaoCN" in E2["conectores"] and not E2["alocacoes"]
    assert "SolicitarPagamento" in E1["datatypes"] and "SolicitarPagamento" not in E2["datatypes"]
    assert "ticket" in E2["datatypes"]["SessaoEstacionamento"]
    d1 = sum(n_dup_nomes(x) for x in E1["comps"].values())
    b1 = sum(n_dup_bind(x) for x in E1["comps"].values())
    assert sum(n_dup_nomes(x) + n_dup_bind(x) for x in E2["comps"].values()) == 0
    sat2 = n_sat(E2)

    OK, PARTE, OUTRA, NAO, ND = "Atendido", "Atendido em parte", "Atendido de outra forma", "Não atendido", "Não determinável"
    L = [
        r"Seção 0 do checklist: modelo $\times$ relatório",
        ["Relatório cita portas que não existem no modelo (\\texttt{pLidaEntrada}, \\texttt{plcLeitura}, \\texttt{outAbrirSai} etc.)", OK,
         "Relatório da Entrega 1: 33 identificadores sem correspondência no modelo; relatório da Entrega 2: 0 (conferido por script)."],
        ["\\textit{Database}, gerenciador de emergência, LED e interface administrativa citados e não modelados", OUTRA,
         "%s é boundary; %s e %s cobrem a administração e a emergência; o relatório da Entrega 2 não cita \\textit{Database} nem LED."
         % (i("e2", "BancoDadosCP"), i("e2", "PainelOperadorCP"), i("e2", "ControladorAdministracaoCP"))],
        ["\\texttt{DeteccaoVeiculoIPT/OPT} citadas na seção 3.2 e inexistentes", OK,
         "%s e %s passaram a existir no modelo." % (i("e2", "DeteccaoVeiculoIPT"), i("e2", "DeteccaoVeiculoOPT"))],
        ["Fluxo de entrada: relatório liga câmera ao sistema de ticket, modelo liga câmera à cancela", OK,
         "Câmera liga ao controlador (%s); a %s só recebe comando." % (i("e2", "placaParaControleEntrada"), i("e2", "CancelaCP"))],
        ["Decidir entre alinhar modelo ao relatório ou relatório ao modelo (regerar tabela 4.4)", OK,
         "Os dois foram refeitos: as tabelas 6 a 11 do relatório da Entrega 2 listam os conectores e delegações do modelo."],
        r"Seção 1: IBD, hierarquia e módulos",
        ["Juntar definições duplicadas de câmera e cancela", OK,
         "Entrega 1: %s; Entrega 2: %s e %s, cada um com duas instâncias."
         % (il("e1", ["CameraPlacaEntradaCP", "CameraPlacaSaidaCP", "CancelaEntradaCP", "CancelaSaidaCP"]), i("e2", "CameraPlacaCP"), i("e2", "CancelaCP"))],
        ["Cancela só recebe comando (sem placa e sem informações)", OK,
         "%s tem uma porta, %s (Entrega 1: três portas)." % (i("e2", "CancelaCP"), i("e2", "comandoCancela"))],
        ["Criar \\texttt{ControladorAcessoCP}", OUTRA,
         "Não existe. %s e %s geram %s e %s (equivalente provável)."
         % (i("e2", "ControladorEntradaCP"), i("e2", "ControladorSaidaCP"), i("e2", "InformacoesEntrada"), i("e2", "InformacoesSaida"))],
        ["Marcar dispositivos como \\textit{boundary}", OK, "%d componentes boundary: %s." % (len(nb), il("e2", nb))],
        ["Compostos \\texttt{SubsistemaEntrada}, \\texttt{SubsistemaSaida}, \\texttt{SubsistemaPagamento}, \\texttt{SubsistemaVagas}, \\texttt{NucleoGestao}", OUTRA,
         "Cinco módulos %s, %s, %s, %s e %s. \\texttt{NucleoGestao} não tem equivalente evidente."
         % tuple(i("e2", n) for n in ("ModuloEntradaCP", "ModuloSaidaCP", "ModuloPagamentoCP", "ModuloVagasCP", "ModuloAdministracaoCP"))],
        ["Portas de fronteira no sistema e \\textit{delegations}", OUTRA,
         "A raiz %s não tem portas; as portas proxy ficam nos módulos (3 por módulo, 15 delegações)." % i("e2", "SistemaEstacionamentoCP")],
        ["Nomes de porta únicos na configuração (sem \\textit{bindings} ambíguos)", OK,
         "Entrega 1: %d nomes de porta repetidos entre instâncias e %d pares de \\textit{bindings} repetidos; Entrega 2: 0 e 0." % (d1, b1)],
        ["Enum \\texttt{Comando \\{Abrir, Fechar\\}}", OUTRA,
         "%s \\{Abrir, Fechar\\}. O \\texttt{Comando \\{Ativar, Desativar\\}} da Entrega 1 virou %s (provável)."
         % (i("e2", "ComandoCancela"), i("e2", "ComandoEmergencia"))],
        r"Seção 2: fluxos incompletos",
        ["Ligar \\texttt{SistemaTicketCP}\\allowbreak.\\texttt{ticketGerado}", OUTRA,
         "Componente removido. O ticket sai de %s para a impressora (%s) e para o banco (%s)."
         % (i("e2", "ControladorEntradaCP"), i("e2", "ticketParaImpressora"), i("e2", "entradaParaBD"))],
        ["Ligar \\texttt{InterfaceUsuarioCP}.\\texttt{comando}", OUTRA,
         "Componente removido. O comando de emergência sai de %s, é delegado a %s e liga à saída por %s."
         % (i("e2", "PainelOperadorCP"), i("e2", "emergenciaAdm"), i("e2", "emergenciaParaSaida"))],
        ["\\texttt{horarioEntrada} do pagamento vir do sistema de ticket, não do totem", OUTRA,
         "%s foi removido; a sessão (com o ticket) vem do banco em %s." % (i("e1", "SolicitarPagamento"), i("e2", "SessaoEstacionamento"))],
        ["\\texttt{ConfiguracaoEstacionamento} com porta e componente", OK,
         "%s, %s e %s do banco." % (i("e2", "ConfiguracaoEstacionamentoIPT"), i("e2", "ControladorAdministracaoCP"), i("e2", "configuracaoDB"))],
        ["Revalidar tolerância na saída (requisitos %s e %s)" % (rq("e1", "1.3.8"), rq("e1", "1.3.9")), OUTRA,
         "%s foi removido; %s, %s e %s cobrem. %s virou %s e deriva de %s."
         % (i("e1", "RevalidarPagamentoSaidaFR"), rq("e2", "1.2.4"), i("e2", "LiberarSaidaFR"), rq("e2", "2.3"),
            i("e1", "CobrarExcedenteToleranciaFR"), rq("e2", "1.3.7"), rq("e2", "1.2.4"))],
        ["Sensor de passagem na cancela (requisito %s)" % rq("e1", "1.2.5"), OK, "%s satisfaz %s." % (i("e2", "SensorPassagemCP"), rq("e2", "1.2.5"))],
        ["Entrada de emergência", OK,
         "%s, requisito %s (%s) e %s." % (i("e2", "ComandoEmergencia"), rq("e2", "1.2.6"), i("e2", "AcionarEmergenciaFR"), i("e2", "PainelOperadorCP"))],
        ["Sensores de vaga com multiplicidade", OK, "%s em %s." % (i("e2", "sensorVaga") + " [1..*]", i("e2", "ModuloVagasCP"))],
        r"Seção 3: requisitos",
        ["Adicionar \\textit{satisfy} de requisito para componente", OK,
         "Entrega 1: 0 requisitos com \\textit{satisfied by}; Entrega 2: %d de %d. Faltavam %s, %s e %s a %s (resolvido na versão final)."
         % (sat2, len(E2["reqs"]), rq("e2", "1.2"), rq("e2", "2.0"), rq("e2", "2.1"), rq("e2", "2.4"))],
        ["Preencher tabela de alocação", ND,
         "O item é ambíguo. Se for a alocação atividade-componente: a Entrega 2 não tem \\textit{allocations} e a versão final tem 5. Se for a tabela requisito $\\times$ componente: existe na Entrega 2 (Tabela 1 do relatório), incompleta."],
        ["Numeração: falta %s" % rq("e2", "1.3.4"), OK, "%s é o requisito %s." % (i("e2", "VisualizarPrecificacaoFR"), rq("e2", "1.3.4"))],
        ["Revisar direção do \\textit{derive} (%s e %s)" % (i("e2", "ExibirVagasFR"), i("e2", "AtualizarVagasFR")), ND,
         "O \\textit{derive} é igual na Entrega 1 e na Entrega 2; não há como saber se foi revisado e mantido."],
        ["NFRs mensuráveis (%s, %s, %s)" % (rq("e1", "2.1"), rq("e1", "2.3"), rq("e1", "2.4")), PARTE,
         "%s (24 h por dia, 7 dias por semana) e %s (2 segundos) já tinham valores na Entrega 1 e os mantêm. %s passou a dizer o que verificar (QR Code único por sessão, revalidar o pagamento na saída) e %s ficou restrito ao totem; os dois seguem qualitativos."
         % (rq("e2", "2.1"), rq("e2", "2.2"), rq("e2", "2.3"), rq("e2", "2.4"))],
        ["Requisito do tipo de operação (%s) refletido em tipo" % rq("e1", "1.1.2"), OK,
         "%s e atributo %s (ausentes na Entrega 1)." % (i("e2", "TipoOperacao"), i("e2", "tipoOperacao"))],
        ["Avaliar perda de ticket, falha de leitura, mensalistas e evasão", ND,
         "Marcado como feito, mas nenhuma versão tem requisito sobre esses temas."],
        ["Definir como o mensalista é identificado na saída", ND,
         "Mensalista não aparece nos modelos; a saída identifica a sessão pela placa (%s)." % rq("e2", "1.2.3")],
        ["Trocar QR Code por código de barras", NAO,
         "Marcado como feito, mas as três versões usam %s, %s e %s. A troca só existe na versão intermediária (não entregue)."
         % (i("e2", "QRCode"), i("e2", "QRCodeIPT"), i("e2", "LeitorQRCodeCP"))],
        ["Novos dispositivos \\texttt{BotaoTicketCP}, \\texttt{LeitorCartaoCP}, \\texttt{LeitorCodigoBarrasCP}, \\texttt{InterfoneCP}", NAO,
         "Nenhum existe na Entrega 2 nem na versão final, coerente com a manutenção do QR Code."],
        r"Seção 4: relatório",
        ["Citar o Midway como estudo de caso e tabela Midway $\\times$ decisão $\\times$ justificativa", NAO,
         "``Midway'' não aparece nos três relatórios nem nos modelos."],
        ["Seção de decisões arquiteturais (contexto, decisão, alternativa)", NAO,
         "Entrega 2: o sumário listava a seção 8, ausente no corpo. Resolvido na versão final (seção 9)."],
        ["Matriz de rastreabilidade requisito $\\times$ componente", OK,
         "Tabela 1 do relatório da Entrega 2 (incompleta: ver seção \\ref{sec:rastr})."],
        ["Um IBD por subsistema e visão geral", OK, "Seção 5 do relatório da Entrega 2: IBD do sistema e cinco IBDs de módulo."],
        ["Unificar texto repetido na seção 3.1", OK,
         "Na Entrega 1, a 3.1 descreve o diagrama de tipos em dois parágrafos; na Entrega 2 vira uma lista de tipos."],
    ]
    tabela("checklist.tex", "Checklist \\texttt{CORRECOES.md} conferido contra a Entrega 2", "tab:checklist",
           [0.34, 0.17, 0.36], ["Item do checklist", "Situação na Entrega 2", "Evidência"], L)
    cont = Counter(l[1] for l in L if not isinstance(l, str))
    return cont, d1, b1


# --------------------------------------------------------------- numeros
def main():
    resumo()
    pacotes()
    componentes()
    portas_conectores()
    tipos()
    r = requisitos()
    ibd()
    mult_i, mult_p = multiplicidades()
    comportamento()
    comp, tot, sem = rastreabilidade()
    assert sem == ["2.0"]
    dg = diagramas()
    nt, ns, nf, land = relatorio()
    cont, d1, b1 = checklist()
    fatos = {
        "req_e1": r[0], "req_e2": r[1], "req_mantidos": r[2], "sat_e2": r[3],
        "sat_f": comp, "req_f": tot, "mult_inst": mult_i, "mult_portas": mult_p, "sem_sat_f": ",".join(sem),
        "svg_novos": dg["A"], "svg_alt": dg["M"],
        "tabs_modelo": nt, "secoes": ns, "figuras": nf, "paisagem": land,
        "chk_ok": cont["Atendido"], "chk_parte": cont["Atendido em parte"], "chk_outra": cont["Atendido de outra forma"],
        "chk_nao": cont["Não atendido"], "chk_nd": cont["Não determinável"],
        "dup_nomes_e1": d1, "dup_bind_e1": b1,
        "hashlayout": commit("layout legivel"),
        "hashcomport": commit("visao comportamental"),
        "paginasfinal": paginas(RAIZ / "relatorio" / "main.pdf"),
        "chk_total": sum(cont.values()),
        "decisoes": len(re.findall(r"(?m)^\d+ & ", (RAIZ / "relatorio" / "secoes" / "09-decisoes.tex").read_text(encoding="utf-8"))),
        "relnaocommit": int(bool(subprocess.run(
            ["git", "status", "--porcelain", "relatorio/main.tex", "relatorio/main.pdf"],
            cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip())),
        "rascunhousado": int(any("\\rascunho{" in p.read_text(encoding="utf-8")
                                for p in (RAIZ / "relatorio" / "secoes").glob("*.tex"))),
    }
    ativo = [l for l in (RAIZ / "relatorio" / "main.tex").read_text(encoding="utf-8").splitlines()
             if l.startswith(r"\newcommand{\rascunho}")]
    fatos["rascunhoativo"] = int(bool(ativo) and "[RASCUNHO" in ativo[0])
    (SAIDA / "fatos.tex").write_text(CAB + "\n".join(
        r"\expandafter\def\csname fato@%s\endcsname{%s}" % (k, v) for k, v in fatos.items()) + "\n", encoding="utf-8")
    print("tabelas geradas em", SAIDA)


if __name__ == "__main__":
    main()
