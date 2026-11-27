from pathlib import Path
import pandas as pd
from common import ROOT, load_config, ensure_dirs, save_json


def main():
    cfg = load_config()
    ensure_dirs()
    dcfg = cfg["dataset"]
    csv_path = ROOT / dcfg.get("local_csv", "data/raw/league_data.csv")
    if not csv_path.exists():
        raise FileNotFoundError(
            f"CSV nao encontrado em: {csv_path}\n"
            "Coloque o dataset nesse caminho ou ajuste dataset.local_csv no config.yaml."
        )
    print(f"Validando CSV local: {csv_path}")
    options = {
        "sep": dcfg.get("csv_separator") or ",",
        "encoding": dcfg.get("csv_encoding") or "utf-8",
    }
    try:
        df = pd.read_csv(csv_path, nrows=1000, **options)
        row_count = sum(
            len(chunk)
            for chunk in pd.read_csv(
                csv_path,
                usecols=[df.columns[0]],
                chunksize=250_000,
                **options,
            )
        )
    except UnicodeDecodeError:
        options["encoding"] = "latin-1"
        df = pd.read_csv(csv_path, nrows=1000, **options)
        row_count = sum(
            len(chunk)
            for chunk in pd.read_csv(
                csv_path,
                usecols=[df.columns[0]],
                chunksize=250_000,
                **options,
            )
        )
    save_json({
        "origin": str(csv_path.relative_to(ROOT)),
        "rows": row_count,
        "columns": list(df.columns),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
    }, "outputs/tables/dataset_schema.json")
    print(f"CSV validado | {row_count:,} linhas | {len(df.columns)} colunas")


if __name__ == "__main__":
    main()
