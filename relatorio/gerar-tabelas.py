#!/usr/bin/env python3
"""Gera as tabelas do relatorio a partir do modelo SysADL.

Uso: python3 gerar-tabelas.py   (ou `make tabelas`)
Escreve secoes/tab-*.tex. Nao editar esses arquivos a mao: edite o modelo
(../EstacionamentoSystem.sysadl) e rode de novo.
"""
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MODELO = AQUI.parent / "EstacionamentoSystem.sysadl"
SAIDA = AQUI / "secoes"
FONTE_TAB = r"\fonte{Elaborado pelos autores (2026).}"
CABECALHO = "% GERADO por gerar-tabelas.py a partir de ../EstacionamentoSystem.sysadl. Nao editar a mao.\n"

# Requisitos atendidos por restricao (rastreabilidade da secao 6); conferidos
# com os comentarios "Req ..." do modelo.
REQ_RESTRICAO = {
    "VerificarLiberacaoEntradaEQ": ["1.2.5", "1.4.3"],
    "CancelaAbertaEQ": ["1.2.1", "1.2.3"],
    "RegistrarEntradaEQ": ["1.2.1"],
    "GerarTicketEQ": ["1.2.2"],
    "MontarConsultaSessaoEQ": ["1.3.2", "1.3.3"],
    "SessaoEncontradaEQ": ["1.3.2", "1.3.3"],
    "CalcularTarifaEQ": ["1.3.1", "1.3.7"],
    "RegistrarPagamentoEQ": ["1.3.6"],
    "EmitirComprovanteEQ": ["1.3.5"],
    "ConsultarSessaoPorPlacaEQ": ["1.2.3"],
    "VerificarLiberacaoSaidaEQ": ["1.2.4", "1.2.6", "2.3"],
    "RegistrarSaidaEQ": ["1.2.3", "1.2.4"],
    "AtualizarOcupacaoEQ": ["1.4.1", "1.4.3"],
    "ConfiguracaoValidaEQ": ["1.1"],
    "ValidarConfiguracaoEQ": ["1.1"],
    "GerarEstatisticasEQ": ["1.5"],
}

ATIVIDADES = [  # (atividade, titulo do arquivo)
    ("EntradaAC", "entrada"), ("PagamentoAC", "pagamento"), ("SaidaAC", "saida"),
    ("VagasAC", "vagas"), ("AdministracaoAC", "administracao"),
]

txt = MODELO.read_text(encoding="utf-8")
linhas = txt.split("\n")


def id_(s):
    return r"\id{%s}" % s


def tex_cabecalho(n, larguras, cols):
    spec = "|" + "|".join(r">{\raggedright\arraybackslash}p{%s\textwidth}" % w for w in larguras) + "|"
    return spec, " & ".join(r"\cab{%s}" % c for c in cols)


def longtable(spec, cab, caption, linhas_tab):
    o = [r"\begin{tabelaabnt}", r"\begin{longtable}{%s}" % spec,
         r"\caption{%s}\\" % caption, r"\hline", r"\cabtab %s \\ \hline" % cab, r"\endfirsthead",
         r"\hline", r"\cabtab %s \\ \hline" % cab, r"\endhead", r"\hline", r"\endfoot"]
    o += linhas_tab
    o += [r"\end{longtable}", r"\end{tabelaabnt}", FONTE_TAB, ""]
    return "\n".join(o)


# ---------------------------------------------------------------- requisitos
reqs = []  # (id, nome, [satisfeito por])
corrente = None
em_req = False
for ln in linhas:
    if "REQUISITOS" in ln:
        em_req = True
    if not em_req:
        continue
    m = re.match(r"\s*Requirement (\w+) \( ([\d.]+) \)", ln)
    if m:
        corrente = [m.group(2), m.group(1), []]
        reqs.append(corrente)
        continue
    m = re.match(r"\s*satisfied by (.*?) ;", ln)
    if m and corrente:
        corrente[2] = [x.strip().split(".")[-1] for x in m.group(1).split(",")]


def chave(i):
    return [int(p) for p in i.split(".")]


reqs.sort(key=lambda r: chave(r[0]))
GRUPO = ["1.3.5", "1.3.6", "1.3.7"]  # mesmo elemento responsavel: agrupados como no original
rows = []
for i, n, s in reqs:
    if not s:
        continue  # requisito agrupador (2.0) sem satisfied by
    if i in GRUPO:
        if i == GRUPO[0]:
            nomes = [r for r in reqs if r[0] in GRUPO]
            assert len({tuple(r[2]) for r in nomes}) == 1
            rows.append("1.3.5 a 1.3.7 & %s & %s \\\\ \\hline" % (
                ", ".join(id_(r[1]) for r in nomes), ", ".join(id_(x) for x in s)))
        continue
    rows.append("%s & %s & %s \\\\ \\hline" % (i, id_(n), ", ".join(id_(x) for x in s)))
rows[-1] = rows[-1][: -len(r" \hline")]
spec, cab = tex_cabecalho(3, ["0.12", "0.40", "0.34"], ["ID", "Requisito", "Satisfeito por"])
(SAIDA / "tab-rastreabilidade.tex").write_text(
    CABECALHO + longtable(spec, cab, "Rastreabilidade entre requisitos e componentes", rows), encoding="utf-8")

