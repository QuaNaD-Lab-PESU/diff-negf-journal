# diff-negf-journal -- reproducibility driver
PY ?= python3
PAPER_DIR := paper

.PHONY: all verify verify-fast figures paper rerun-layer1 rerun-layer2 submodules clean

all: verify paper

submodules:
	git submodule update --init --recursive

verify: submodules
	$(PY) verify/check_claims.py

# Assertions only: skips the slow re-optimisation and figure regeneration.
verify-fast: submodules
	$(PY) verify/check_claims.py --fast --no-figures --quiet

figures: submodules
	$(PY) verify/make_figures.py --out $(PAPER_DIR)/figs

paper:
	cd $(PAPER_DIR) && pdflatex -interaction=nonstopmode main.tex \
	  && pdflatex -interaction=nonstopmode main.tex \
	  && pdflatex -interaction=nonstopmode main.tex

# Heavy regeneration: rebuilds artefacts rather than checking them.
rerun-layer1: submodules
	cd components/diff-negf/surrogate && $(PY) generate_dataset.py \
	  && $(PY) generate_ood_splits.py && $(PY) train_fno_mlp.py \
	  && $(PY) evaluate_worstcase.py
	cd components/diff-negf/inverse_design && $(PY) multiseed_sweep.py \
	  && $(PY) sweep_statistics.py

rerun-layer2: submodules
	$(MAKE) -C components/diff-negf-synaptic reproduce-s2 reproduce-s4

clean:
	cd $(PAPER_DIR) && rm -f *.aux *.log *.out *.bbl *.blg
