import numpy as np
import pandas as pd
from common import ROOT, load_config, ensure_dirs, save_json

CANDIDATES = {
    "match_id": ["gameId", "matchId", "game_id", "match_id"],
    "start_timestamp": ["gameStartTimestamp", "startTimestamp", "game_start_timestamp"],
    "player_id": ["puuid", "summonerId", "participantId"],
    "win": ["win", "victory"],
    "vision_score": ["visionScore", "vision_score"],
    "duration": ["gameDuration", "timePlayed", "game_duration", "duration"],
    "elo": ["elo", "tier", "rank"],
}


def resolve_columns(df, configured):
    resolved = {}
    for role, options in CANDIDATES.items():
        manual = configured.get(role)
        resolved[role] = manual if manual and manual in df.columns else next((c for c in options if c in df.columns), None)
    required = ["start_timestamp", "player_id", "win", "vision_score", "duration"]
    missing = [r for r in required if resolved[r] is None]
    if missing:
        raise KeyError(
            f"Colunas essenciais nao detectadas: {missing}. "
            "Consulte outputs/tables/dataset_schema.json e ajuste config.yaml."
        )
    return resolved


def numeric_series(s):
    """Converte inteiros exportados com separador de milhar, ex.: 1,712,705,186,173."""
    text = s.astype(str).str.strip().str.replace(",", "", regex=False)
    return pd.to_numeric(text, errors="coerce")


def boolean_series(s):
    text = s.astype(str).str.strip().str.lower()
    mapped = text.map({
        "true": True, "1": True, "yes": True, "win": True, "victory": True,
        "false": False, "0": False, "no": False, "lose": False, "loss": False, "defeat": False,
    })
    return mapped.astype("boolean")


def duration_minutes(s):
    x = numeric_series(s)
    # No MATCH-V5, gameDuration/timePlayed e expresso em segundos.
    return x / 60.0


