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

- lê apenas as colunas necessárias, reconhecendo nomes alternativos ou os nomes definidos em `columns` no `config.yaml`; tenta UTF-8 e, se houver erro de decodificação, tenta Latin-1;
- converte timestamp, duração e `visionScore` para valores numéricos, interpreta formatos booleanos comuns no campo de vitória e remove linhas sem esses valores ou sem identificador de jogador válido;
- converte a duração de segundos para minutos e identifica a partida por `matchId` quando disponível; se ele faltar, usa `gameStartTimestamp`;
- remove registros repetidos do mesmo jogador na mesma partida, mantém duração de pelo menos 15 minutos e descarta pontuações de visão negativas;
- valida cada partida: exige exatamente 10 registros e 10 jogadores distintos, cinco vencedores e cinco derrotados, um timestamp de início e duração consistente entre jogadores (tolerância de um segundo);
- agrupa os jogadores por resultado (`win=true` ou `win=false`), soma a pontuação de visão de cada equipe e divide essa soma pela mediana da duração dos seus jogadores, obtendo visão por minuto (VPM);
- pareia VPM vencedora e derrotada pela partida e calcula a diferença `vencedora - derrotada`; seleciona até 2.000 partidas sem reposição, com semente 42, para análise e gráficos.

## Descrição do tratamento e da análise

O arquivo analisado contém 2.997.254 linhas. Após a conversão dos tipos e a remoção de ausências inválidas, permaneceram 2.997.254 linhas; a deduplicação por partida e jogador reduziu esse total a 2.888.361. Foram identificadas 288.849 partidas candidatas: 288.575 atenderam aos critérios de partida completa e 274 foram descartadas. A amostra final contém 2.000 partidas, selecionadas aleatoriamente de forma reproduzível. Esses totais são os registrados nos artefatos atuais e podem mudar se o CSV, a configuração ou o código mudar.

### Medidas calculadas

Para cada partida, a medida de equipe é a soma dos `visionScore` dos cinco jogadores dividida pela duração mediana da equipe em minutos. A mediana da duração reduz o efeito de pequenas diferenças de registro entre participantes; o limite de um segundo usado na validação impede discrepâncias maiores. A comparação é pareada porque cada observação corresponde às duas equipes da mesma partida. Define-se `D = VPM vencedora - VPM derrotada`; valores positivos indicam maior VPM da vencedora.

As estatísticas descritivas incluem tamanho da amostra, média, mediana, desvio-padrão amostral, mínimo, primeiro e terceiro quartis, intervalo interquartil (IQR), máximo e coeficiente de variação (CV). Na amostra atual, a média foi 4,665 VPM para vencedoras e 4,186 para derrotadas. A diferença média pareada foi 0,478 VPM (mediana 0,473; DP 0,913), e 69,45% das partidas amostradas tiveram diferença positiva. O CV da diferença é alto porque a média da diferença é relativamente pequena em relação à sua dispersão; por isso, deve ser lido com cautela.

### Teste de hipótese

**Escolha e justificativa.** A unidade de análise é a partida: em cada uma, mede-se VPM para a equipe vencedora e para a derrotada. Como os dois valores pertencem à mesma partida e compartilham seu contexto, as observações são dependentes. Por isso, o teste principal é o **t pareado unilateral**, equivalente a aplicar um teste t de uma amostra às diferenças `D = VPM vencedora - VPM derrotada`. Um teste para duas amostras independentes não representaria esse pareamento. A pergunta é direcional — se a média da diferença é maior que zero —, então as hipóteses são `H0: μD ≤ 0` e `H1: μD > 0`, com `α = 0,05`.

