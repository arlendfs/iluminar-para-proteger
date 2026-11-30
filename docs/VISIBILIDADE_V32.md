# Visibilidade e simulação socioeconômica — V3.2.1

## Classificação e reprodução

A Matriz de Potencial de Mitigação por Visibilidade (MPMV) é uma triagem exploratória. A precedência A → B → D → C → E produz uma classe principal por ID e preserva as associações concorrentes. A exige o fator literal PRF “Iluminação deficiente”. B corresponde a mecanismos de reconhecimento antecipado, como atropelamento, obstáculo e reação tardia. C corresponde a manobras ou colisões com mecanismo visual plausível. D requer mecanismo visual e fator concorrente. E identifica mecanismo limitado ou indeterminado. Os fatores literais e a justificativa da classe estão na exportação detalhada. A fase oficial, a condição histórica relatada e a confirmação em campo são eixos independentes.

Use `python -m pytest -q` para a suíte e `python scripts/validate_v2_reports.py --v321` para gerar os três PDFs pelo fluxo do Streamlit e reproduzir as tabelas em `output/pdf/v321/`. A janela longitudinal do piloto usa o km PRF e limite superior exclusivo. A área efetivamente iluminada e o sentido de pista ainda precisam de validação de campo.

| Recorte PRF 2021–2025 | Ocorrências | Óbitos | Classes A / B / C / D / E |
| --- | ---: | ---: | --- |
| Brasil | 342.626 | 28.668 | 5.470 / 159.248 / 85.912 / 23.645 / 68.351 |
| Vila Velha, recorte validado | 126 | 16 | 3 / 63 / 23 / 9 / 28 |

Vila Velha tem 34 feridos graves e 97 leves. Nos cinco segmentos históricos, o grupo B da auditoria V3 tem 16 ocorrências e 6 óbitos. O total de 7 óbitos noturnos refere-se a todas as ocorrências dos cinco segmentos, incluindo um óbito fora do grupo B. Esse grupo documental da V3 e a classe B da MPMV têm critérios e denominadores próprios.

## Valoração

O modo A combina o VEV de R$ 7.114.056,71 por óbito, os componentes médico-hospitalares por ferido da tabela 6A e os componentes institucionais/patrimoniais por ocorrência da tabela 6C. Exclui perdas de produção, custos integrais e danos veiculares sem apuração específica. O modo B usa o custo integral de uma categoria exclusiva por acidente na tabela 3, sem adicionar VEV ou valores por pessoa. A atualização dos custos Ipea aplica IPCA out/2026 ÷ dez/2014 (7.706,59 ÷ 4.059,86). O VEV aplica o mesmo índice de referência ao valor-base SNTT/LabTrans de janeiro de 2022 (R$ 5.680.000 × 7.706,59 ÷ 6.153,09). [Ipea, tabelas 6A e 6C](https://www.icict.fiocruz.br/sites/www.icict.fiocruz.br/files/IPEA%202015_relatorio_acidentes_transito.pdf) · [Ipea, tabela 3](https://repositorio.ipea.gov.br/bitstream/11058/7456/1/RP_Estimativa_2015.pdf) · [IBGE, SIDRA 1737](https://sidra.ibge.gov.br/tabela/1737)

O benefício anual é a soma dos valores por desfecho multiplicados pela redução hipotética e divididos pelos anos observados. O fluxo desconta CAPEX, OPEX e reposições nos respectivos anos. O ponto de equilíbrio expresso em percentual aplica uma redução uniforme à base beneficiável. Os parâmetros independentes por desfecho e intervenção são simulações. Estimativas FHWA e Cochrane informam plausibilidade externa para desfechos próprios. O CMF de acidentes com feridos não é aplicado a óbitos. O resultado de Welsh et al. para crimes totais não determina efeito criminal local e fica fora do VPL. [FHWA, Lighting](https://highways.fhwa.dot.gov/safety/proven-safety-countermeasures/lighting) · [Cochrane](https://www.cochrane.org/evidence/CD004728_street-lighting-preventing-road-traffic-crashes-and-injuries) · [Welsh et al.](https://doi.org/10.1111/1745-9133.12585)

Nos mesmos cinco segmentos, a 35%, com o orçamento modular V3.1 e CAPEX de R$ 6.789.390,10, a referência legada seleciona 9 ocorrências e 1 óbito, com VPL de −R$ 5.758.199,45. A MPMV A+B+C+D em plena noite, no modo A, seleciona 33 ocorrências e 7 óbitos, com VPL de R$ 21.015.513,03. A diferença é efeito da ampliação da base e da regra de valoração sob hipótese uniforme. O VPL fundamentado da auditoria histórica permanece não estimável.

## Seringal

| Janela | Ocorrências | Óbitos observados | Óbitos na base padrão MPMV | CAPEX estimado de postes novos |
| --- | ---: | ---: | ---: | ---: |
| 200 m | 10 | 3 | 3 | R$ 130.695,14 |
| 500 m | 10 | 3 | 3 | R$ 323.805,35 |
| 1 km | 12 | 4 | 3 | R$ 624.199,01 |
| 2 km | 20 | 5 | 4 | R$ 1.246.443,02 |

Os IDs PRF 522842 (km 312,0) e 686927 (km 311,9) registram “Iluminação deficiente” e um óbito cada. A matéria associada ao primeiro diverge em km, horário, município e perfil da vítima. A demanda por iluminação, radar e passarela é documentação comunitária. A Indicação federal 2481/2025 se refere ao km 313, em Viana, e não documenta execução. As notícias, registros policiais e documentos oficiais são mantidos separadamente com vigência e grau de correspondência em `assets/visibility_v32.json`. As outras cinco intervenções aguardam inventário e custos. A comprovação da apresentação comunitária permanece dependente de evidências das atividades realizadas.

## Histórico da validação V3.2 em 30/11/2026

Para os resultados atuais, consulte a [validação V3.2.1](VALIDACAO_PRE_PUBLICACAO.md#validação-local-v321).

A suíte passou com 192 testes. O fluxo Streamlit via AppTest gerou os três PDFs e transferiu a seleção de 500 m do dashboard aos relatórios territoriais. A interação do protótipo 3D foi testada em Chromium com canvas, mudança de potência e atualização dos indicadores. As 41 páginas foram renderizadas e inspecionadas. O Poppler emitiu avisos sobre fontes substitutas, sem cortes visíveis.

A classificação nacional demorou 0,72 s, com RSS de 844,8 a 867,1 MiB nesse estágio. O pico amostrado durante a geração do PDF nacional foi 974,7 MiB. São medições locais de uma execução e não caracterizam consumo do contêiner público ou estabilidade com sessões simultâneas.
