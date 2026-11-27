import subprocess
import sys

for script in ["src/01_download.py", "src/02_prepare.py", "src/03_analyze.py", "src/04_visualize.py"]:
    print(f"\n=== Executando {script} ===")
    subprocess.run([sys.executable, script], check=True)
print("\nAnálise concluída. Consulte outputs/figures e outputs/tables.")
