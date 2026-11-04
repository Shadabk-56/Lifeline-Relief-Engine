# LIFELINE validator

Notebook: open `validator/validator.ipynb` and run all cells (validates, builds the tests, writes `validation_report.txt`).

    python validator/validate.py cases.xlsx            # prints PASS or the broken rules for every case
    python validator/make_broken.py cases.xlsx         # rebuilds validator/tests/ (2 valid, 33 broken copies)
    python validator/make_report.py cases.xlsx validation_report.txt

The validator never imports the generator. It re-reads the workbook and recomputes every count, length,
connectivity fact, planted object, claim (with different algorithms from the generator), signature rule,
variety rule and trap rule (checks V1-V8). `--partial` skips the 50-case and cross-case rules and is used
only for the single-case test workbooks.
