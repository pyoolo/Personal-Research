results:
	python src/run_all.py

paper:
	cd paper && latexmk -pdf -interaction=nonstopmode main.tex && latexmk -c

all: results paper

clean:
	rm -rf data/interim/*
	cd paper && latexmk -C

.PHONY: results paper all clean
