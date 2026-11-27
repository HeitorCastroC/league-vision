import numpy as np
import pandas as pd
from scipy import stats
from common import ROOT, load_config, ensure_dirs, save_json

def descriptive(x):
    x = pd.Series(x).dropna()
    q1, q3 = x.quantile([.25, .75])
    mean = x.mean()
    return {
        "n": int(x.size), "mean": mean, "median": x.median(),
        "std": x.std(ddof=1), "min": x.min(), "q1": q1, "q3": q3,
        "iqr": q3-q1, "max": x.max(),
        "cv_percent": (x.std(ddof=1)/mean*100) if mean else None,
    }

def main():
    cfg = load_config(); ensure_dirs()
    alpha = cfg["analysis"]["alpha"]
    df = pd.read_csv(ROOT / cfg["dataset"]["processed_csv"])
    d = df["difference_vpm"].dropna().to_numpy()

    # H1: média da diferença > 0. O scipy retorna p bilateral; convertemos para unilateral.
    t_stat, p_two = stats.ttest_1samp(d, popmean=0)
    p_one = p_two/2 if t_stat > 0 else 1-p_two/2
    se = stats.sem(d)
    ci_two = stats.t.interval(1-alpha, len(d)-1, loc=np.mean(d), scale=se)
    # Limite inferior unilateral de 95% para H1 > 0.
    lower_one = np.mean(d) - stats.t.ppf(1-alpha, len(d)-1)*se
    wil = stats.wilcoxon(d, alternative="greater", zero_method="wilcox")
    effect_dz = np.mean(d)/np.std(d, ddof=1)

    rng = np.random.default_rng(cfg["analysis"]["random_seed"])
    boot = np.array([rng.choice(d, len(d), replace=True).mean()
                     for _ in range(cfg["analysis"]["bootstrap_iterations"])])
    boot_ci = np.quantile(boot, [alpha/2, 1-alpha/2])

    desc = pd.DataFrame({
        "vencedora": descriptive(df.winner_vpm),
        "derrotada": descriptive(df.loser_vpm),
        "diferenca": descriptive(df.difference_vpm),
    }).T
    desc.to_csv(ROOT / "outputs/tables/descriptive_statistics.csv")

    result = {
        "alpha": alpha,
        "hypotheses": {"H0": "mu_D <= 0", "H1": "mu_D > 0"},
        "paired_t_test": {"t": t_stat, "df": len(d)-1, "p_one_sided": p_one,
                          "mean_difference": np.mean(d), "ci95_two_sided": ci_two,
                          "lower_bound_95_one_sided": lower_one, "cohens_dz": effect_dz,
                          "decision": "rejeitar H0" if p_one < alpha else "nao rejeitar H0"},
        "wilcoxon_sensitivity": {"statistic": wil.statistic, "p_one_sided": wil.pvalue},
        "bootstrap_mean_ci95": boot_ci,
        "proportion_winner_higher_vision": float(np.mean(d > 0)),
    }
    save_json(result, "outputs/tables/hypothesis_test.json")
    print(pd.Series(result["paired_t_test"], name="value"))

if __name__ == "__main__":
    main()
