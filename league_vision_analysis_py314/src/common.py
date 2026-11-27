from pathlib import Path
import json
import yaml

ROOT = Path(__file__).resolve().parents[1]

def load_config():
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)

def ensure_dirs():
    for p in ["data/raw", "data/processed", "outputs/figures", "outputs/tables"]:
        (ROOT / p).mkdir(parents=True, exist_ok=True)

def save_json(obj, relative_path):
    path = ROOT / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=str)
