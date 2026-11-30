# Iluminar para Proteger

Plataforma de ciência de dados para investigar a segurança em rodovias federais e simular intervenções de iluminação. A versão de referência é a **V3.2.1**.

[Dashboard Streamlit](https://iluminar-para-proteger.streamlit.app/) · [Conversor Parquet](https://parquet-conversor.streamlit.app/) · [Repositório GitHub](https://github.com/arlendfs/iluminar-para-proteger)

## Contexto acadêmico

Projeto de extensão em Ciência de Dados da UNINTER, alinhado ao ODS 11 e voltado à comunidade de Vila Velha (ES). O trabalho investiga como condições de visibilidade e outros fatores registrados se relacionam com a gravidade dos acidentes. A aplicação reúne análise descritiva, triagem territorial e simulações para apoiar a escolha de trechos a investigar.

## Resultados de referência

| Recorte da PRF, 2021–2025 | Acidentes | Óbitos | Feridos |
| --- | ---: | ---: | ---: |
| Brasil | 342.626 | 28.668 | 391.479 |
| Brasil, classe MPMV A | 5.470 | 1.375 | — |
| Vila Velha (ES) | 126 | 16 | 131 (34 graves e 97 leves) |

A classe A reúne ocorrências com o fator “Iluminação deficiente” registrado pela PRF, em todas as fases do dia. O subconjunto econômico depende dos segmentos, das classes e das fases escolhidas.

## Funcionalidades

- Indicadores, séries históricas, mapas, perfil das vítimas e ranking exploratório por BR e UF.
- Estudos territoriais para Brasil, UF, município, municípios selecionados, entorno municipal e Grande Vitória. Em Vila Velha, o estudo coteja a malha municipal com os registros da PRF e os recortes históricos do SNV disponíveis para o ES.
- Simulação de CAPEX, OPEX, VPL social, relação benefício/custo e ponto de equilíbrio em cenários condicionais.
- Orçamento modular, protótipo 3D interativo e exportação sob demanda dos relatórios científico nacional, territorial e extensionista de Vila Velha.

## Metodologia MPMV

A Matriz de Potencial de Mitigação por Visibilidade atribui uma classe principal a cada ocorrência e registra fatores concorrentes. A precedência é **A → B → D → C → E**: evidência direta registrada (A), reconhecimento antecipado (B), mecanismo visual com fator concorrente (D), mecanismo visual plausível (C) e mecanismo limitado ou indeterminado (E).

A ocorrência é contada uma vez por ID. Óbitos e feridos são consolidados por pessoa. As fases da PRF permanecem independentes da classificação. O VPL territorial usa reduções hipotéticas por desfecho. Os modos de valoração são mutuamente exclusivos para evitar dupla contagem. [Detalhamento da MPMV e da valoração](docs/VISIBILIDADE_V32.md)

## Estudo-piloto Seringal

O piloto analisa janelas longitudinais de **200 m, 500 m, 1 km e 2 km** na BR-101, perto do km 311,95. Cada janela tem custos e desfechos recalculados com os registros que contém. A janela de 200 m é candidata econômica e a de 500 m é alternativa para avaliar cobertura. A Indicação 2481/2025 corresponde ao km 313, em Viana. A cobertura efetiva de iluminação depende de vistoria e projeto fotométrico. [Dados e fontes do piloto](docs/VISIBILIDADE_V32.md#seringal)

## Tecnologia e arquitetura

Python e Streamlit na aplicação, pandas e PyArrow no processamento, GeoPandas e Shapely na análise geográfica, Plotly e Matplotlib nos gráficos, ReportLab e pypdf nos PDFs, Three.js no protótipo.

```text
app.py, dashboard.py                         Entrada, navegação e análises
analyzer.py, data_loader.py                  Ingestão, deduplicação e filtros
visibility_rules_v32.py, visibility_v32.py   Regras MPMV e valoração
territorial_platform.py, territorial_case.py Estudos territoriais e cenários
assets/, parquet_samples/, normalized_cache/ Fontes, dados e cache com SHA-256
solar_v2.py, solar_v31.py, solar_post_3d.html  Dimensionamento, orçamento e 3D
pdf_generator.py, territorial_report_dynamic.py, territorial_pdf.py
                                             Geradores dos três relatórios
scripts/, tests/, docs/                      Reprodução, testes e documentação
```

### Configuração modular de referência

| Poste | LED | Painel | Bateria | Espaçamento | Autonomia EOL estimada | Custo unitário de referência |
| --- | --- | --- | --- | --- | --- | --- |
| 8 m | 80 W | 585 Wp | LiFePO4, 5.120 Wh | 35 m, hipótese geométrica | 3,61 noites | R$ 23.411,69 |

O 3D inicia no cenário tecnológico V2 de referência (80 W, 500 Wp e 4.500 Wh) na ausência de outra seleção na sessão. Para ver a configuração acima, aplique o orçamento **V3.1 — Modular econômico exploratório** no módulo **Protótipo 3D**. A combinação de 40 W, 240 Wp, 2.500 Wh e 50 m pertence ao modelo histórico. [Orçamento modular e premissas](docs/ORCAMENTO_MODULAR_V31.md)

## Instalação e reprodução

Clone o repositório com `git clone https://github.com/arlendfs/iluminar-para-proteger.git`, entre em `iluminar-para-proteger` e use Python 3.11 ou superior. A validação local desta versão usou Python 3.13.

| Etapa | Windows PowerShell | Linux/macOS |
| --- | --- | --- |
| Criar ambiente virtual | `py -m venv .venv` | `python3 -m venv .venv` |
| Instalar dependências e pytest | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest` | `./.venv/bin/python -m pip install -r requirements.txt pytest` |
| Iniciar o dashboard | `.\.venv\Scripts\python.exe -m streamlit run app.py` | `./.venv/bin/python -m streamlit run app.py` |

No dashboard, selecione **Usar arquivos de uma pasta do projeto**, escolha `parquet_samples` e os cinco arquivos de 2021 a 2025. Em **Estudos Territoriais**, selecione **Município → ES → Vila Velha**. Ative a análise de visibilidade para inspecionar o piloto Seringal. Também é possível enviar CSV ou Parquet pelo dashboard.

Para atualizar a base, obtenha os CSVs da PRF **agrupados por pessoa, com todas as causas e tipos de acidente**. No [Conversor Parquet](https://parquet-conversor.streamlit.app/), envie o CSV, confira separador, codificação e colunas e baixe o Parquet. Preserve identificadores, causas e tipos. O [código do conversor](https://github.com/arlendfs/parquet-conversor) permite executar essa etapa localmente. Compare os totais e confira o período antes de misturar novas extrações com a série de referência. [Procedimento e fontes dos dados](docs/METODOLOGIA_E_FONTES.md#reprodução)

## Testes automatizados

Com o Python do ambiente virtual, execute `python -m pytest -q`. A auditoria local passou com **193 testes**. Para reproduzir o fluxo Streamlit e gerar os três PDFs, execute `python scripts/validate_v2_reports.py --v321`. O comando grava relatórios e CSVs em `output/pdf/v321/`, ignorado pelo Git. [Registro de validação](docs/VALIDACAO_PRE_PUBLICACAO.md) · [Histórico de versões](CHANGELOG.md)

## Fontes e limitações

As fontes incluem PRF, IBGE, DNIT, Ipea e estudos sobre visibilidade viária. Os dados são observacionais e a exposição por veículo não está disponível no recorte. Benefícios econômicos são simulados. Permanecem pendentes a comprovação da apresentação comunitária, a avaliação luminotécnica em campo e a medição de efeito após eventual implantação. [Metodologia e fontes](docs/METODOLOGIA_E_FONTES.md) · [Índice da documentação](docs/README.md)

## Contribuições e feedback

Abra uma [issue](https://github.com/arlendfs/iluminar-para-proteger/issues) com a versão, o ambiente, o recorte e os passos para reproduzir. Para propor alterações, envie um pull request com a motivação e os testes executados. Mantenha relatórios intermediários, credenciais e dados pessoais fora das contribuições.

## Licença

O código é disponibilizado sob a [licença MIT](LICENSE). Os dados e documentos de terceiros seguem os termos das respectivas fontes.
