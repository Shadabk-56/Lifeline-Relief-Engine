# LIFELINE - Iteration 1 submission (group 31)

Easiest: open `generator/generator.ipynb`, run all cells; then `validator/validator.ipynb`, run all cells.
(Notebooks are built from the .py files by `python docs/build_notebooks.py`.)

Or from the command line, in this folder:

    python generator/main.py --seed 31 --out cases.xlsx
    python validator/validate.py cases.xlsx
    python validator/make_broken.py cases.xlsx && python validator/make_report.py cases.xlsx validation_report.txt
    python docs/build_proposal.py proposal.pdf

Contents: cases.xlsx, generator/, validator/ (+ tests/), validation_report.txt, approach.md / approach.pdf,
proposal.pdf, repository.txt, members.txt.
