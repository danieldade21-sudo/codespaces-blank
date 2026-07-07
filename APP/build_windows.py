import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
output_dir = BASE_DIR / "dist"
build_dir = BASE_DIR / "build"

if output_dir.exists():
    shutil.rmtree(output_dir)
if build_dir.exists():
    shutil.rmtree(build_dir)

cmd = [
    sys.executable,
    "-m",
    "PyInstaller",
    "--noconsole",
    "--onefile",
    "--name",
    "AnalizadorInventario",
    str(BASE_DIR / "desktop_app.py"),
]

print("Generando ejecutable para Windows...")
subprocess.run(cmd, check=True, cwd=BASE_DIR)
exe_name = "AnalizadorInventario.exe" if os.name == "nt" else "AnalizadorInventario"
print("Listo. El ejecutable quedó en:", output_dir / exe_name)
