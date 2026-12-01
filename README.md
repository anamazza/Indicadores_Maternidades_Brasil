# Indicadores das Maternidades do Brasil

Indicadores de nascimentos, internações e óbitos de **todos os estabelecimentos do Brasil**, com separação entre
públicos, mistos e privados e agregação por Brasil, região e UF. Pedido da coordenação em 01/12/2026.

Os painéis das maternidades apoiadas pelo IFF continuam no repositório `Indicadores_Brasil`. Este projeto usa as mesmas
regras de cálculo: para as unidades acompanhadas, os números daqui são iguais aos da base do painel de Nascimentos (o
passo 04 confere).

## Situação

| Parte | Situação |
|---|---|
| Nascimentos (SINASC), 2019 a 2025 e janeiro a junho de 2026 | tabulado por estabelecimento e conferido |
| Planilha de nascidos vivos com menos de 37 semanas | entregue em `saida/` |
| Nascimentos de 2016 a 2018 | falta baixar o SINASC e os leitos do CNES desses anos |
| Óbitos (SIM), 2019 a 2025 e janeiro a junho de 2026 | tabulado por estabelecimento e conferido contra o painel de Mortalidade |
| Internações (SIH) de todos os estabelecimentos | não iniciado; os arquivos brutos de 2019 a 2026 estão em disco |
| Painel de nascimentos e mortalidade (`index.html`), 2019 a 2025 e janeiro a junho de 2026 | publicado em 01/12/2026 |
| Internações no painel | não iniciado |

## Tipo de estabelecimento

Regra da coordenação de 13/09/2026, alinhada ao Nascer no Brasil II, aplicada a cada ano:

- **Público:** natureza jurídica de administração pública, e também empresa pública (hospitais HU Brasil).
- **Misto:** entidade empresarial ou sem fins lucrativos com pelo menos um leito obstétrico SUS em algum mês do ano.
- **Privado:** entidade empresarial ou sem fins lucrativos sem leito obstétrico SUS no ano.

A natureza jurídica e os leitos vêm dos arquivos de leitos do CNES de cada ano. Estabelecimento sem leitos
cadastrados no ano usa a natureza jurídica do ano mais próximo; se não aparece em nenhum ano, a do cadastro atual do
CNES.

## Passos

| Passo | O que faz | Saída |
|---|---|---|
| `01_nv_todos_estabelecimentos.py` | lê o SINASC e conta, por estabelecimento, as distribuições do painel de Nascimentos | `base/nv_todos_estab_<período>.json` |
| `02_cnes_leitos_por_ano.py` | natureza jurídica e leitos obstétricos de cada estabelecimento, ano a ano | `base/cnes_leitos_por_ano.json` |
| `02b_cnes_cadastro_api.py` | cadastro atual do CNES dos estabelecimentos sem leitos em nenhum ano | `base/cnes_cadastro_api_todos.json` |
| `03_nv_brasil_por_tipo.py` | classifica cada estabelecimento e agrega por período, UF, tipo e volume | `base/nv_brasil_por_tipo.json` |
| `04_confere.py` | confere com a base do painel de Nascimentos e com a planilha de 13/09/2026 | relatório na tela |
| `05_planilha_prematuridade.py` | planilha de nascidos vivos com menos de 37 semanas | `saida/*.xlsx` |
| `06_montar_painel.py` | monta o painel a partir de `painel_base.html` e do agregado | `index.html` |
| `07_sim_extrai.py` | extrai do SIM os óbitos em estabelecimento que podem ser maternos, fetais ou neonatais | `base/sim_do_<ano>.parquet`, `base/sim_dofet_<ano>.parquet` |
| `08_sim_por_estabelecimento.py` | aplica as regras do painel de Mortalidade (`regras_mortalidade.py`) e conta por estabelecimento | `base/sim_todos_estab_<período>.json` |
| `09_confere_mortalidade.py` | confere com os indicadores das unidades acompanhadas do painel de Mortalidade | relatório na tela |
| `10_mortalidade_brasil_por_tipo.py` | agrega os óbitos por período, UF, tipo e volume | `base/mortalidade_brasil_por_tipo.json` |
| `00_baixar_brutos.py` | baixa o SINASC e os leitos do CNES dos anos que faltam em disco | pastas de dados brutos |

Ordem: 00 (se faltar ano), 01, 02, 02b, 03, 04, 05, 07, 08, 09, 10 e, por último, 06, com `py -3.12`. Os dados brutos não ficam neste repositório: o SINASC está em
`Pojeto Apresentações NV_2026/Extracao_SINASC/dados` e os arquivos do CNES em
`Projeto Apresentações Internação/Extracao_SIH/dados/brutos` (caminhos em `comum.py`). Os arquivos grandes de `base/`
também ficam fora do repositório e são refeitos pelos passos 01 e 02.

## Fontes

SINASC (microdados, OpenDataSUS), CNES (arquivos de leitos do DATASUS e API de dados abertos). 2025 e 2026 são dados
preliminares.

## Mortalidade

O óbito é contado no estabelecimento onde ocorreu e o denominador são os nascidos vivos do mesmo estabelecimento,
como no painel de Mortalidade das unidades acompanhadas. Entram os estabelecimentos com nascidos vivos no período.
Óbitos ocorridos em estabelecimento sem nenhum nascido vivo no período ficam fora dos três tipos (cerca de 12% dos
maternos, 1% dos fetais e 4% dos neonatais); o passo 10 mostra a contagem.
