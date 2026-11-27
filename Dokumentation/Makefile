LATEX 	  = latex -synctex=1
PDFLATEX  = pdflatex
XELATEX   = xelatex
DVIPS	  = dvips -e0
DVIPDFM   = dvipdfmx -q -V 5
PPOWER4   = ppower4
MPOST	 = mpost
CP		= cp -a
PREVIEW   = open
MAKEINDEX = makeindex
BIBTEX	= biber

all:
	$(XELATEX) main.tex

bib:
	$(BIBTEX) main

dbl:
	$(XELATEX) main.tex
	$(XELATEX) main.tex

full:
	$(XELATEX) main.tex
	$(BIBTEX) main
	$(XELATEX) main.tex
	$(XELATEX) main.tex
