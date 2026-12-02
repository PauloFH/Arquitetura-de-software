#!/usr/bin/env python3
"""Confere o documento contra as fontes. Falha (exit 1) se algo citado nao existir.

1. Todo \\ida/\\idb/\\idf{X} existe no modelo da versao (Entrega 1, Entrega 2, Final);
   todo \\rqa/\\rqb/\\rqf{N} e um requisito daquela versao.
2. Todo \\texttt{X} com cara de identificador existe em algum modelo ou no CORRECOES.md.
3. Fatos sobre os relatorios (PDFs/textos) citados no texto.
4. Todo \\nrf{N} (secao do relatorio final) existe no sumario de versoes/final-relatorio.txt.
"""
import re
import subprocess
import sys
from pathlib import Path

import modelo

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
V = AQUI / "versoes"
VER = {"a": "e1", "b": "e2", "f": "fin"}
M = {k: modelo.carregar(k) for k in ("e1", "e2", "fin")}
erros = []


def falha(msg):
    erros.append(msg)


def pdf_txt(p):
    return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout


# ---------------------------------------------------------------- 1 e 2
arqs = [AQUI / "main.tex"] + sorted((AQUI / "tabelas").glob("*.tex"))
corr = set(re.findall(r"[A-Za-z_]\w*", (V / "CORRECOES.md").read_text(encoding="utf-8")))
todos = set().union(*(m["tokens"] for m in M.values()))
LIVRES = {"IPT", "OPT", "git", "diff", "satisfied", "by", "gerar", "tabelas", "py", "make", "new", "return", "let",
          "json", "execution", "scenarios", "final", "sysadl", "Revisado"}
LIVRES_FULL = {"_organized",  "CORRECOES.md", "Estacionamentosystem.sysadl", ".sysadl", "EstacionamentoSystemRevisado.sysadl",
               "execution/scenarios.json", "aq_software_2026_2.pdf", "relatorio_final.pdf", "Relatorio_Arquitetura_Estacionamento.pdf", "LEIAME.txt", ".docx",
               "gerar-tabelas.py", "verificar.py", "Makefile", "projeto_u1", "return ;", "versoes/",
               "System", "<<proxy>>", "satisfied by", "allocations"}
n_id = n_rq = 0
for f in arqs:
    t = f.read_text(encoding="utf-8")
    t = re.sub(r"(?m)^\s*%.*$", "", t)
    for m in re.finditer(r"\\id([abf])\{([^}]*)\}", t):
        n_id += 1
        for tok in m.group(2).split("."):
            if tok not in M[VER[m.group(1)]]["tokens"]:
                falha("%s: \\id%s{%s}: '%s' nao existe na versao %s" % (f.name, m.group(1), m.group(2), tok, VER[m.group(1)]))
    for m in re.finditer(r"\\rq([abf])\{([^}]*)\}", t):
        n_rq += 1
        if m.group(2) not in {r["id"] for r in M[VER[m.group(1)]]["reqs"]}:
            falha("%s: \\rq%s{%s}: requisito inexistente" % (f.name, m.group(1), m.group(2)))
    for m in re.finditer(r"\\id\{", t):
        linha = t[t.rfind("\n", 0, m.start()) + 1:t.find("\n", m.start())]
        if not re.match(r"\\(newcommand\{\\id[abf]\}|NewDocumentCommand)", linha.strip()):
            falha("%s: \\id sem etiqueta de versao" % f.name)
    for m in re.finditer(r"\\texttt\{((?:[^{}]|\\\{|\\\})*)\}", t):
        txt = m.group(1).replace("\\-", "").replace("\\_", "_").replace("\\textbackslash ", "").replace("\\{", "").replace("\\}", "")
        if txt in LIVRES_FULL:
            continue
        if re.fullmatch(r"[0-9a-f]{7,40}", txt):  # hash de commit: tem que existir no repositorio
            if subprocess.run(["git", "cat-file", "-e", txt + "^{commit}"], cwd=RAIZ).returncode:
                falha("%s: commit %s nao existe" % (f.name, txt))
            continue
        for tok in re.findall(r"[A-Za-z_]\w*|\d\w*", txt):
            if tok not in todos and tok not in corr and tok not in LIVRES:
                falha("%s: \\texttt{%s}: '%s' nao encontrado nos modelos nem no CORRECOES.md" % (f.name, txt, tok))

# secoes do relatorio final citadas por \\nrf
# (as de 1 nivel tambem entram no sumario; o texto do sumario esta em versoes/final-relatorio.txt)
SECS = {m.group(1) for l in (V / "final-relatorio.txt").read_text(encoding="utf-8").split("\n")
        for m in [re.match(r"^\s*(\d+(?:\.\d+)?)\.?\s+\S.*\.{4,}", l)] if m}
