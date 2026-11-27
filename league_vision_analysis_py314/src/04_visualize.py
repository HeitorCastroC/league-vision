import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from common import ROOT, load_config, ensure_dirs

DPI = 180

def save(name):
    plt.tight_layout()
    plt.savefig(ROOT / "outputs/figures" / name, dpi=DPI, bbox_inches="tight")
    plt.close()

def main():
    cfg = load_config(); ensure_dirs()
    df = pd.read_csv(ROOT / cfg["dataset"]["processed_csv"])
    sns.set_theme(style="whitegrid", context="talk")

    long = df[["winner_vpm", "loser_vpm"]].rename(columns={
        "winner_vpm": "Vencedora", "loser_vpm": "Derrotada"
    }).melt(var_name="Resultado", value_name="Visão por minuto")
    plt.figure(figsize=(9, 6))
    sns.boxplot(data=long, x="Resultado", y="Visão por minuto", hue="Resultado",
                palette={"Vencedora":"#2E7D32", "Derrotada":"#C62828"}, legend=False,
                showfliers=False)
    plt.title("Visão por minuto: vencedoras vs. derrotadas")
    save("01_boxplot_vencedora_derrotada.png")

    plt.figure(figsize=(10, 6))
    sns.histplot(df.difference_vpm, bins=40, kde=True, color="#1565C0")
    plt.axvline(0, color="black", linestyle="--", linewidth=1.5, label="Sem diferença")
    plt.axvline(df.difference_vpm.mean(), color="#F57C00", linewidth=2,
                label=f"Média = {df.difference_vpm.mean():.3f}")
    plt.xlabel("Diferença de visão por minuto (vencedora - derrotada)")
    plt.ylabel("Número de partidas")
    plt.title("Distribuição das diferenças pareadas")
    plt.legend()
    save("02_histograma_diferencas.png")

    plt.figure(figsize=(8, 8))
    stats.probplot(df.difference_vpm, dist="norm", plot=plt)
    plt.title("Gráfico Q-Q das diferenças")
    plt.xlabel("Quantis teóricos")
    plt.ylabel("Diferenças observadas")
    save("03_qqplot_diferencas.png")

    plt.figure(figsize=(8, 8))
    sns.scatterplot(data=df, x="loser_vpm", y="winner_vpm", alpha=.35,
                    color="#5E35B1", edgecolor=None)
    lo = min(df.loser_vpm.min(), df.winner_vpm.min())
    hi = max(df.loser_vpm.max(), df.winner_vpm.max())
    plt.plot([lo, hi], [lo, hi], "k--", label="y = x")
    plt.xlabel("Visão/min da equipe derrotada")
    plt.ylabel("Visão/min da equipe vencedora")
    plt.title("Comparação pareada por partida")
    plt.legend()
    save("04_dispersao_pareada.png")

    # Médias com IC95% paramétrico.
    summary = []
    for label, col in [("Vencedora", "winner_vpm"), ("Derrotada", "loser_vpm")]:
        x = df[col].dropna()
        ci = stats.t.interval(.95, len(x)-1, loc=x.mean(), scale=stats.sem(x))
        summary.append((label, x.mean(), x.mean()-ci[0], ci[1]-x.mean()))
    s = pd.DataFrame(summary, columns=["Resultado", "Média", "Erro inferior", "Erro superior"])
    plt.figure(figsize=(8, 6))
    plt.errorbar(s.Resultado, s.Média, yerr=[s["Erro inferior"], s["Erro superior"]],
                 fmt="o", markersize=10, capsize=8, color="#00695C")
    plt.ylabel("Média de visão por minuto")
    plt.title("Médias e intervalos de confiança de 95%")
    save("05_medias_ic95.png")
    print("Gráficos gerados em outputs/figures/")

if __name__ == "__main__":
    main()
