# Builds the report. Run:  python3 build_report.py
# Each s*.py file writes one part of the report. Figures are read from flocking_logs/plots.
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rlib import Ctx  # noqa: E402

OUT = os.path.join(HERE, 'MRS_Lab1_Lab2_Report.docx')
PARTS = ['s0_title', 's1_system', 's2_approach', 's3_lab1', 's4_lab2', 's5_video', 's6_code', 's7_conclusion']


def run_all(labels):
    ctx = Ctx(labels)
    for name in PARTS:
        if os.path.exists(os.path.join(HERE, name + '.py')):
            mod = importlib.import_module(name)
            importlib.reload(mod)
            mod.build(ctx)
    return ctx


if __name__ == '__main__':
    first = run_all({})            # first pass: collect the numbers of figures, tables, sections
    final = run_all(first.new_labels)
    final.save(OUT)
    print('saved', OUT)
    missing = [k for k in first.new_labels if first.new_labels[k] != final.new_labels.get(k)]
    print('figures:', final.n['fig'], 'tables:', final.n['tab'], 'equations:', final.n['eq'])