for f in arqs:
    for m in re.finditer(r"\\nrf\{([^}]*)\}", re.sub(r"(?m)^\s*%.*$", "", f.read_text(encoding="utf-8"))):
        if m.group(1) not in SECS:
            falha("%s: \\nrf{%s}: secao inexistente no relatorio final" % (f.name, m.group(1)))

# CamelCase fora das macros: tem que estar etiquetado (\\idX), para entrar na conferencia acima
PERMITIDOS = {"SysADL", "LaTeX", "abnTeX2", "camelCase", "PascalCase", "UFRN", "DataHorario"}
for f in arqs:
    if f.name == "fatos.tex":
        continue
    t = re.sub(r"(?m)^\s*%.*$", "", f.read_text(encoding="utf-8"))
    t = t.split("\\begin{document}")[-1]
    t = re.sub(r"\\(?:id[abf]|rq[abf]|fato|nrf|ref|label|input|texttt)\{(?:[^{}]|\\[{}])*\}", " ", t)
    t = re.sub(r"\\[A-Za-z@]+", " ", t)
    for tok in sorted(set(re.findall(r"\b[a-z]+[A-Z]\w*|\b[A-Z][a-z]+[A-Z]\w*", t))):
        if tok not in PERMITIDOS:
            falha("%s: CamelCase fora das macros de versao: %s" % (f.name, tok))

# ---------------------------------------------------------------- 3 fatos
e1t = (V / "entrega1-relatorio.txt").read_text(encoding="utf-8")
e2t = (V / "entrega2-relatorio.txt").read_text(encoding="utf-8")
fint = (V / "final-relatorio.txt").read_text(encoding="utf-8")
if pdf_txt(V / "final-relatorio.pdf") != fint:
    falha("versoes/final-relatorio.txt nao e o texto de versoes/final-relatorio.pdf")
camel = re.compile(r"\b[a-z]+[A-Z]\w*|\b[A-Z][a-z]+[A-Z]\w*")

sem1 = sorted(x for x in set(camel.findall(e1t)) if x not in M["e1"]["tokens"] and x != "DataTypes")
if len(sem1) != 33:
    falha("relatorio E1: esperado 33 identificadores sem correspondencia, achei %d" % len(sem1))
sem2 = [x for x in set(camel.findall(e2t)) if x not in M["e2"]["tokens"]
        and not any(x in t for t in M["e2"]["tokens"])]
if sem2:
    falha("relatorio E2: identificadores sem correspondencia: %s" % sem2)

for nome, t in (("E1", e1t), ("E2", e2t), ("Final", fint)):
    if "midway" in t.lower():
        falha("Midway aparece no relatorio %s" % nome)
for k, m in modelo.VERSOES.items():
    if "midway" in m.read_text(encoding="utf-8").lower():
        falha("Midway aparece no modelo %s" % k)
if not ("Database" in e1t and "LED" in e1t):
    falha("relatorio E1 deveria citar Database e LED")
if "Database" in e2t or "LED" in e2t:
    falha("relatorio E2 cita Database/LED")
if e2t.count("Decisões de Projeto e Evolução do Modelo") != 1 or "8. Considerações Finais" not in e2t:
    falha("E2: sumario/corpo da secao 8 nao confere com o descrito")
blob2 = re.sub(r"\s+", "", e2t)
for nome in ("ControlarEntradaSaidaFR", "DisponibilidadeNFR", "DesempenhoNFR", "SegurancaNFR", "UsabilidadeNFR"):
    if nome in blob2:
        falha("E2: %s aparece no relatorio (tabela de rastreabilidade deveria omiti-lo)" % nome)
blobf = re.sub(r"\s+", "", fint)
# Requisitos do modelo final que o relatorio final nao cita (a Tabela 1 do relatorio agrupa 1.3.2 e 1.3.3 e omite o 2.0)
SEM_NO_RELATORIO = sorted(r["id"] for r in M["fin"]["reqs"] if r["nome"][:18] not in blobf)  # nomes longos quebram em celulas
if SEM_NO_RELATORIO != ["2.0"]:
    falha("Final: requisitos do modelo ausentes do relatorio mudaram: %s" % SEM_NO_RELATORIO)
for rot in ("Usabilidade (2.4)", "Modularidade (2.5)", "Escalabilidade (2.6)", "Tolerância a falhas (2.7)"):
    if rot not in fint:
        falha("Final: numeracao dos NFRs no texto da secao 2.2 deveria bater com o modelo: falta '%s'" % rot)
