#!/usr/bin/env python3
"""Gera as tabelas do documento de mudancas a partir dos tres modelos SysADL
(Entrega 1, Entrega 2 e versao final = EstacionamentoSystemRevisado.sysadl).

Uso: python3 gerar-tabelas.py   (ou `make tabelas`)
Escreve tabelas/*.tex. Nao editar esses arquivos a mao.
Identificadores saem etiquetados por versao (\\ida = Entrega 1, \\idb = Entrega 2,
\\idf = Final); verificar.py confere cada um contra o modelo da versao.
"""
import json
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
V = AQUI / "versoes"
FINAL_TXT = (V / "final-relatorio.txt").read_text(encoding="utf-8")
CENARIOS = json.loads((V / "final-scenarios.json").read_text(encoding="utf-8"))["models"]["EstacionamentoSystemRevisado.sysadl"]["scenarios"]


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

    def exe(M):
        return str(len(M["executaveis"])) if M["executaveis"] else "---"

    def ds(M):
        return str(sum(len(v) for v in M["datastores"].values())) if M["atividades"] else "---"

    linhas = [
        ["Data e referência",
         "16/09/2026 (data dos arquivos)",
         "Relatório ``Outubro - 2026''; commit \\texttt{2f6e032} (07/10/2026)",
         "Relatório ``Dezembro - 2026''; modelo \\texttt{Estacionamento\\-System\\-Revisado\\-.sysadl}"],
        ["Pacotes", *(str(len(M["pacotes"])) for M in (E1, E2, F))],
        ["Componentes (\\textit{component def})", f(E1), f(E2), f(F)],
        ["Definições de porta", pc(E1), pc(E2), pc(F)],
        ["Definições de conector", cn(E1), cn(E2), cn(F)],
        ["Instâncias nas configurações", inst(E1), inst(E2), inst(F)],
        ["Datatypes e enumerações", *("%d e %d" % (len(M["datatypes"]), len(M["enums"])) for M in (E1, E2, F))],
        ["Requisitos", rqs(E1), rqs(E2), rqs(F)],
        ["Visão comportamental", comp(E1), comp(E2), comp(F)],
        ["\\textit{Datastores}", ds(E1), ds(E2), ds(F)],
        ["Visão de execução (executáveis)", exe(E1), exe(E2), exe(F)],
        ["Alocações (atividade para componente)", *(str(len(M["alocacoes"])) for M in (E1, E2, F))],
        ["Alocações (executável para ação)", *(str(len(M["alocExec"])) if M["alocExec"] else "---" for M in (E1, E2, F))],
        ["Páginas do relatório", "12", "23", paginas(V / "final-relatorio.pdf")],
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
    tabela("componentes.tex", "Componentes da Entrega 2 e origem provável na Entrega 1", "tab:componentes",
           [0.23, 0.12, 0.26, 0.25], ["Componente (Entrega 2)", "Tipo", "Origem na Entrega 1", "Observação"], linhas)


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
    tabela("portas-conectores.tex", "Portas e conectores: Entrega 1 para Entrega 2",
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
    tabela("tipos.tex", "Datatypes e enumerações: Entrega 1 para Entrega 2",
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
    tabela("ibd.tex", "Hierarquia dos componentes compostos na Entrega 1 e na Entrega 2. Repetidos: nomes de porta repetidos entre instâncias / pares de \\textit{bindings} repetidos", "tab:ibd",
           [0.17, 0.08, 0.13, 0.14, 0.14, 0.08, 0.12],
           ["Composto", "Versão", "Instâncias", "Conectores", "Delegações", "Portas", "Repetidos"], linhas)


# ------------------------------------------------------ 3. E2 -> Final
def mu(m):
    return re.sub(r"\s+", "", m).strip("[]").replace(",", "..").replace("-1", "*") if m else "---"


def celula(rem, add):
    """Celula com o que saiu ($-$) e o que entrou (+)."""
    p = []
    if rem:
        p.append("$-$ " + ", ".join(rem))
    if add:
        p.append("+ " + ", ".join(add))
    return r"\newline ".join(p) if p else "---"


def estrutura():
    """Diferencas estruturais Entrega 2 -> Final (so o que o modelo declara)."""
    def par(titulo, a, b):
        rem, add = sorted(set(a) - set(b)), sorted(set(b) - set(a))
        return [titulo, il("e2", rem), il("fin", add), "%d / %d" % (len(rem), len(add))]

    linhas = ["Definições",
              par("Pacotes", E2["pacotes"], F["pacotes"]),
              par("Componentes (\\textit{component def})", E2["comps"], F["comps"]),
              par("Definições de porta", E2["portas"], F["portas"]),
              par("Definições de conector", E2["conectores"], F["conectores"]),
              par("Datatypes", E2["datatypes"], F["datatypes"]),
              par("Enumerações", E2["enums"], F["enums"]),
              "Datatypes alterados (atributos)"]
    nalt = 0
    for n in F["datatypes"]:
        if n in E2["datatypes"] and E2["datatypes"][n] != F["datatypes"][n]:
            a, b = E2["datatypes"][n], F["datatypes"][n]
            rem, add = [x for x in a if x not in b], [x for x in b if x not in a]
            linhas.append([i("fin", n), il("e2", rem), il("fin", add), "%d / %d" % (len(rem), len(add))])
            nalt += 1
    assert E2["enums"] == F["enums"]
    linhas.append("Requisitos")
    rf = {r["id"]: r for r in F["reqs"]}
    r2 = {r["id"]: r for r in E2["reqs"]}
    assert set(r2) <= set(rf)
    novos = [rf[k] for k in sorted(set(rf) - set(r2), key=ordem)]
    assert not (set(r2) - set(rf))
    linhas.append(["Requisitos novos", "---", ", ".join(rq("fin", r["id"]) + " " + i("fin", r["nome"]) for r in novos),
                   "0 / %d" % len(novos)])
    tabela("estrutura.tex", "Diferenças estruturais da Entrega 2 para a versão final (extraídas dos modelos)", "tab:estrutura",
           [0.25, 0.25, 0.30, 0.10], ["Elemento", "Removidos (Entrega 2)", "Adicionados (Final)", "$-$ / +"], linhas)
    return nalt, len(novos)


def faixas(v, itens):
    """itens = [(nome, tipo ou None)]. Junta base2..baseN (N >= 3, todos presentes) em "base2 a baseN"; sem isso a
    linha da raiz (cancelas 2 a 6) passa de uma pagina e o longtable corta o texto."""
    por = {}
    for n, t in itens:
        m = re.fullmatch(r"(.*\D)(\d)", n)
        if m and m.group(2) != "1":
            por.setdefault((m.group(1), t), []).append((int(m.group(2)), n))
    juntos, saida = set(), []
    for n, t in itens:
        suf = (": " + i(v, t)) if t else ""
        m = re.fullmatch(r"(.*\D)(\d)", n)
        chave = (m.group(1), t) if m and m.group(2) != "1" else None
        g = por.get(chave, [])
        if chave and [d for d, _ in sorted(g)] == list(range(2, 2 + len(g))) and len(g) >= 3:
            if chave not in juntos:
                juntos.add(chave)
                saida.append(i(v, sorted(g)[0][1]) + " a " + i(v, sorted(g)[-1][1]) + suf)
        else:
            saida.append(i(v, n) + suf)
    return saida


def alterados():
    """Componentes que existem nas duas versoes e mudaram (portas, instancias, conectores, delegacoes)."""
    def pares(v, xs):
        return [i(v, n) + ": " + i(v, t) for n, t in sorted(xs)]

    linhas = []
    cont = Counter()
    for n, b in F["comps"].items():
        if n not in E2["comps"]:
            continue
        a = E2["comps"][n]
        pa, pb = set(a["portas"]), set(b["portas"])
        ia = {x[0]: (x[1], tuple(sorted(x[3]))) for x in a["inst"]}
        ib = {x[0]: (x[1], tuple(sorted(x[3]))) for x in b["inst"]}
        rem_i = sorted(k for k in ia if k not in ib)
        add_i = sorted(k for k in ib if k not in ia)
        mud_i = sorted(k for k in ia if k in ib and ia[k] != ib[k])
        ca, cb = {x[0] for x in a["conn"]}, {x[0] for x in b["conn"]}
        da, db = set(a["deleg"]), set(b["deleg"])
        if pa == pb and not (rem_i or add_i or mud_i) and ca == cb and da == db:
            continue
        cont["comps"] += 1
        cont["port_add"] += len(pb - pa)
        cont["port_rem"] += len(pa - pb)
        cont["conn_add"] += len(cb - ca)
        cont["conn_rem"] += len(ca - cb)
        cont["deleg_add"] += len(db - da)
        cont["deleg_rem"] += len(da - db)
        cont["inst_add"] += len(add_i)
        cont["inst_rem"] += len(rem_i)
        dl = lambda v, xs: [i(v, x) + r" \seta{} " + i(v, y) for x, y in sorted(xs)]
        inst_rem = [i("e2", k) + ": " + i("e2", ia[k][0]) for k in rem_i]
        inst_add = faixas("fin", [(k, ib[k][0]) for k in add_i])
        inst_add += [i("fin", k) + " (portas usadas)" for k in mud_i]
        linhas.append([i("fin", n),
                       celula(pares("e2", pa - pb), pares("fin", pb - pa)),
                       celula(inst_rem, inst_add),
                       celula(faixas("e2", [(x, None) for x in sorted(ca - cb)]), faixas("fin", [(x, None) for x in sorted(cb - ca)])),
                       celula(dl("e2", da - db), dl("fin", db - da))])
    tabela("alterados.tex", "Componentes alterados da Entrega 2 para a versão final (portas, instâncias, conectores e delegações)",
           "tab:alterados", [0.15, 0.20, 0.22, 0.16, 0.18],
           ["Componente", "Portas", "Instâncias", "Conectores", "Delegações"], linhas)
    return cont


def multiplicidades():
    """Instancias e portas cuja multiplicidade difere da Entrega 2."""
    linhas = ["Instâncias"]
    ni = npt = 0
    for n, c in F["comps"].items():
        antes = {x[0]: x[2] for x in E2["comps"].get(n, {"inst": []})["inst"]}
        for nome, tipo, m, _ in c["inst"]:
            if m and m != antes.get(nome, ""):
                linhas.append([i("fin", n + "." + nome), mu(antes.get(nome, "")), mu(m)])
                ni += 1
    linhas.append("Portas")
    for n, c in F["comps"].items():
        for p, m in c["pmult"].items():
            assert p not in E2["comps"].get(n, {"pmult": {}})["pmult"]
            novo = p not in {x for x, _ in E2["comps"].get(n, {"portas": []})["portas"]}
            linhas.append([i("fin", n + "." + p), "(porta nova)" if novo else mu(""), mu(m)])
            npt += 1
    tabela("multiplicidades.tex", "Multiplicidades da versão final em relação à Entrega 2", "tab:mult",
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
        ds = [n for n, _ in F["datastores"][a]]
        linhas.append([i("fin", a), i("fin", ctrl), i("fin", mod[ctrl]), il("fin", acoes, ", "), il("fin", ds, ", ")])
    assert sum(len(v) for v in F["atividades"].values()) == len(F["acoes"]) == 15
    assert len(F["restricoes"]) == 19 and len(F["alocacoes"]) == len(F["atividades"]) == 6
    tabela("atividades.tex", "Atividades, alocação, ações e \\textit{datastores} (versão final)", "tab:atividades",
           [0.17, 0.20, 0.19, 0.24, 0.13], ["Atividade", "Alocada a", "Módulo", "Ações", "\\textit{Datastore}"], linhas)

    # pre-condicao verificada no corpo do executavel = "return ;" sem valor
    aloc = {an: ex for ex, an in F["alocExec"]}
    assert len(aloc) == len(F["alocExec"]) == len(F["executaveis"]) == len(F["acoes"])
    assert set(aloc) == set(F["acoes"]) and set(aloc.values()) == set(F["executaveis"])
    ret_vazio = {ex for ex, d in F["executaveis"].items() if re.search(r"return\s*;", d["corpo"])}
    com_pre = {aloc[an] for an, d in F["acoes"].items() if d["pre"]}
    assert ret_vazio == com_pre, (ret_vazio, com_pre)
    for an, ex in aloc.items():       # mesmos parametros da acao (nomes de tipo; sem conferir nomes de pino)
        assert an.replace("AN", "") == ex.replace("EX", ""), (an, ex)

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
                pre = i("fin", d["pre"])
            ex = aloc[t]
            linhas.append([i("fin", t), i("fin", a), i("fin", d["post"]), pre or "---",
                           i("fin", ex) + (" (verifica a pré-condição)" if d["pre"] else "")])
    assert usadas == set(F["restricoes"]), set(F["restricoes"]) - usadas
    tabela("acoes.tex", "Ações, restrições e executáveis (versão final)", "tab:acoes",
           [0.20, 0.13, 0.22, 0.18, 0.19], ["Ação", "Atividade", "Pós-condição", "Pré-condição", "Executável"], linhas)
    return len(com_pre), len({d["pre"] for d in F["acoes"].values() if d["pre"]})


def cenarios():
    assert len(CENARIOS) == 8
    linhas = []
    for k, sc in enumerate(CENARIOS, 1):
        assert sc["name"].startswith("C%d " % k)
        inp = {ch.split(".", 1)[1]: v for ch, v in sc["inputs"].items()}
        # comandos esperados por cancela (C7 e C8 tem 6 entradas e 6 saidas)
        ents = [v for ch, v in sc["expected"].items() if ch.endswith("cmdCancelaEntrada")]
        sais = [v for ch, v in sc["expected"].items() if ch.endswith("cmdCancelaSaida")]
        multi = k >= 7
        assert len(ents) == len(sais) == (6 if multi else 1) and len(sc["expected"]) == len(ents) + len(sais)
        assert len(set(ents)) == len(set(sais)) == 1
        ent, sai = ents[0], sais[0]
        n = len(ents)
        pref = "%d × " % n if multi else ""
        if multi:  # o relatorio quebra a celula em duas linhas: "6 × Fechar / 6 ×" + "Abrir"
            m2 = re.search(r"(?m)^C%d\s.*?%d × (Abrir|Fechar) / %d ×\s+Aprovado" % (k, n, n), FINAL_TXT)
            assert m2 and m2.group(1) == ent and sai in ("Abrir", "Fechar"), (k, ent, sai)
        else:
            m = re.search(r"(?m)^C%d\s.*?(Abrir|Fechar) / (Abrir|Fechar)\s+Aprovado" % k, FINAL_TXT)
            assert m and (m.group(1), m.group(2)) == (ent, sai), (k, m and m.groups(), ent, sai)
        vaga = inp["vagas.sensorVaga.statusVaga"]["status"]
        emer = inp["administracao.painelOperador.comandoEmergenciaOp"]
        ident = inp["pagamento.interfaceTotem.identificacaoSessao"]
        por = "qrCode" if ident["qrCode"]["codigo"] else "placa"
        saida = inp["bancoDados.sessaoSaidaDB.sessaoEnv"]
        pago = inp["pagamento.interfaceTotem.confirmacaoPagamento"]["valor"]
        sit = "%s no sensor de vaga; emergência %s; totem identifica por %s e recebe R\\$ %d; sessão na saída: %s" % (
            i("fin", vaga), i("fin", emer), i("fin", por), pago,
            i("fin", saida["statusPagamento"]) if saida["encontrada"] else "não encontrada")
        if multi:
            placas = sorted({v["valor"] for ch, v in inp.items() if ch.endswith("placaLidaEntrada")})
            assert len(placas) == 6 and placas == sorted({v["valor"] for ch, v in inp.items() if ch.endswith("placaLidaSaida")}) \
                or k == 8
            inst = sorted({ch.split(".")[0] for ch in inp if ch.startswith(("entrada", "saida"))})
            assert len(inst) == 12, inst
            sit = "12 cancelas (%s a %s e %s a %s), placas %s a %s; " % (
                i("fin", "entrada"), i("fin", "entrada6"), i("fin", "saida"), i("fin", "saida6"), placas[0], placas[-1]) + sit
        for x in (vaga, emer, saida["statusPagamento"], ent, sai):
            assert x in F["tokens"], x
        linhas.append([sc["name"],
                       sit, "%s%s / %s%s" % (pref, i("fin", ent), pref, i("fin", sai)), "Aprovado"])
    tabela("cenarios.tex", "Cenários de \\texttt{execution/scenarios.json} e resultado informado no relatório final (seção 9.1)",
           "tab:cenarios", [0.20, 0.42, 0.14, 0.11], ["Cenário", "Entradas que o definem", "Esperado (entrada / saída)", "Resultado"], linhas)
    return len(linhas)


def execucao():
    """Alteracoes da secao 9.2 do relatorio final, com o que o modelo permite conferir."""
    c2, cf = E2["comps"], F["comps"]
    sis2 = {x[0] for x in c2["SistemaEstacionamentoCP"]["conn"]}
    # (1) ciclo: na Entrega 2 a entrada recebia a ocupacao e a ocupacao recebia a entrada
    assert {"vagasParaEntrada", "entradaParaVagas"} <= sis2
    ciclo = ["entradasVagas", "saidasVagas", "entradaParaVagas", "saidaParaVagas", "entradaContabilizada", "saidaContabilizada"]
    assert all(t in E2["tokens"] and t not in F["tokens"] for t in ciclo)
    assert F["datatypes"]["ControleVagas"] == ["vagasOcupadas", "vagasLivres", "lotado"]
    assert [n for n, _ in cf["GerenciadorVagasCP"]["portas"]] == ["deteccaoVaga", "ocupacao"] or \
        sorted(n for n, _ in cf["GerenciadorVagasCP"]["portas"]) == ["deteccaoVaga", "ocupacao"]
    # (2) administracao em dois controladores
    assert [x[1] for x in cf["ModuloAdministracaoCP"]["inst"]].count("MonitorOperacaoCP") == 1
    assert {"entradaParaAdm", "saidaParaAdm"} <= {x[0] for x in cf["SistemaEstacionamentoCP"]["conn"]}
    assert len(F["atividades"]["AdministracaoAC"]) == 1 and len(F["atividades"]["MonitorOperacaoAC"]) == 3
    # (3) identificacao unica no totem
    for t in ("LeitorQRCodeCP", "QRCodeIPT", "QRCodeOPT", "QRCodeCN", "qrTotem", "placaTotem", "placaDigitada"):
        assert t in E2["tokens"] and t not in F["tokens"], t
    assert dict(cf["InterfaceTotemCP"]["portas"])["identificacaoSessao"] == "ConsultaSessaoOPT"
    assert dict(cf["ControladorPagamentoCP"]["portas"])["identificacaoTotem"] == "ConsultaSessaoIPT"
    r2 = {r["id"]: r for r in E2["reqs"]}
    rf = {r["id"]: r for r in F["reqs"]}
    assert r2["1.3.2"]["sat"] == ["EstacionamentoComponents.LeitorQRCodeCP"]
    assert rf["1.3.2"]["sat"][0] == "EstacionamentoComponents.InterfaceTotemCP"
    # (4) pre-condicoes nos executaveis (conferidas em comportamento())
    aloc = {an: ex for ex, an in F["alocExec"]}
    pre_ex = sorted(aloc[an] for an, d in F["acoes"].items() if d["pre"])
    assert len(pre_ex) == 5
    # (5) ocupacao sem acumular; contadores com a ultima placa
    assert [t for _, t in F["atividades"]["VagasAC"]] == ["AtualizarOcupacaoAN"] and not F["datastores"]["VagasAC"]
    assert len(F["executaveis"]["AtualizarOcupacaoEX"]["params"]) == 1
    assert F["datatypes"]["FluxoVeiculos"] == ["entradasDia", "saidasDia", "ultimaEntrada", "ultimaSaida"]
    assert F["datastores"]["MonitorOperacaoAC"] == [("fluxoAtual", "FluxoVeiculos")]
    # (6) tempo de permanencia e tolerancia
    assert "tempoPermanencia" not in E2["datatypes"]["SessaoEstacionamento"] and "tempoPermanencia" in F["datatypes"]["SessaoEstacionamento"]
    assert "tolerancia" in F["datatypes"]["RegistroPagamento"] and "tolerancia" not in E2["datatypes"]["RegistroPagamento"]
    assert "sessao->tempoPermanencia" in F["executaveis"]["CalcularTarifaEX"]["corpo"]
    assert "limiteSaida" in F["datatypes"]["SessaoEstacionamento"] and "horarioEntrada" not in F["executaveis"]["CalcularTarifaEX"]["corpo"]
    # (7) executaveis sem "new"
    assert not any(re.search(r"\bnew\b", d["corpo"]) for d in F["executaveis"].values())
    assert sum(1 for d in F["executaveis"].values() if re.search(r"\blet\s+\w+\s*:", d["corpo"])) >= 10
    # (8) emergencia simplificada
    assert not any("Emergencia" in n for n in F["acoes"])
    assert "emergencia" in F["executaveis"]["VerificarLiberacaoSaidaEX"]["corpo"]
    assert rf["1.2.6"]["sat"][1] == "EstacionamentoComportamento.VerificarLiberacaoSaidaEQ"

    # (9) cancelas como instancias explicitas: 6 + 6, com apelidos de porta com sufixo e ligacoes proprias
    raiz2, raizf = c2["SistemaEstacionamentoCP"], cf["SistemaEstacionamentoCP"]
    assert [x[0] for x in raiz2["inst"] if x[1] in ("ModuloEntradaCP", "ModuloSaidaCP")] == ["entrada", "saida"]
    ents = [x for x in raizf["inst"] if x[1] == "ModuloEntradaCP"]
    sais = [x for x in raizf["inst"] if x[1] == "ModuloSaidaCP"]
    assert [x[0] for x in ents] == ["entrada"] + ["entrada%d" % k for k in range(2, 7)]
    assert [x[0] for x in sais] == ["saida"] + ["saida%d" % k for k in range(2, 7)]
    assert ents[1][3] == ["vagasEntrada2", "infoEntrada2", "novaSessao2"] and sais[2][3][0] == "sessaoSaida3"
    assert len(raiz2["conn"]) == 12 and len(raizf["conn"]) == 47
    assert len(F["comps"]) == len(E2["comps"])

    linhas = [
        ["Ciclo Entrada $\\leftrightarrow$ Vagas",
         "Estrutura com ciclo: %s e %s ligavam os dois módulos nos dois sentidos; %s tinha as portas %s e %s e %s as contagens do dia."
         % (i("e2", "vagasParaEntrada"), i("e2", "entradaParaVagas"), i("e2", "GerenciadorVagasCP"), i("e2", "entradaContabilizada"),
            i("e2", "saidaContabilizada"), i("e2", "ControleVagas")),
         "Removidos %s, %s, as portas proxy %s e %s e as portas de contagem; %s só tem %s e %s."
         % (i("e2", "entradaParaVagas"), i("e2", "saidaParaVagas"), i("e2", "entradasVagas"), i("e2", "saidasVagas"),
            i("fin", "GerenciadorVagasCP"), i("fin", "deteccaoVaga"), i("fin", "ocupacao"))],
        ["Administração com dois controladores",
         "%s tinha ocupação e estatísticas; as entradas e saídas iam para o módulo de vagas." % i("e2", "ControladorAdministracaoCP"),
         "%s (atividade %s, 3 ações) conta entradas e saídas; %s (atividade %s, 1 ação) só valida a configuração; o sistema liga %s e %s à administração."
         % (i("fin", "MonitorOperacaoCP"), i("fin", "MonitorOperacaoAC"), i("fin", "ControladorAdministracaoCP"),
            i("fin", "AdministracaoAC"), i("fin", "entradaParaAdm"), i("fin", "saidaParaAdm"))],
        ["Identificação única no totem",
         "%s com %s, %s e %s; o controlador tinha %s e %s. O requisito %s era satisfeito por %s."
         % (i("e2", "LeitorQRCodeCP"), i("e2", "QRCodeIPT"), i("e2", "QRCodeOPT"), i("e2", "QRCodeCN"),
            i("e2", "qrTotem"), i("e2", "placaTotem"), rq("e2", "1.3.2"), i("e2", "LeitorQRCodeCP")),
         "Removidos o leitor, as portas e o conector de QR Code; %s envia %s (%s) a %s por %s; %s é satisfeito por %s."
         % (i("fin", "InterfaceTotemCP"), i("fin", "identificacaoSessao"), i("fin", "ConsultaSessao"), i("fin", "ControladorPagamentoCP"),
            i("fin", "identificacaoParaControle"), rq("fin", "1.3.2"), i("fin", "InterfaceTotemCP"))],
        ["Pré-condições verificadas nos executáveis",
         "Sem visão de execução.",
         "As 5 ações com pré-condição têm executável com \\texttt{return ;} no início: %s." % il("fin", pre_ex)],
        ["Ocupação sem acumular",
         "Sem visão comportamental (a ocupação vinha de contagens de entradas e saídas).",
         "%s tem um só parâmetro, o estado dos sensores, e %s não tem \\textit{datastore}; os contadores do dia guardam %s e %s em %s."
         % (i("fin", "AtualizarOcupacaoAN"), i("fin", "VagasAC"), i("fin", "ultimaEntrada"), i("fin", "ultimaSaida"), i("fin", "fluxoAtual"))],
        ["Horários e tempo de permanência",
         "%s sem tempo de permanência; %s sem tolerância." % (i("e2", "SessaoEstacionamento"), i("e2", "RegistroPagamento")),
         "%s ganhou %s e %s ganhou %s; %s usa o tempo da sessão."
         % (i("fin", "SessaoEstacionamento"), i("fin", "tempoPermanencia"), i("fin", "RegistroPagamento"), i("fin", "tolerancia"),
            i("fin", "CalcularTarifaEX"))],
        ["Executáveis compatíveis com a ferramenta",
         "Sem visão de execução.",
         "Nenhum dos 15 executáveis usa \\texttt{new}; os valores são declarados com \\texttt{let}."],
        ["Emergência simplificada",
         "Sem visão comportamental.",
         "Nenhuma das 15 ações trata só de emergência; a regra está em %s (parâmetro %s), que satisfaz %s."
         % (i("fin", "VerificarLiberacaoSaidaEQ"), i("fin", "emergencia"), rq("fin", "1.2.6"))],
        ["Cancelas como instâncias explícitas",
         "%s e %s, uma instância de cada, e %d conectores na raiz; sem cenário de várias cancelas." % (
             i("e2", "entrada"), i("e2", "saida"), len(raiz2["conn"])),
         "%s a %s e %s a %s, cada uma com apelidos de porta com sufixo (como %s e %s) e ligações próprias: %d conectores na raiz. O pagamento e os sensores seguem por cardinalidade."
         % (i("fin", "entrada"), i("fin", "entrada6"), i("fin", "saida"), i("fin", "saida6"),
            i("fin", "vagasEntrada2"), i("fin", "sessaoSaida3"), len(raizf["conn"]))],
    ]
    tabela("execucao.tex", "Alterações feitas a partir da execução (seção 9.2 do relatório final) e o que o modelo mostra",
           "tab:execucao", [0.17, 0.35, 0.35], ["Alteração", "Entrega 2", "Versão final"], linhas)
    return len(linhas)


def rastreabilidade():
    r2 = {r["id"]: r for r in E2["reqs"]}
    rf = {r["id"]: r for r in F["reqs"]}
    linhas = []
    novos = mudados = 0
    for num in sorted(rf, key=ordem):
        b = rf[num]
        a = r2.get(num)
        dep = lambda v, r: il(v, [curto(x) for x in r["sat"]])
        if a is None:
            novos += 1
            linhas.append([rq("fin", num) + " " + i("fin", b["nome"]), "(requisito novo)", dep("fin", b)])
            continue
        assert a["nome"] == b["nome"]
        if a["sat"] != b["sat"]:
            mudados += 1
            linhas.append([rq("fin", num) + " " + i("fin", b["nome"]), dep("e2", a) if a["sat"] else "---", dep("fin", b)])
    sem = [r["id"] for r in F["reqs"] if not r["sat"]]
    assert sem == ["2.0"]
    assert all(r2[k]["der"] == rf[k]["der"] for k in r2)          # derive nao mudou
    assert r2["1.5"]["sat"] == ["EstacionamentoComponents.ControladorAdministracaoCP"]
    assert rf["1.5"]["sat"][0] == "EstacionamentoComponents.MonitorOperacaoCP"
    assert [k for k in r2 if not r2[k]["sat"]] == ["1.2", "2.0", "2.1", "2.2", "2.3", "2.4"]
    inalt = len(F["reqs"]) - mudados - novos
    tabela("rastreabilidade.tex", "Requisitos cujo \\textit{satisfied by} mudou ou que são novos na versão final",
           "tab:rastr", [0.30, 0.30, 0.34], ["Requisito", "Entrega 2", "Final"], linhas)
    return sum(1 for r in F["reqs"] if r["sat"]), len(F["reqs"]), sem, novos, mudados, inalt


def aq():
    rf = {r["id"]: r for r in F["reqs"]}
    t6 = rf["2.6"]["texto"]
    assert all(x in t6 for x in ("6 cancelas de entrada", "6 cancelas de saída", "4 totens", "100 vagas"))
    m = {}
    for n, c in F["comps"].items():
        for nome, tipo, mm, _ in c["inst"]:
            if mm:
                m[n + "." + nome] = mu(mm)
        for p, mm in c["pmult"].items():
            m[n + "." + p] = mu(mm)
    # cancelas: 6 + 6 instancias explicitas, sem multiplicidade (o simulador ignora a cardinalidade)
    sis = {x[0]: x for x in F["comps"]["SistemaEstacionamentoCP"]["inst"]}
    for pre, tipo in (("entrada", "ModuloEntradaCP"), ("saida", "ModuloSaidaCP")):
        nomes = [pre] + [pre + str(k) for k in range(2, 7)]
        assert all(n in sis and sis[n][1] == tipo and not sis[n][2] for n in nomes), pre
        assert all("SistemaEstacionamentoCP." + n not in m for n in nomes)
    assert m["SistemaEstacionamentoCP.pagamento"] == "1..4" and m["ModuloVagasCP.sensorVaga"] == "1..100"
    assert m["ModuloVagasCP.painelVagas"] == "1..6"
    sat = lambda num: il("fin", [curto(x) for x in rf[num]["sat"]])
    linhas = [
        [rq("fin", "2.6") + " " + i("fin", "EscalabilidadeNFR"),
         "6 cancelas de entrada e 6 de saída como instâncias explícitas (%s a %s e %s a %s); 4 totens e 100 vagas monitoradas por cardinalidade (%d multiplicidades; Tabela \\ref{tab:mult}): %s, %s e %s."
         % (i("fin", "entrada"), i("fin", "entrada6"), i("fin", "saida"), i("fin", "saida6"), len(m),
            i("fin", "pagamento") + " [1..4]", i("fin", "sensorVaga") + " [1..100]", i("fin", "painelVagas") + " [1..6]"), sat("2.6")],
        [rq("fin", "2.7") + " " + i("fin", "ToleranciaFalhasNFR"),
         "Emergência: o operador abre as cancelas de saída (parâmetro %s de %s); falha na leitura do QR Code: a sessão é identificada pela placa (%s)."
         % (i("fin", "emergencia"), i("fin", "VerificarLiberacaoSaidaEQ"), i("fin", "IdentificarSessaoEQ")), sat("2.7")],
    ]
    tabela("aq.tex", "Atributos de qualidade novos na versão final", "tab:aq", [0.22, 0.46, 0.24],
           ["Requisito", "Como o modelo trata", "\\textit{Satisfied by}"], linhas)
    return len(m)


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
         "O item é ambíguo. Se for a alocação atividade-componente: a Entrega 2 não tem \\textit{allocations} e a versão final tem %d (mais %d de executável para ação). Se for a tabela requisito $\\times$ componente: existe na Entrega 2 (Tabela 1 do relatório), incompleta." % (len(F["alocacoes"]), len(F["alocExec"]))],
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
         "Marcado como feito, mas as três versões usam QR Code (datatype %s e ticket com QR Code); na Entrega 2 havia ainda %s e %s, que a versão final removeu (seção \\ref{sec:exec}), mantendo o QR Code lido na tela do totem. A troca por código de barras só existe na versão intermediária (não entregue)."
         % (i("e2", "QRCode"), i("e2", "QRCodeIPT"), i("e2", "LeitorQRCodeCP"))],
        ["Novos dispositivos \\texttt{BotaoTicketCP}, \\texttt{LeitorCartaoCP}, \\texttt{LeitorCodigoBarrasCP}, \\texttt{InterfoneCP}", NAO,
         "Nenhum existe na Entrega 2 nem na versão final (conferido nos dois modelos), coerente com a manutenção do QR Code."],
        r"Seção 4: relatório",
        ["Citar o Midway como estudo de caso e tabela Midway $\\times$ decisão $\\times$ justificativa", NAO,
         "``Midway'' não aparece nos três relatórios nem nos modelos."],
        ["Seção de decisões arquiteturais (contexto, decisão, alternativa)", NAO,
         "Entrega 2: o sumário listava a seção 8, ausente no corpo. Resolvido na versão final (seção 10 do relatório final)."],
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
    n_dt, n_rnovos = estrutura()
    alt = alterados()
    mult_i, mult_p = multiplicidades()
    n_pre_ex, n_pre = comportamento()
    n_cen = cenarios()
    n_exec = execucao()
    comp, tot, sem, novos, mudados, inalt = rastreabilidade()
    n_mult = aq()
    cont, d1, b1 = checklist()
    fatos = {
        "req_e1": r[0], "req_e2": r[1], "req_mantidos": r[2], "sat_e2": r[3],
        "sat_f": comp, "req_f": tot, "req_novos_f": novos, "sat_mudou": mudados, "sat_igual": inalt,
        "mult_inst": mult_i, "mult_portas": mult_p, "mult_total": n_mult, "sem_sat_f": ",".join(sem),
        "chk_ok": cont["Atendido"], "chk_parte": cont["Atendido em parte"], "chk_outra": cont["Atendido de outra forma"],
        "chk_nao": cont["Não atendido"], "chk_nd": cont["Não determinável"],
        "dup_nomes_e1": d1, "dup_bind_e1": b1, "chk_total": sum(cont.values()),
        "f_ativ": len(F["atividades"]), "f_acoes": len(F["acoes"]), "f_restr": len(F["restricoes"]),
        "f_aloc": len(F["alocacoes"]), "f_exec": len(F["executaveis"]), "f_alocexec": len(F["alocExec"]),
        "f_ds": sum(len(v) for v in F["datastores"].values()), "f_pre": n_pre, "f_pre_ex": n_pre_ex,
        "f_comps": len(F["comps"]), "f_bound": sum(1 for c in F["comps"].values() if c["boundary"]),
        "f_conn": sum(len(c["conn"]) for c in F["comps"].values()), "f_deleg": sum(len(c["deleg"]) for c in F["comps"].values()),
        "f_inst": sum(len(c["inst"]) for c in F["comps"].values()),
        "f_portas": len(F["portas"]), "f_conectores": len(F["conectores"]), "f_dt": len(F["datatypes"]),
        "e2_comps": len(E2["comps"]), "e2_portas": len(E2["portas"]), "e2_conectores": len(E2["conectores"]),
        "e2_dt": len(E2["datatypes"]),
        "e2_deleg": sum(len(c["deleg"]) for c in E2["comps"].values()),
        "e2_conn": sum(len(c["conn"]) for c in E2["comps"].values()),
        "e2_inst": sum(len(c["inst"]) for c in E2["comps"].values()),
        "vagas_proxy_e2": len(E2["comps"]["ModuloVagasCP"]["portas"]), "vagas_proxy_f": len(F["comps"]["ModuloVagasCP"]["portas"]),
        "adm_proxy_e2": len(E2["comps"]["ModuloAdministracaoCP"]["portas"]), "adm_proxy_f": len(F["comps"]["ModuloAdministracaoCP"]["portas"]),
        "dt_alt": n_dt, "alt_comps": alt["comps"], "n_cen": n_cen, "n_exec_alt": n_exec,
        "paginasfinal": paginas(V / "final-relatorio.pdf"),
        "raiz_inst_e2": len(E2["comps"]["SistemaEstacionamentoCP"]["inst"]), "raiz_inst_f": len(F["comps"]["SistemaEstacionamentoCP"]["inst"]),
        "raiz_conn_e2": len(E2["comps"]["SistemaEstacionamentoCP"]["conn"]), "raiz_conn_f": len(F["comps"]["SistemaEstacionamentoCP"]["conn"]),
    }
    (SAIDA / "fatos.tex").write_text(CAB + "\n".join(
        r"\expandafter\def\csname fato@%s\endcsname{%s}" % (k, v) for k, v in fatos.items()) + "\n", encoding="utf-8")
    print("tabelas geradas em", SAIDA)


if __name__ == "__main__":
    main()
