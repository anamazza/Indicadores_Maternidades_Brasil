# Indicadores das Maternidades do Brasil

Indicadores de nascimentos, internações e óbitos de **todos os estabelecimentos do Brasil**, com separação entre
públicos, mistos e privados e agregação por Brasil, região e UF. Pedido da coordenação em 01/12/2026.

Os painéis das maternidades apoiadas pelo IFF continuam no repositório `Indicadores_Brasil`. Este projeto usa as mesmas
regras de cálculo: para as unidades acompanhadas, os números daqui são iguais aos da base do painel de Nascimentos (o
passo 04 confere).

O painel compara o indicador escolhido por tipo de estabelecimento (públicos, mistos e privados) e, desde 07/12/2026,
a pedido da coordenação, por volume de nascidos vivos do estabelecimento no ano (menos de 100, 100 a 499, 500 a 999,
1000 a 1999 e 2000 ou mais), no tipo e no território escolhidos nos filtros.

**Busca de estabelecimento, dicionário e aplicativo (07/12/2026, pedido da coordenação).**
- Seção "Buscar um estabelecimento": busca por nome, município ou CNES e perfil de cada estabelecimento, com as tabelas
  de nascimentos, mortalidade e internações em cada período, CSV e relatório em PDF. Os dados ficam em `estab/`
  (`indice.json` e um arquivo por estado, carregados quando preciso), gerados pelo passo `20_perfil_estabelecimentos.py`,
  que roda depois do passo 06 e só grava se a soma dos estabelecimentos for igual a todas as células do painel. As
  tabelas usam os mesmos indicadores do painel. Os dados embutidos na página continuam agregados.
- Seção "Comparar estabelecimentos", no modelo do comparador do Indicadores Brasil: entre estabelecimentos (de dois a
  quatro lado a lado, com a melhor posição destacada, a série comparada e a opção da média do grupo) e o mesmo
  estabelecimento entre anos (variação entre o primeiro e o último período marcados e tendência nos anos completos). A
  média do grupo é a taxa agregada dos estabelecimentos do mesmo tipo, no Brasil, no estado ou na mesma faixa de
  volume, calculada com as células do painel. O botão "+ comparar" fica nos resultados da busca e no perfil.
- Botão "Dicionário de dados": abre a Apostila dos Dicionários de Dados em vigor (`docs/`), copiada do repositório
  `Indicadores_Brasil` pelo passo 06.
- O painel pode ser instalado como aplicativo, como o Indicadores Brasil: `manifest.webmanifest`, `icons/` e `sw.js`
  (gravado pelo passo 06 a partir de `sw_base.js`, com a versão do dia).
- A página pede aos buscadores que não a indexem (`noindex`); o endereço é de uso da coordenação.

## Situação

| Parte | Situação |
|---|---|
| Nascimentos (SINASC), 2016 a 2025 e janeiro a junho de 2026 | tabulado por estabelecimento e conferido |
| Planilha de nascidos vivos com menos de 37 semanas, 2016 a 2026 | entregue em `saida/` |
| Óbitos (SIM), 2016 a 2025 e janeiro a junho de 2026 | tabulado por estabelecimento; 2019 em diante conferido contra o painel de Mortalidade; 2016 a 2018 conferido contra recontagem independente dos arquivos brutos |
| Internações (SIH/SUS), 2016 a 2025 e janeiro a junho de 2026 | tabulado por estabelecimento; 2019 em diante conferido contra o painel de Internação; 2016 a 2018 conferido contra recontagem independente em dez UFs; sem morbidade materna grave, analgesia e ocupação |
| Painel de nascimentos, internações e mortalidade (`index.html`) | publicado em 01/12/2026; série completa de 2016 a junho de 2026 desde a noite de 01/12/2026 |

## Território

O painel filtra por região, estado, macrorregião de saúde e região de saúde (pedido da coordenação em 01/12/2026). A
macrorregião e a região de saúde são as do município onde ocorreram os nascimentos do estabelecimento, pela base
territorial do DATASUS de junho de 2026 (`Extracao_SINASC/base_territorial.zip`, a mesma dos outros painéis). Os
passos 03, 10 e 13 gravam, além do agregado por UF, o mesmo agregado por macrorregião e região de saúde
(`base/*_regioes_saude.json`, fora do repositório); o passo 06 só monta a página se a soma dessas células por UF for
igual ao agregado por UF. Os gráficos mostram o valor de cada ponto (botão "Rótulos dos dados") e podem ser baixados
em PNG.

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
| `06_montar_painel.py` | monta o painel a partir de `painel_base.html` e do agregado; embute `logos_institucionais.png` e `foto_hero.jpg` (identidade visual dos painéis do `Indicadores_Brasil`) | `index.html` |
| `07_sim_extrai.py` | extrai do SIM os óbitos em estabelecimento que podem ser maternos, fetais ou neonatais | `base/sim_do_<ano>.parquet`, `base/sim_dofet_<ano>.parquet` |
| `08_sim_por_estabelecimento.py` | aplica as regras do painel de Mortalidade (`regras_mortalidade.py`) e conta por estabelecimento | `base/sim_todos_estab_<período>.json` |
| `09_confere_mortalidade.py` | confere com os indicadores das unidades acompanhadas do painel de Mortalidade | relatório na tela |
| `10_mortalidade_brasil_por_tipo.py` | agrega os óbitos por período, UF, tipo e volume | `base/mortalidade_brasil_por_tipo.json` |
| `11_sih_todos_estabelecimentos.py` | aplica as regras do painel de Internação a todas as AIH, em lotes por UF e ano | `base/sih_todos_estab_<período>.json` |
| `12_confere_internacao.py` | confere com as tabulações das unidades acompanhadas do painel de Internação | relatório na tela |
| `13_internacao_brasil_por_tipo.py` | agrega as internações por período, UF, tipo e volume | `base/internacao_brasil_por_tipo.json` |
| `14_privadas_sem_fins_lucrativos.py` | planilha das maternidades privadas sem fins lucrativos com leito obstétrico SUS: quantas são, nascidos vivos e partos pagos pelo SUS (pedido de 01/12/2026) | `saida/Maternidades_privadas_sem_fins_lucrativos_SUS.xlsx` (fora do repositório) |
| `00b_baixar_sim_sih.py` | baixa do DATASUS o SIM e o SIH dos anos que faltam em disco (usado para 2016 a 2018) | pastas de dados brutos dos projetos de origem |
| `00_baixar_brutos.py` | baixa o SINASC e os leitos do CNES dos anos que faltam em disco | pastas de dados brutos |

Ordem: 00 (se faltar ano), 01, 02, 02b, 03, 04, 05, 07 a 13 e, por último, 06, com `py -3.12`. Os dados brutos não ficam neste repositório: o SINASC está em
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

## Internação

SIH/SUS: só internações pagas pelo SUS. Estabelecimento privado sem SUS não aparece e o misto aparece só com a parte
SUS. Entram os estabelecimentos com nascidos vivos no período; internações em estabelecimento sem nascidos vivos ficam
fora dos três tipos (menos de 1% das obstétricas e cerca de 3% das neonatais). O passo 11 lê 99 milhões de AIH e,
num computador de 8 GB, não deve usar mais de 3 processos; ele retoma dos lotes já gravados em `base/sih_tarefas/`.
Na conferência de 01/12/2026, 30.008 valores das unidades acompanhadas foram comparados; as únicas diferenças são 5
internações neonatais de 2025 faturadas depois da tabulação do painel de Internação (09/09/2026).
