"""Run the full pipeline in order. Usage: python src/run_all.py"""
import subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = sorted(p for p in HERE.glob('[0-9][0-9]_*.py'))

for step in STEPS:
    t0 = time.time()
    print(f'\n=== {step.name}', flush=True)
    r = subprocess.run([sys.executable, str(step)], cwd=HERE)
    if r.returncode != 0:
        sys.exit(f'{step.name} failed with exit code {r.returncode}')
    print(f'--- {step.name} done in {time.time() - t0:.1f}s', flush=True)
print('\nAll steps completed. Results in results/, figures in paper/figures/.')
