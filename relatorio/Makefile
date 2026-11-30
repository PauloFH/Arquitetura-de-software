D = ../diagramas
FIG = figuras

# Os SVGs tem espacos/parenteses no nome: o laco de shell converte cada um
# para um nome seguro em $(FIG)/ (destino|origem sem extensao).
define MAPA
requisitos|Requirements Diagram
pacotes|Package Diagram
bdd-tipos|Block Definition Diagram (Structural BDD)_2
bdd-portas|Block Definition Diagram (Structural BDD)
bdd-conectores|Block Definition Diagram (Structural BDD)_3
bdd-componentes|Block Definition Diagram (Structural BDD)_4
bdd-modulos|Block Definition Diagram (Structural BDD)_1
ibd-sistema|Internal Block Diagram (Structural IBD)_3
ibd-entrada|Internal Block Diagram (Structural IBD)_4
ibd-saida|Internal Block Diagram (Structural IBD)_1
ibd-pagamento|Internal Block Diagram (Structural IBD)_2
ibd-vagas|Internal Block Diagram (Structural IBD)_5
ibd-administracao|Internal Block Diagram (Structural IBD)
ad-entrada|AD EntradaAC
ad-pagamento|AD PagamentoAC
ad-saida|AD SaidaAC
ad-vagas|AD VagasAC
ad-administracao|AD AdministracaoAC
pd-calcular-tarifa|PD CalcularTarifaAN
pd-registrar-pagamento|PD RegistrarPagamentoAN
pd-verificar-liberacao-entrada|PD VerificarLiberacaoEntradaAN
pd-verificar-liberacao-saida|PD VerificarLiberacaoSaidaAN
pd-registrar-saida|PD RegistrarSaidaAN
endef
export MAPA

.PHONY: all figuras tabelas pdf clean
all: tabelas figuras pdf

tabelas:
	python3 gerar-tabelas.py

figuras:
	@mkdir -p $(FIG)
	@printf '%s\n' "$$MAPA" | while IFS='|' read -r dst src; do \
	  rsvg-convert -f pdf -o "$(FIG)/$$dst.pdf" "$(D)/$$src.svg" || exit 1; \
	done

pdf:
	latexmk -pdf -interaction=nonstopmode main.tex

clean:
	latexmk -C
	rm -f $(FIG)/*.pdf