def main():
    cfg = load_config(); ensure_dirs()
    raw = ROOT / cfg["dataset"]["local_csv"]
    dcfg = cfg["dataset"]
    read_options = {
        "sep": dcfg.get("csv_separator") or ",",
        "encoding": dcfg.get("csv_encoding") or "utf-8",
    }
    try:
        header = pd.read_csv(raw, nrows=0, **read_options)
        col = resolve_columns(header, cfg.get("columns", {}))
        keep = list(dict.fromkeys(v for v in col.values() if v is not None))
        df = pd.read_csv(raw, usecols=keep, **read_options)
    except UnicodeDecodeError:
        read_options["encoding"] = "latin-1"
        header = pd.read_csv(raw, nrows=0, **read_options)
        col = resolve_columns(header, cfg.get("columns", {}))
        keep = list(dict.fromkeys(v for v in col.values() if v is not None))
        df = pd.read_csv(raw, usecols=keep, **read_options)

    initial = len(df)
    d = df[keep].copy().rename(columns={v: k for k, v in col.items() if v is not None})

    # Remove linhas de metadados do visualizador e valores nao convertiveis.
    d["start_timestamp"] = numeric_series(d["start_timestamp"])
    d["duration_minutes"] = duration_minutes(d["duration"])
    d["vision_score"] = numeric_series(d["vision_score"])
    d["win"] = boolean_series(d["win"])
    d["player_id"] = d["player_id"].astype(str).str.strip()
    d = d.dropna(subset=["start_timestamp", "duration_minutes", "vision_score", "win", "player_id"])
    d = d[d["player_id"].ne("") & d["player_id"].ne("nan")]
    after_type_cleaning = len(d)

    # Se nao houver matchId, o timestamp de inicio passa a ser o identificador da partida.
    # Mesmo quando matchId existir, timestamp permanece como fallback auditavel.
    if col.get("match_id") is not None:
        d["match_id"] = d["match_id"].astype(str).str.strip()
        bad_id = d["match_id"].isin(["", "nan", "None"])
        d.loc[bad_id, "match_id"] = "ts_" + d.loc[bad_id, "start_timestamp"].astype("int64").astype(str)
    else:
        d["match_id"] = "ts_" + d["start_timestamp"].astype("int64").astype(str)

    d = d.drop_duplicates(["match_id", "player_id"])
    after_duplicates = len(d)
    d = d[(d["duration_minutes"] >= cfg["analysis"]["min_duration_minutes"]) & (d["vision_score"] >= 0)]

    # Regra de validade solicitada: exatamente 10 jogadores unicos no mesmo timestamp,
    # sendo exatamente 5 vencedores e 5 perdedores.
    match_check = d.groupby("match_id").agg(
        rows=("player_id", "size"),
        unique_players=("player_id", "nunique"),
        winners=("win", lambda x: int(x.fillna(False).sum())),
        losers=("win", lambda x: int((~x.fillna(False)).sum())),
        unique_timestamps=("start_timestamp", "nunique"),
        duration_spread=("duration_minutes", lambda x: float(x.max() - x.min())),
    )
    valid_mask = (
        (match_check["rows"] == 10) &
        (match_check["unique_players"] == 10) &
        (match_check["winners"] == 5) &
        (match_check["losers"] == 5) &
        (match_check["unique_timestamps"] == 1) &
        (match_check["duration_spread"] <= 1/60)  # tolerancia de 1 segundo
    )
    valid_ids = match_check.index[valid_mask]
    valid_rows = d[d["match_id"].isin(valid_ids)].copy()

    # O campo win isola os dois times, sem depender de teamId.
    team = valid_rows.groupby(["match_id", "win"], as_index=False).agg(
        players=("player_id", "nunique"),
        vision_score=("vision_score", "sum"),
        duration_minutes=("duration_minutes", "median"),
        start_timestamp=("start_timestamp", "first"),
    )
    team["vision_per_minute"] = team["vision_score"] / team["duration_minutes"]

    wide = team.pivot(index="match_id", columns="win", values="vision_per_minute")
    if len(wide) == 0:
        raise ValueError(
            "Nenhuma partida valida encontrada. Sao exigidos exatamente 10 jogadores unicos, "
            "5 win=true e 5 win=false para o mesmo gameStartTimestamp."
        )
    pairs = pd.DataFrame({
        "match_id": wide.index,
        "loser_vpm": wide[False],
        "winner_vpm": wide[True],
    }).dropna().reset_index(drop=True)
    timestamps = team.drop_duplicates("match_id").set_index("match_id")["start_timestamp"]
    pairs["gameStartTimestamp"] = pairs["match_id"].map(timestamps).astype("int64")
    pairs["difference_vpm"] = pairs["winner_vpm"] - pairs["loser_vpm"]

    n = min(cfg["analysis"]["sample_matches"], len(pairs))
    pairs = pairs.sample(n=n, random_state=cfg["analysis"]["random_seed"]).reset_index(drop=True)
    out = ROOT / cfg["dataset"]["processed_csv"]
    out.parent.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(out, index=False)
    pairs.to_csv(ROOT / "outputs/tables/analysis_sample.csv", index=False)
    match_check.reset_index().to_csv(ROOT / "outputs/tables/match_validation.csv", index=False)

    save_json({
        "resolved_columns": col,
        "match_identifier_strategy": "matchId quando disponivel; caso contrario gameStartTimestamp",
        "team_strategy": "win=true versus win=false",
        "initial_rows": initial,
        "rows_after_type_cleaning": after_type_cleaning,
        "rows_after_deduplication": after_duplicates,
        "candidate_matches": len(match_check),
        "valid_matches_exactly_10_players_5v5": int(valid_mask.sum()),
        "discarded_matches": int((~valid_mask).sum()),
        "sampled_matches": len(pairs),
    }, "outputs/tables/cleaning_report.json")
    print(f"Partidas candidatas: {len(match_check):,}")
    print(f"Partidas validas (10 jogadores, 5 vencedores, 5 perdedores): {valid_mask.sum():,}")
    print(f"Partidas descartadas: {(~valid_mask).sum():,}")
    print(f"Amostra pronta: {len(pairs):,} partidas em {out}")


if __name__ == "__main__":
    main()
