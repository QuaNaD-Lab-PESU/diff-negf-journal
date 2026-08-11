# diff-negf-journal -- reproducibility driver
PY ?= python3
PAPER_DIR := paper

.PHONY: all verify figures paper rerun-layer1 rerun-layer2 submodules clean

all: verify paper

submodules:
	git submodule update --init --recursive

verify: submodules
	$(PY) verify/check_claims.py --claims verify/claims.yaml

figures: submodules
	$(PY) verify/make_figures.py --out $(PAPER_DIR)/figs

paper:
	cd $(PAPER_DIR) && pdflatex -interaction=nonstopmode main.tex \
	  && pdflatex -interaction=nonstopmode main.tex \
	  && pdflatex -interaction=nonstopmode main.tex

rerun-layer1: submodules
	$(MAKE) -C components/diff-negf all

rerun-layer2: submodules
	$(MAKE) -C components/diff-negf-synaptic all

clean:
	cd $(PAPER_DIR) && rm -f *.aux *.log *.out *.bbl *.blg