# componentes de cada satisfied by aparecem na Tabela 1 do relatorio
for r in M["fin"]["reqs"]:
    for x in r["sat"]:
        c = x.split(".")[-1]
        if c in M["fin"]["comps"] and c[:18] not in blobf:
            falha("Final: componente %s do requisito %s nao aparece no relatorio" % (c, r["id"]))
if {r["id"]: r["nome"] for r in M["fin"]["reqs"]}["2.6"] != "EscalabilidadeNFR":
    falha("modelo final: 2.6 deveria ser EscalabilidadeNFR")
# identificadores do relatorio final: existem no modelo final (ou sao de versoes anteriores; pedacos de celula quebrada sao ignorados)
sem_f = sorted(x for x in set(camel.findall(fint)) if x not in M["fin"]["tokens"]
               and not any(x in t for t in todos))
if sem_f != ["EstacionamentoSystemRevisado", "JavaScript"]:  # nome do arquivo .sysadl e a linguagem
    falha("relatorio Final: identificadores sem correspondencia em nenhum modelo: %s" % sem_f)
so_antigos = sorted(x for x in set(camel.findall(fint)) if x not in M["fin"]["tokens"] and x in todos)
if so_antigos != ["GerenciadorEstacionamentoCP", "LeitorQRCodeCP"]:
    falha("relatorio Final: identificadores que so existem em versoes anteriores: %s" % so_antigos)
if sorted(int(x) for x in set(re.findall(r"Figura (\d+) –", fint))) != list(range(1, 20)):
    falha("relatorio Final: esperadas 19 figuras (1 a 19)")
if "balanceamento" in fint.lower() or "redund" in fint.lower():
    falha("relatorio Final passou a falar de balanceamento/redundancia; ajustar o texto sobre limites")
leiame = RAIZ / "entrega-final" / "LEIAME.txt"
if leiame.exists():
    n_pag = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(V / "final-relatorio.pdf")], capture_output=True, text=True).stdout).group(1))
    lt = leiame.read_text(encoding="utf-8")
    if "(%d paginas)" % n_pag not in lt or "8 cenarios" not in lt or "8 aprovados" not in lt:
        falha("LEIAME.txt deveria dizer %d paginas, 8 cenarios e 8 aprovados" % n_pag)
FF = M["fin"]
for rot, n in (("atividades", len(FF["atividades"])), ("ações", len(FF["acoes"])), ("restrições", len(FF["restricoes"])),
               ("executáveis", len(FF["executaveis"]))):
    if not re.search(r"\b%d %s\b" % (n, rot), re.sub(r"\s+", " ", fint)):
        falha("relatorio Final: '%d %s' nao aparece" % (n, rot))
n_comp = sum(len(c["inst"]) for c in FF["comps"].values()) + 1
n_conn = sum(len(c["conn"]) for c in FF["comps"].values())
n_del = sum(len(c["deleg"]) for c in FF["comps"].values())
if "%d componentes, %d conectores, %d delegações" % (n_comp, n_conn, n_del) not in re.sub(r"\s+", " ", fint):
    falha("relatorio Final: contagem do build nao confere com o modelo (%d/%d/%d)" % (n_comp, n_conn, n_del))
if "8 aprovados e 0 reprovados" not in re.sub(r"\s+", " ", fint):
    falha("relatorio Final: 8 aprovados e 0 reprovados nao aparece")
if "104 conectores (eram 69" not in re.sub(r"\s+", " ", fint):
    falha("relatorio Final: 104 conectores no simulador (eram 69) nao aparece")

# cancelas como instancias explicitas (6 + 6), com limitacoes de C7 e C8 declaradas
raiz = M["fin"]["comps"]["SistemaEstacionamentoCP"]
if [x[0] for x in raiz["inst"] if x[1] == "ModuloEntradaCP"] != ["entrada"] + ["entrada%d" % k for k in range(2, 7)] \
        or [x[0] for x in raiz["inst"] if x[1] == "ModuloSaidaCP"] != ["saida"] + ["saida%d" % k for k in range(2, 7)] \
        or any(x[2] for x in raiz["inst"] if x[0].startswith(("entrada", "saida"))):
    falha("modelo final: esperadas 6 entradas e 6 saidas como instancias explicitas, sem multiplicidade")
if len(raiz["inst"]) != 16 or len(raiz["conn"]) != 47 or "16 instâncias" not in re.sub(r"\s+", " ", fint) \
        or "47 conectores" not in re.sub(r"\s+", " ", fint):
    falha("raiz final: esperadas 16 instancias e 47 conectores (modelo e relatorio)")
