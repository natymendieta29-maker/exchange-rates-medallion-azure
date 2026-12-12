import sys,time
from pathlib import Path
import papermill as pm


ROOT = Path(__file__).parent

NOTEBOOKS = [
    "01_ingesta_tasas_cambio.ipynb",
    "02_limpieza_transformacion.ipynb",
    "03_metricas_agregaciones.ipynb"
]

OUT = ROOT/"runs"
OUT.mkdir(exist_ok=True)

for nb in NOTEBOOKS:
    src = ROOT/nb
    out = OUT / f"{src.stem}_{time.strftime('%Y%m%d_%H%M%S')}.ipynb"
    t0 = time.time()
    print(f"{nb}")
    try:
        pm.execute_notebook(src, out, cwd= src.parent, kernel_name="python3")
    except Exception as e:
        print(f"X Falló {nb}: {e}")
        sys.exit(1)
    print(f"{nb} ({time.time()- t0:.0f}s)")