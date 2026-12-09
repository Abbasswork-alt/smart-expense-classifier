"""Execute and checkpoint the expanded comparison notebook after each cell."""
from pathlib import Path
import os
import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "4"
path = ROOT / "notebooks/05_scaled_unified_model_comparison.ipynb"
nb = nbformat.read(path, as_version=4)


def save_cell(**kwargs):
    nbformat.write(nb, path)
    print("Saved executed cell", kwargs.get("cell_index"), flush=True)


client = NotebookClient(nb, timeout=-1, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}},
                        on_cell_executed=save_cell)
try:
    client.execute()
finally:
    nbformat.write(nb, path)
print("Completed all 12 models and saved the executed notebook.", flush=True)