fl = re.sub(r"\s+", " ", fint)
for frase in ("35 conectores a mais", "mesmo id", "sessaoSaidaDB", "1 de 1", "capacidade 100", "ignora a cardinalidade"):
    if frase not in fl:
        falha("relatorio Final: nao traz '%s' (limitacao ou motivo das cancelas explicitas)" % frase)
import json
CEN = json.loads((V / "final-scenarios.json").read_text(encoding="utf-8"))["models"]["EstacionamentoSystemRevisado.sysadl"]["scenarios"]
if [c["name"][:2] for c in CEN] != ["C%d" % k for k in range(1, 9)]:
    falha("scenarios.json: esperados C1 a C8")
for c in CEN[6:]:
    if len([k for k in c["inputs"] if k.endswith("sessaoSaidaDB.sessaoEnv")]) != 1 or \
            len([k for k in c["expected"] if k.endswith("cmdCancelaEntrada")]) != 6 or \
            len([k for k in c["expected"] if k.endswith("cmdCancelaSaida")]) != 6:
        falha("%s: esperados 1 sessaoSaidaDB e 12 comandos de cancela" % c["name"])
if len([k for k in CEN[7]["inputs"] if "sensorVaga" in k]) != 1:
    falha("C8: esperado um unico sensor de vaga")
if not all(("%s%s" % (n, k)) in {x[0] for x in raiz["inst"]} for n in ("entrada", "saida") for k in range(2, 7)):
    falha("raiz sem entrada2..6/saida2..6")
if "idCancelaEntrada" not in M["fin"]["tokens"] or "Limitacao conhecida" not in (V / "final.sysadl").read_text(encoding="utf-8"):
    falha("final.sysadl deveria declarar a limitacao do id fixo da cancela")
for c in M["e2"]["comps"].values():
    for n, *_ in c["conn"]:
        if n[:18] not in blob2:  # nomes longos quebram em celulas de tabela
            falha("E2: conector %s nao aparece nas tabelas do relatorio E2" % n)

# sumario da versao final confere com o corpo
toc, corpo = set(), set()
for l in fint.split("\n"):
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\.?\s+(.+?)\s*\.{4,}", l)
    if m:
        toc.add((m.group(1), re.sub(r"\W", "", m.group(2))))
    m = re.match(r"^(\d+(?:\.\d+)?)\.?\s+([A-ZÁÉÍÓÚ][^.]*?)\s*$", l)
    if m and "(" not in m.group(2)[-1:]:
        corpo.add((m.group(1), re.sub(r"\W", "", m.group(2))))
if not toc or not toc <= corpo:
    falha("Final: sumario com entradas sem titulo no corpo: %s" % sorted(toc - corpo))

# paginas
def pags(p):
    s = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", s).group(1))

if pags(V / "final-relatorio.pdf") != 37:
    falha("Final deveria ter 37 paginas")
if pags(RAIZ / "aq_software_2026_2.pdf") != 23:
    falha("E2 deveria ter 23 paginas")
e1pdf = Path("/home/paulorh/projetos/Projeto_AQ_S/projeto/Arquitetura_software_entrega_1.pdf (1)_organized.pdf")
if e1pdf.exists() and pags(e1pdf) != 12:
    falha("E1 deveria ter 12 paginas")

if not (M["e1"]["comps"] and "BarcodeTotem" in modelo.limpo((V / "intermediaria.sysadl").read_text(encoding="utf-8"))):
    falha("intermediaria deveria ter BarcodeTotem")

# pinos de cada atividade = portas do controlador alocado (portas compostas expandidas nas subportas)
tf = modelo.limpo(modelo.VERSOES["fin"].read_text(encoding="utf-8"))
for m in re.finditer(r"activity def (\w+)\s*\(([^{]*?)\)\s*\{", tf):
    pins = set(re.findall(r"(\w+)\s*:\s*\w+", m.group(2)))
    ctrl = dict(M["fin"]["alocacoes"])[m.group(1)]
    ports = set()
    for pn, pt in M["fin"]["comps"][ctrl]["portas"]:
        sub = M["fin"]["portas"][pt]["sub"]
        ports |= {x for x, _ in sub} if sub else {pn}
    if pins != ports:
        falha("atividade %s: pinos diferem das portas de %s: %s" % (m.group(1), ctrl, sorted(pins ^ ports)))

if erros:
    print("\n".join("ERRO: " + e for e in erros))
    sys.exit(1)
print("verificar.py: OK (%d \\id, %d \\rq conferidos; fatos dos relatorios conferidos)" % (n_id, n_rq))
