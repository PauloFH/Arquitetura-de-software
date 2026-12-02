#!/usr/bin/env python3
"""Confere o documento contra as fontes. Falha (exit 1) se algo citado nao existir.

1. Todo \\ida/\\idb/\\idf{X} existe no modelo da versao (Entrega 1, Entrega 2, Final);
   todo \\rqa/\\rqb/\\rqf{N} e um requisito daquela versao.
2. Todo \\texttt{X} com cara de identificador existe em algum modelo ou no CORRECOES.md.
3. Fatos sobre os relatorios (PDFs) citados no texto.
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
LIVRES = {"IPT", "OPT", "git", "diff", "satisfied", "by", "gerar", "tabelas", "py", "make"}
LIVRES_FULL = {"_organized",  "CORRECOES.md", "Estacionamentosystem.sysadl", "EstacionamentoSystem.sysadl", ".sysadl",
               "aq_software_2026_2.pdf", "relatorio/main.pdf", "relatorio/main.tex", "relatorio/", "relatorio/figuras",
               "gerar-tabelas.py", "verificar.py", "Makefile", "diagramas/", "git diff", "projeto_u1", "rascunho",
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
        txt = m.group(1).replace("\\_", "_").replace("\\textbackslash ", "").replace("\\{", "").replace("\\}", "")
        if txt in LIVRES_FULL:
            continue
        if re.fullmatch(r"[0-9a-f]{7,40}", txt):  # hash de commit: tem que existir no repositorio
            if subprocess.run(["git", "cat-file", "-e", txt + "^{commit}"], cwd=RAIZ).returncode:
                falha("%s: commit %s nao existe" % (f.name, txt))
            continue
        for tok in re.findall(r"[A-Za-z_]\w*|\d\w*", txt):
            if tok not in todos and tok not in corr and tok not in LIVRES:
                falha("%s: \\texttt{%s}: '%s' nao encontrado nos modelos nem no CORRECOES.md" % (f.name, txt, tok))

# CamelCase fora das macros: tem que estar etiquetado (\\idX), para entrar na conferencia acima
PERMITIDOS = {"SysADL", "LaTeX", "abnTeX2", "camelCase", "PascalCase", "UFRN", "DataHorario"}
for f in arqs:
    if f.name == "fatos.tex":
        continue
    t = re.sub(r"(?m)^\s*%.*$", "", f.read_text(encoding="utf-8"))
    t = t.split("\\begin{document}")[-1]
    t = re.sub(r"\\(?:id[abf]|rq[abf]|fato|commit|ref|label|input|texttt)\{(?:[^{}]|\\[{}])*\}", " ", t)
    t = re.sub(r"\\[A-Za-z@]+", " ", t)
    for tok in sorted(set(re.findall(r"\b[a-z]+[A-Z]\w*|\b[A-Z][a-z]+[A-Z]\w*", t))):
        if tok not in PERMITIDOS:
            falha("%s: CamelCase fora das macros de versao: %s" % (f.name, tok))

# ---------------------------------------------------------------- 3 fatos
e1t = (V / "entrega1-relatorio.txt").read_text(encoding="utf-8")
e2t = (V / "entrega2-relatorio.txt").read_text(encoding="utf-8")
fin_pdf = RAIZ / "relatorio" / "main.pdf"
fint = pdf_txt(fin_pdf)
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
for nome in ("ControlarEntradaSaidaFR", "DisponibilidadeNFR", "DesempenhoNFR", "SegurancaNFR", "UsabilidadeNFR",
             "VerificarLiberacaoSaidaEQ"):
    if nome not in blobf:
        falha("Final: %s nao aparece no relatorio" % nome)
for c in M["e2"]["comps"].values():
    for n, *_ in c["conn"]:
        if n[:18] not in blob2:  # nomes longos quebram em celulas de tabela
            falha("E2: conector %s nao aparece nas tabelas do relatorio E2" % n)

# sumario da versao final confere com o corpo
toc, corpo = set(), set()
for l in fint.split("\n"):
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s+(.+?)\s*(?:\. ){3,}", l)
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

if pags(RAIZ / "aq_software_2026_2.pdf") != 23:
    falha("E2 deveria ter 23 paginas")
e1pdf = Path("/home/paulorh/projetos/Projeto_AQ_S/projeto/Arquitetura_software_entrega_1.pdf (1)_organized.pdf")
if e1pdf.exists() and pags(e1pdf) != 12:
    falha("E1 deveria ter 12 paginas")

# estrutura da final = Entrega 2 (so entram satisfied by, multiplicidades, o pacote de comportamento e as alocacoes)
def estrutura(k):
    t = modelo.limpo(modelo.VERSOES[k].read_text(encoding="utf-8").replace("\r", ""))
    j = t.index("package EstacionamentoComportamento") if "EstacionamentoComportamento" in t else t.index("Requirement SistemaGestao")
    sem_mult = lambda l: re.sub(r"\s+", " ", re.sub(r"\[\s*-?\d+\s*,\s*-?\d+\s*\]", "", l)).strip()
    return [sem_mult(l) for l in t[:j].split("\n") if l.strip() and not l.strip().startswith("satisfied by")]
if estrutura("e2") != estrutura("fin"):
    falha("estrutura (ate o pacote de comportamento) difere entre Entrega 2 e Final")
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
