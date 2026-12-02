"""Extrai a estrutura de um arquivo .sysadl (sem interpretar a semantica).

Usado por gerar-tabelas.py e verificar.py. Nao inventa nada: tudo vem do texto.
"""
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VERSOES = {
    "e1": AQUI / "versoes" / "entrega1.sysadl",
    "e2": AQUI / "versoes" / "entrega2.sysadl",
    "fin": AQUI / "versoes" / "final.sysadl",   # EstacionamentoSystemRevisado.sysadl (entrega-final/)
}

_COMENT = re.compile(r'"(?:[^"\\]|\\.)*"|//[^\n]*|/\*.*?\*/', re.S)


def limpo(txt):
    return _COMENT.sub(lambda m: m.group(0) if m.group(0)[0] == '"' else "", txt)


def fecha(txt, i):
    """Indice da chave que fecha a chave aberta em txt[i]."""
    d = 0
    for j in range(i, len(txt)):
        if txt[j] == "{":
            d += 1
        elif txt[j] == "}":
            d -= 1
            if d == 0:
                return j
    raise ValueError("chave sem par")


def blocos(txt, padrao):
    """Para cada match de `padrao` (que termina antes de '{'), devolve (match, corpo)."""
    for m in re.finditer(padrao, txt):
        i = txt.index("{", m.end() - 1) if txt[m.end() - 1] != "{" else m.end() - 1
        yield m, txt[i + 1:fecha(txt, i)]


def secao(corpo, rotulo, fim):
    """Texto entre `rotulo :` e a proxima palavra de `fim` (regex)."""
    m = re.search(rotulo + r"\s*:", corpo)
    if not m:
        return ""
    r = corpo[m.end():]
    f = re.search(fim, r)
    return r[:f.start()] if f else r


def carregar(chave):
    return analisar(VERSOES[chave].read_text(encoding="utf-8").replace("\r", ""))