# ------------------------------------------------------------------ acoes
acoes = {}   # nome -> dict
for idx, ln in enumerate(linhas):
    m = re.match(r"\s*action def (\w+) \((.*?)\) : (\w+) \{", ln)
    if not m:
        continue
    nome, params, saida = m.groups()
    c = re.match(r"\s*constraint : post-condition (\w+)(?: pre-condition (\w+))?", linhas[idx + 1])
    ent = [tuple(p.strip() for p in x.split(":")) for x in params.split(",")]
    acoes[nome] = {"entradas": ent, "saida": saida, "pos": c.group(1), "pre": c.group(2)}

# --------------------------------------------------------------- restricoes
restr = {}
for idx, ln in enumerate(linhas):
    m = re.match(r"\s*constraint (\w+) \(", ln)
    if not m:
        continue
    eq = re.match(r"\s*equation = (.*)$", linhas[idx + 1])
    restr[m.group(1)] = eq.group(1).strip()
assert set(restr) == set(REQ_RESTRICAO), set(restr) ^ set(REQ_RESTRICAO)

# --------------------------------------------------------------- atividades
ativ_acoes = {}
atual = None
for ln in linhas:
    m = re.match(r"\s*activity def (\w+) ", ln)
    if m:
        atual = m.group(1)
        ativ_acoes[atual] = []
    m = re.match(r"\s*\w+ : (\w+AN) \{", ln)
    if m and atual:
        ativ_acoes[atual].append(m.group(1))

for ativ, arq in ATIVIDADES:
    rows = []
    for a in ativ_acoes[ativ]:
        d = acoes[a]
        ent = r"\newline ".join("%s: %s" % (id_(n), id_(t)) for n, t in d["entradas"])
        rest = (r"pós: %s" % id_(d["pos"])) + ((r"\newline pré: %s" % id_(d["pre"])) if d["pre"] else "")
        req = ", ".join(REQ_RESTRICAO[d["pos"]])
        rows.append("%s & %s & %s & %s & %s \\\\ \\hline" % (id_(a), ent, id_(d["saida"]), rest, req))
    rows[-1] = rows[-1][: -len(r" \hline")]
    spec, cab = tex_cabecalho(5, ["0.16", "0.21", "0.20", "0.17", "0.13"],
                              ["Ação", "Entradas", "Saída", "Restrições (pré/pós)", "Requisitos"])
    (SAIDA / ("tab-acoes-%s.tex" % arq)).write_text(
        CABECALHO + longtable(spec, cab, "Ações de %s" % ativ, rows), encoding="utf-8")

# --------------------------------------------------------------- alocacao
aloc = re.findall(r"^\s*activity (\w+) to (\w+)\s*$", txt, flags=re.M)
modulo_de = {}
for m in re.finditer(r"component def (Modulo\w+CP) \{(.*?)\n    \}\n", txt, flags=re.S):
    for comp in re.findall(r": ((?:Controlador|Gerenciador)\w+CP) \{", m.group(2)):
        modulo_de[comp] = m.group(1)
rows = ["%s & %s & %s \\\\ \\hline" % (id_(a), id_(c), id_(modulo_de[c])) for a, c in aloc]
rows[-1] = rows[-1][: -len(r" \hline")]
spec, cab = tex_cabecalho(3, ["0.27", "0.33", "0.30"], ["Atividade", "Controlador", "Módulo"])
(SAIDA / "tab-alocacao.tex").write_text(
    CABECALHO + longtable(spec, cab, "Alocação das atividades aos controladores", rows), encoding="utf-8")

# ------------------------------------------------------- tabela de restricoes
uso = {}
for a, d in acoes.items():
    uso.setdefault(d["pos"], []).append("pós: " + id_(a))
    if d["pre"]:
        uso.setdefault(d["pre"], []).append("pré: " + id_(a))

ESC = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$", "%": r"\%",
       "&": r"\&", "_": r"\_", "^": r"\^{}", "~": r"\~{}"}


def eq_tex(s):
    o = "".join(ESC.get(c, c) for c in s)
    o = o.replace("->", r"->\allowbreak{}").replace("::", r"::\allowbreak{}")
    return r"{\ttfamily\footnotesize %s}" % o


ordem = list(restr)  # ordem do modelo
rows = []
for r in ordem:
    rows.append("%s & %s & %s & %s \\\\ \\hline" % (
        id_(r), r"\newline ".join(uso[r]), eq_tex(restr[r]), ", ".join(REQ_RESTRICAO[r])))
rows[-1] = rows[-1][: -len(r" \hline")]
spec, cab = tex_cabecalho(4, ["0.16", "0.16", "0.40", "0.13"], ["Restrição", "Uso", "Equação", "Requisitos"])
(SAIDA / "tab-restricoes.tex").write_text(
    CABECALHO + longtable(spec, cab, "Restrições do modelo", rows), encoding="utf-8")
print("ok:", len(reqs), "requisitos,", len(acoes), "acoes,", len(restr), "restricoes,", len(aloc), "alocacoes")
