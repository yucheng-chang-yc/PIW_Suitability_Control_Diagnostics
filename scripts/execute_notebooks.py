from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = [
    ROOT / "notebooks/01_case_walkthrough.ipynb",
    ROOT / "notebooks/02_methodology_and_robustness.ipynb",
    ROOT / "notebooks/zh-TW/01_case_walkthrough.ipynb",
    ROOT / "notebooks/zh-TW/02_methodology_and_robustness.ipynb",
]
for path in NOTEBOOKS:
    nb = nbf.read(path, as_version=4)
    executed = NotebookClient(nb, timeout=240, kernel_name="python3", resources={"metadata":{"path":str(ROOT)}}).execute()
    nbf.write(executed, path)
    print(f"executed: {path.relative_to(ROOT)}")
