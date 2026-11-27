# Projeto: visão de mapa e vitória no League of Legends

Pipeline reprodutível para ler localmente o dataset público `renecotyfanboy/leagueData`, limpar partidas, formar pares vencedor-perdedor, testar a hipótese e gerar gráficos para a P2 de Estatística e Probabilidade.

## Pergunta de pesquisa

Equipes vencedoras apresentam maior pontuação média de visão por minuto do que as equipes derrotadas na mesma partida?

- **H0:** μD ≤ 0
- **H1:** μD > 0
- **D:** VPM da equipe vencedora menos VPM da equipe derrotada
- **Teste principal:** teste t pareado unilateral, α = 0,05
- **Sensibilidade:** Wilcoxon pareado unilateral e IC bootstrap

## Estrutura

```text
league_vision_analysis/
├── config.yaml
├── requirements.txt
├── run_all.py
├── src/
│   ├── 01_download.py
│   ├── 02_prepare.py
│   ├── 03_analyze.py
│   └── 04_visualize.py
├── data/raw/
├── data/processed/
└── outputs/
    ├── figures/
    └── tables/
```

## Instalação

Requer Python 3.11 ou mais recente, incluindo Python 3.14.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run_all.py
```

### Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_all.py
```

## Uso com um CSV já baixado

Coloque o arquivo em:

```text
data/raw/league_dataframe.csv
```

`01_download.py` valida esse CSV, e `02_prepare.py` lê os dados diretamente dele. O caminho padrão pode ser alterado em `dataset.local_csv` no `config.yaml`.

Para usar outro nome ou caminho, altere:

```yaml
dataset:
  local_csv: data/raw/meu_arquivo.csv
```

O separador padrão é vírgula. Para arquivos com outro separador, defina `csv_separator` explicitamente, por exemplo `csv_separator: ";"`.

## Execução por etapa

```bash
python src/01_download.py
python src/02_prepare.py
python src/03_analyze.py
python src/04_visualize.py
```

## Saídas

### Tabelas

- `dataset_schema.json`: nomes e tipos das colunas encontradas.
- `cleaning_report.json`: números da limpeza e nomes de colunas detectados.
- `analysis_sample.csv`: amostra final de partidas pareadas.
- `descriptive_statistics.csv`: média, mediana, DP, quartis, IQR e CV.
- `hypothesis_test.json`: t, p-valor unilateral, IC95%, Cohen dz, Wilcoxon e bootstrap.

### Figuras

1. Boxplot vencedora versus derrotada.
2. Histograma das diferenças pareadas.
3. Q-Q plot das diferenças.
4. Dispersão pareada com linha y=x.
5. Médias com intervalos de confiança de 95%.

## Adaptação ao schema real

O script tenta reconhecer automaticamente variantes como `gameId`, `matchId`, `teamId`, `visionScore`, `gameDuration` e `timePlayed`. Se uma coluna essencial não for localizada:

1. execute `python src/01_download.py`;
2. abra `outputs/tables/dataset_schema.json`;
3. informe os nomes corretos na seção `columns` de `config.yaml`;
4. execute novamente a partir de `02_prepare.py`.

## Regras de limpeza

- remove duplicações por partida e jogador;
- elimina valores ausentes nas variáveis essenciais;
- mantém partidas com pelo menos 15 minutos;
- exige duas equipes, cinco jogadores por equipe e exatamente uma equipe vencedora;
- soma `visionScore` dentro da equipe;
- divide pelo tempo em minutos;
- sorteia até 2.000 partidas únicas com semente 42.

## Cuidados de interpretação

O estudo é observacional. Um resultado significativo demonstra associação, não causalidade. A liderança na partida pode facilitar o controle de visão. O dataset também representa o servidor EUW e foi construído a partir de jogadores ativos selecionados por divisão.

## Fonte

- Dataset: https://huggingface.co/datasets/renecotyfanboy/leagueData/viewer
- Estatísticas: Riot Games MATCH-V5 API

## Compatibilidade com Python 3.14

Esta edição não usa `datasets`, `pyarrow` nem arquivos Parquet. Ela lê e grava CSV diretamente, evitando a compilação do `pyarrow` no Windows com Python 3.14.

Coloque o arquivo em `data/raw/league_dataframe.csv` e execute `python run_all.py`.
