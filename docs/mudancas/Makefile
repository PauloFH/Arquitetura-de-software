# make          : gera as tabelas a partir dos modelos, confere o texto e compila main.pdf
# make tabelas  : so as tabelas (tabelas/*.tex)
# make verificar: confere identificadores e fatos contra as fontes
.PHONY: all tabelas verificar pdf clean

all: tabelas verificar pdf

tabelas:
	python3 gerar-tabelas.py

verificar:
	python3 verificar.py

pdf:
	latexmk -pdf -g -interaction=nonstopmode main.tex

# clean preserva o main.pdf (versionado); apague-o a mao se quiser.
clean:
	latexmk -c
	rm -rf __pycache__