**Pressupostos e verificações.** As diferenças são medidas quantitativas, e cada partida válida fornece um único par. O teste t pressupõe independência entre as diferenças das partidas e distribuição aproximadamente normal dessas diferenças (ou uma amostra suficientemente grande para que a inferência sobre a média seja robusta). O histograma e o Q-Q plot das diferenças permitem avaliar visualmente sua forma; com `n = 2.000`, o tamanho da amostra também torna o teste t robusto a desvios moderados de normalidade. O pipeline não executa um teste formal de normalidade nem remove observações extremas com base nos gráficos. A independência entre partidas é uma hipótese do estudo, não uma condição garantida pelo código: jogadores podem aparecer em mais de uma partida. Como análise de sensibilidade à forma da distribuição, calcula-se também Wilcoxon pareado unilateral; ele não elimina a necessidade de independência entre partidas.

**Resultado e decisão.** Na amostra atual de 2.000 partidas, o teste produziu `t(1999) = 23,44` e `p = 7,57 × 10⁻¹⁰⁸` (unilateral). A diferença média foi de **0,478 VPM** a favor das vencedoras, com IC bilateral de 95% **[0,438; 0,519] VPM**; o tamanho de efeito pareado foi `dz = 0,524`. Como `p < 0,05` e o intervalo de confiança não inclui zero, **rejeita-se H₀**. No contexto analisado, há evidência estatística de que a média de VPM das equipes vencedoras supera a das derrotadas nas partidas amostradas. Como sensibilidade, Wilcoxon também aponta diferença positiva (`p = 3,32 × 10⁻⁹⁹`), e o IC bootstrap de 95% para a diferença média é [0,438; 0,516] VPM.

**Limitações.** A associação não demonstra causalidade: controle de visão pode contribuir para a vitória, mas a vantagem no jogo também pode facilitar o controle de visão, e fatores como estratégia, duração e composição da equipe podem influenciar ambos. A possível repetição de jogadores entre partidas pode reduzir a independência efetiva da amostra. Além disso, a análise usa uma amostra aleatória de até 2.000 partidas válidas e o dataset representa jogadores ativos selecionados por divisão no servidor EUW; os resultados não devem ser generalizados automaticamente para outras populações, servidores ou períodos.

### Escolhas de representação gráfica

As cinco figuras apresentam aspectos complementares dos dados:

1. **Boxplot de VPM por resultado:** compara centro e dispersão das equipes vencedoras e derrotadas. Os pontos extremos ficam ocultos (`showfliers=False`) para evitar sobreposição visual, não porque tenham sido removidos da análise.
2. **Histograma das diferenças pareadas:** mostra a distribuição de `D`; a linha vertical em zero marca ausência de diferença, e outra linha marca a média observada. A curva KDE ajuda a visualizar o formato da distribuição.
3. **Gráfico Q-Q das diferenças:** compara os quantis observados com os quantis de uma distribuição normal, apoiando a avaliação visual da normalidade das diferenças relevante ao teste t.
4. **Dispersão pareada por partida:** coloca VPM derrotada no eixo x e VPM vencedora no eixo y; a linha `y=x` facilita ver partidas em que as equipes tiveram valores iguais e pontos acima dela indicam VPM maior para a vencedora.
5. **Médias com IC de 95%:** apresenta as médias de cada grupo e intervalos t de 95%, oferecendo uma síntese comparável em escala comum. Como o estudo é pareado, a inferência principal continua baseada nas diferenças intrapartida, e não na sobreposição desses intervalos separados.

As figuras são recursos descritivos e diagnósticos: elas ajudam a entender forma, variabilidade, pareamento e incerteza, mas não substituem o teste pareado nem estabelecem causalidade.

## Cuidados de interpretação

O estudo é observacional. Um resultado significativo demonstra associação, não causalidade. A liderança na partida pode facilitar o controle de visão. O dataset também representa o servidor EUW e foi construído a partir de jogadores ativos selecionados por divisão.

## Fonte

- Dataset: https://huggingface.co/datasets/renecotyfanboy/leagueData/viewer
- Estatísticas: Riot Games MATCH-V5 API

## Compatibilidade com Python 3.14

Esta edição não usa `datasets`, `pyarrow` nem arquivos Parquet. Ela lê e grava CSV diretamente, evitando a compilação do `pyarrow` no Windows com Python 3.14.

Coloque o arquivo em `data/raw/league_dataframe.csv` e execute `python run_all.py`.