def analisar(bruto):
    t = limpo(bruto)
    M = {"tokens": set(re.findall(r"[A-Za-z_]\w*", t))}

    # pacotes
    M["pacotes"] = [m.group(1) for m in re.finditer(r"\bpackage\s+([\w.]+)\s*\{", t)]

    # enums e datatypes
    M["enums"] = {m.group(1): [x.strip() for x in c.split(",") if x.strip()]
                  for m, c in blocos(t, r"\benum\s+(\w+)\s*\{")}
    M["datatypes"] = {}
    for m, c in blocos(t, r"\bdatatype\s+(\w+)\s*\{"):
        M["datatypes"][m.group(1)] = re.findall(r"(\w+)\s*:\s*\w+\s*;", c)

    # portas
    M["portas"] = {}
    for m, c in blocos(t, r"\bport def\s+(\w+)\s*\{"):
        comp = re.search(r"\bports\s*:", c) is not None
        M["portas"][m.group(1)] = {
            "composta": comp,
            "sub": re.findall(r"(\w+)\s*:\s*(\w+)\s*;", c) if comp else [],
        }

    # conectores
    M["conectores"] = {}
    for m, c in blocos(t, r"\bconnector def\s+(\w+)\s*\{"):
        M["conectores"][m.group(1)] = {"composto": "configuration" in c}

    # componentes
    M["comps"] = {}
    for m, c in blocos(t, r"\b(boundary\s+)?component def\s+(\w+)\s*\{"):
        nome = m.group(2)
        conf = c.find("configuration")
        cab = c[:conf] if conf >= 0 else c
        info = {
            "boundary": bool(m.group(1)),
            "portas": re.findall(r"(\w+)\s*:\s*(\w+)\s*(?:\[[^\]]*\])?\s*;", secao(cab, r"\bports", r"\Z")),
            "pmult": {n: re.sub(r"\s+", "", mu).strip("[]") for n, mu in re.findall(
                r"(\w+)\s*:\s*\w+\s*(\[[^\]]*\])\s*;", secao(cab, r"\bports", r"\Z"))},
            "inst": [], "conn": [], "deleg": [],
        }
        if conf >= 0:
            cf = c[conf:]
            comp_txt = secao(cf, r"\bcomponents", r"\bconnectors\s*:")
            info["inst"] = []
            for im in re.finditer(r"(\w+)\s*:\s*(\w+)\s*(\[[^\]]*\])?\s*\{", comp_txt):
                ib = comp_txt[im.end():fecha(comp_txt, im.end() - 1)]
                info["inst"].append((im.group(1), im.group(2), im.group(3) or "",
                                     re.findall(r"(\w+)\s*:\s*\w+\s*;", ib)))
            con_txt = secao(cf, r"\bconnectors", r"\bdelegations\s*:|\Z")
            info["conn"] = re.findall(r"(\w+)\s*:\s*(\w+)\s+bindings\s+(\w+)\s*=\s*(\w+)", con_txt)
            del_txt = secao(cf, r"\bdelegations", r"\Z")
            info["deleg"] = re.findall(r"(\w+)\s+to\s+(\w+)", del_txt)
        M["comps"][nome] = info

    # requisitos (aninhados)
    M["reqs"] = []

    def varre(txt, pai):
        pos = 0
        while True:
            m = re.compile(r"\bRequirement\s+(\w+)\s*\(\s*([\d.]+)\s*\)\s*\{").search(txt, pos)
            if not m:
                return
            i = m.end() - 1
            j = fecha(txt, i)
            corpo = txt[i + 1:j]
            # clausulas diretas: remove sub-blocos Requirement
            direto, p2 = "", 0
            while True:
                s = re.compile(r"\bRequirement\s+\w+\s*\(").search(corpo, p2)
                if not s:
                    direto += corpo[p2:]
                    break
                direto += corpo[p2:s.start()]
                p2 = fecha(corpo, corpo.index("{", s.end())) + 1
            sat = re.search(r"satisfied by\s+(.*?);", direto, re.S)
            der = re.search(r"derive\s+(.*?);", direto, re.S)
            tx = re.search(r'text\s*=\s*"((?:[^"\\]|\\.)*)"', direto)
            M["reqs"].append({
                "id": m.group(2), "nome": m.group(1), "pai": pai, "texto": tx.group(1) if tx else "",
                "sat": [x.strip() for x in sat.group(1).split(",")] if sat else [],
                "der": [x.strip() for x in der.group(1).split(",")] if der else [],
            })
            varre(corpo, m.group(2))
            pos = j + 1

    varre(t, None)

    # comportamento
    M["atividades"] = {}
    M["datastores"] = {}   # atividade -> [(nome, tipo)]
    for m, c in blocos(t, r"\bactivity def\s+(\w+)\s*\("):
        M["atividades"][m.group(1)] = re.findall(r"(\w+)\s*:\s*(\w+AN)\s*\{", c)
        M["datastores"][m.group(1)] = re.findall(r"\bdatastore\s+(\w+)\s*:\s*(\w+)", c)
    M["acoes"] = {}
    for m, c in blocos(t, r"\baction def\s+(\w+)\s*\("):
        post = re.search(r"post-condition\s+(\w+)", c)
        pre = re.search(r"pre-condition\s+(\w+)", c)
        M["acoes"][m.group(1)] = {"post": post.group(1) if post else None,
                                  "pre": pre.group(1) if pre else None}
    M["restricoes"] = {}
    for m, c in blocos(t, r"(?m)^\s*constraint\s+(\w+)\s*\("):
        M["restricoes"][m.group(1)] = " ".join(c.split()).replace("equation = ", "")
    M["executaveis"] = {}  # nome -> {"params": [...], "saida": tipo, "corpo": texto}
    for m, c in blocos(t, r"\bexecutable def\s+(\w+)\s*\("):
        cab = t[m.end():t.index("{", m.end())]
        M["executaveis"][m.group(1)] = {
            "params": re.findall(r"\bin\s+(\w+)\s*:\s*(\w+)", cab),
            "saida": re.search(r"\bout\s+(\w+)", cab).group(1), "corpo": c}
    M["alocacoes"], M["alocExec"] = [], []
    am = re.search(r"\ballocations\s*\{(.*?)\}", t, re.S)
    if am:
        M["alocacoes"] = re.findall(r"activity\s+(\w+)\s+to\s+(\w+)", am.group(1))
        M["alocExec"] = re.findall(r"executable\s+(\w+)\s+to\s+(\w+)", am.group(1))
    return M
