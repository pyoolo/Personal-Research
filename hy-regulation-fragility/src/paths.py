"""Shared paths. Every script runs with the working directory set to data/interim."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
RAW_BBG = ROOT / "data" / "raw" / "bloomberg"
RAW_NYFED = ROOT / "data" / "raw" / "nyfed"
INTERIM = ROOT / "data" / "interim"
RESULTS = ROOT / "results"
FIGURES = ROOT / "paper" / "figures"

for _p in (INTERIM, RESULTS, FIGURES):
    _p.mkdir(parents=True, exist_ok=True)
os.chdir(INTERIM)
