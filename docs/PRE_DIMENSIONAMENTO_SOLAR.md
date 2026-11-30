# Pré-dimensionamento solar V2

## Fechamento de Vila Velha — 22/11/2026

O cenário principal **V2 — C (Comercial)** usa 80 W, poste de 8 m, espaçamento hipotético de 35 m, FV de 500 Wp e bateria nominal de 4.500 Wh. “Comercial” identifica o cenário de referência. As especificações ainda dependem de projeto e cotação.

Os cinco intervalos não se sobrepõem no ranking, que usa limites inclusivos à esquerda e exclusivos à direita. Cada intervalo de 2 km contribui `ceil(2000/35) = 58` postes em uma fileira, totalizando 290 em 10 km. É uma estimativa discreta por segmento, sem locação de extremos, obstáculos, acessos ou definição de lados. Trechos contíguos requerem conferência conjunta no projeto.

O CAPEX anterior de R$ 8.203.766,50 resulta de 290 × R$ 28.288,85 do orçamento histórico C. A reserva antiga de R$ 2.204.000,00 corresponde a 290 × R$ 3.800 × 2. O custo V2 é R$ 39.744,00/poste, R$ 1.152.576,00/km e R$ 11.525.760,00 de CAPEX. O CAPEX inclui as baterias iniciais. A manutenção é R$ 145.000,00/ano. A reposição estimada de R$ 2.305.500,00 por evento é lançada separadamente nos anos 5 e 10 do fluxo padrão, totalizando R$ 4.611.000,00 sem desconto. Intervalo de troca, primeiro ano, horizonte, desconto e residual são editáveis.

No C histórico, R$ 20.699,00 pelo kit, R$ 3.000,00 de fundação e instalação e R$ 900,00 de telemetria somam R$ 24.599,00. A contingência de 15% acrescenta R$ 3.689,85. A estrutura, a luminária, o painel, a bateria e o MPPT integram o kit, sem preços individuais publicados. Frete e eletrônica adicional não têm valores separados comprovados. Consulta em 22 nov. 2026: preço especial de R$ 20.699,00, disponibilidade sob consulta, poste de 8 m, LED de 80 W, painel de 340 Wp e bateria de 1.144 Wh. O preço anunciado não é cotação para projeto ou compra em volume. [Anúncio NeoSolar](https://www.neosolar.com.br/loja/poste-solar-ztroon-ztl8-8-metros-luminaria-led-80w-14000lml.html) · [Ficha ZTROON](https://www.neosolar.com.br/amfile/file/download/file/333/product/35389/)

O VEV padrão editável é de R$ 7.114.056,71 a preços de outubro de 2026. A consulta ao SIDRA em 22 nov. retornou outubro como último mês disponível. O VEV mede redução de risco populacional. CAPEX e OPEX são hipóteses paramétricas em reais constantes no modelo, com valores nominais sem revisão por cotação na data-base. A comparação A–E adota a hipótese histórica comum de 50 m em uma fileira. A reconstituição do C histórico com 290 postes aplica a geometria territorial de 35 m apenas para explicar o número anterior.

O contrafactual territorial conta pessoas mortas pela soma reconciliada de óbitos por ID, para a união de reação tardia, ausência de reação e ultrapassagem indevida em plena noite nos segmentos selecionados. A base elegível observada é de um óbito em cinco anos. A hipótese de 35% produz benefício de R$ 497.983,97/ano, benefício/custo de 0,28 e VPL de −R$ 11.141.378,38 em 15 anos a 8%, sem equilíbrio no horizonte. O limiar de VPL zero de 126,48% excede a redução possível sob essa base e essas premissas. A simulação nacional usa todos os óbitos noturnos dos trechos priorizados, identificados como um universo diferente.

O confronto municipal atribuiu 191 alertas a IDs únicos da base ES de 12.083 ocorrências carregadas. Foram 156 rótulos diferentes do polígono municipal, 34 rótulos metropolitanos fora da malha compacta e um ponto fora do ES. No recorte municipal, o SNV 202507A sinalizou separadamente 11 de 126 IDs: sete por KM, um por distância e três sem traçado para a BR declarada. Nas versões históricas do SNV, houve 18 divergências, três registros insuficientes e 105 correspondências plausíveis. As fontes têm critérios e universos distintos e esses totais não devem ser somados. Nenhum dado de origem foi reescrito.

### Reprodução dos três PDFs

Na raiz do projeto, com as dependências instaladas e os cinco Parquets PRF em `parquet_samples/`, execute `python scripts/validate_v2_reports.py`. Na interface, carregue 2021–2025, gere o nacional em **Relatório PDF** e os dois de Vila Velha em **Estudos Territoriais → Município → ES → Vila Velha**. Selecione os cinco segmentos padrão e o cenário V2 C. Os PDFs territoriais registram as premissas efetivas do recorte.

### Fontes complementares

- ABNT. *NBR 5101:2024: Iluminação viária — Procedimentos*. 4. ed., versão corrigida 2. Rio de Janeiro: ABNT, 2024. Referência pública consultada em 21 nov. 2026. [Inmetro](https://www.gov.br/inmetro/pt-br/acesso-a-informacao/perguntas-frequentes/avaliacao-da-conformidade/luminarias-para-iluminacao-publica-viaria/fornecedores-distribuidores-e-comerciantes-a-norma-tecnica-abnt-nbr-5101-2024-foi-publicada-e-recomenda-que-as-temperaturas-de-cor-correlata-tcc-das-luminarias-publicas-viarias-em-areas-ambientalmente).
- FHWA. *Lighting*. FHWA-SA-21-050. Washington, DC: Federal Highway Administration, 2021. Acesso em 21 nov. 2026. [FHWA](https://highways.dot.gov/safety/proven-safety-countermeasures/lighting).
- FHWA. *FHWA Lighting Handbook: Vision and Fundamental Concepts*. Washington, DC: Federal Highway Administration, 2012. Acesso em 21 nov. 2026. [FHWA](https://highways.dot.gov/safety/other/visibility/fhwa-lighting-handbook-august-2012/3-vision-and-fundamental-concepts).

Data-base da revisão: 12/11/2026. Este documento descreve hipóteses reproduzíveis, não um projeto executivo ou certificado de conformidade.

## Cenários por luminária

| Cenário | LED | Bateria nominal | FV | Altura inicial | Espaçamento inicial | Consumo diário | Autonomia EOL | Recuperação após 3 dias sem sol | Custo unitário estimado* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Histórico 40 W | 40 W | 2.500 Wh | 240 Wp | 8 m | 50 m | 432 Wh | 3,33 dias | 3,00 dias | R$ 32.108,00 |
| Exploratório 80 W | 80 W | 4.500 Wh | 500 Wp | 8 m | 35 m | 816 Wh | 3,18 dias | 2,49 dias | R$ 39.744,00 |
| Exploratório 100 W | 100 W | 5.400 Wh | 600 Wp | 8 m | 35 m | 1.008 Wh | 3,09 dias | 2,62 dias | R$ 43.182,50 |
| Exploratório 150 W | 150 W | 8.000 Wh | 900 Wp | 8 m | 35 m | 1.488 Wh | 3,10 dias | 2,55 dias | R$ 52.727,50 |
| Exploratório 200 W | 200 W | 10.500 Wh | 1.200 Wp | 8 m | 35 m | 1.968 Wh | 3,07 dias | 2,51 dias | R$ 62.100,00 |

\* Todos os preços V2 são **ESTIMATIVA NÃO COTADA**, incluindo contingência hipotética de 15%. Não há cotação confirmada de fabricante, SICRO ou SINAPI para esses componentes. Os orçamentos históricos A–E continuam separados. A linha de 40 W identifica a potência histórica, mas seu custo V2 também é uma estimativa nova, sem substituir o orçamento histórico.

## Cálculo energético

Perfil inicial ajustável: 4 h a 100%, 4 h a 80%, 4 h a 60% = 9,6 h equivalentes. Telemetria: 2 W durante 24 h = 48 Wh/dia.

```text
E_LED = LED_W × 9,6 h
E_diária = E_LED + 48 Wh
Bateria_min_Wh = E_diária × 3 / (0,8 DoD × 0,9 eficiência_descarga × 0,8 EOL)
FV_min_Wp = E_diária × (1 + 3/3) / (HSP × 0,8 rendimento_geração)
Geração_Wh = FV_Wp × HSP × 0,8
Saldo_Wh = Geração_Wh − E_diária
Déficit_nublado_Wh = max(0, E_diária − 0,25 × Geração_Wh)
Recuperação_dias = 3 × E_diária / Saldo_Wh, se Saldo_Wh > 0
```

A bateria útil BOL é a nominal vezes DoD e eficiência de descarga; EOL acrescenta o fator 0,8. A autonomia EOL é a energia útil EOL dividida pelo consumo diário. O excedente pleno só é desperdiçado **quando a bateria já está cheia**. A recuperação modela a reposição da energia demandada durante três dias sem geração, sob sol pleno posterior. Para 80 W: 816 Wh/dia; bateria mínima 4.250 Wh; FV mínimo 453,33 Wp; bateria útil EOL 2.592 Wh; geração 1.800 Wh/dia; saldo 984 Wh/dia; recuperação 2,49 dias. A sensibilidade HSP de 3,5/4,5/5,5 é ilustrativa. Consultar [SunData/CRESESB](https://www.cresesb.cepel.br/index.php?section=sundata) por coordenada e mês; 4,5 HSP não é medida confirmada do trecho.

## Geometria, fotometria e componentes

O número preliminar de postes por fileira é `ceil(extensão_m / espaçamento_m)`; bilateral usa duas fileiras. O resultado depende de extremidades, interseções, obstáculos, faixa de domínio e implantação real. O painel é triado com eficiência hipotética de módulo de 20% e massa superficial de 12 kg/m²: área = Wp/200 e massa = área × 12. Para 500 Wp, 2,50 m² e 30 kg. Área exposta, cargas de vento, fixação, fundação e manutenção em altura exigem dados locais e fichas técnicas. Painéis de 900/1.200 Wp são indicados como separados na configuração inicial; integração no poste não está validada. Tensão de luminária, bateria, controlador, painel, proteção e eventual inversor requerem fichas elétricas.

Largura, faixas, acostamentos, disposição, luminárias por poste, eficácia, fluxo, temperatura de cor, distribuição, fator de manutenção, classe e IES/LDT são entradas de triagem. Sem classificação real da via, geometria, refletância e fotometria medidas, o status é **PRÉ-DIMENSIONADO — CONFORMIDADE FOTOMÉTRICA NÃO VERIFICADA**. A ABNT NBR 5101:2024 requer verificação da classe aplicável M/C e das grandezas pertinentes; iluminância em lux não equivale a luminância em cd/m², e ambas diferem de uniformidade e ofuscamento. Não foi executado DIALux nem ensaio de campo.

## Custos e avaliação social

Cada componente parametrizado em `solar_v2.py` possui preço, unidade, fonte, URL, data, especificação, cenário e status de cotação. As categorias são poste, fundação, braços, luminária, FV, LiFePO4, MPPT/BMS, telemetria, proteção, transporte, instalação, sinalização e engenharia. A contingência inicial é 15%; custo por km é CAPEX do segmento dividido por sua extensão. Manutenção hipotética: R$ 500/poste/ano; reposição da bateria nos anos 5 e 10; horizonte 15 anos; desconto padrão 8% ao ano. Há controles de sensibilidade de VEV, efeito, custo e taxa. VPL, TIR, benefício-custo e payback são **condicionais**, calculados apenas com óbitos noturnos históricos anualizados e redução hipotética; não incluem ferimentos para evitar dupla contagem. Nenhum benefício local foi demonstrado causalmente. Relatório territorial sem base causal local não apresenta VPL territorial.

O **Valor Estatístico da Vida (VEV/VSL)** não é o VPL e não atribui preço a uma vida individual; é instrumento para avaliar redução de risco populacional. O [estudo oficial SNTT/LabTrans (2022)](https://www.gov.br/transportes/pt-br/assuntos/transporte-terrestre/copy_of__SNTT__Produto_1.D.1_21112022.pdf) informa R$ 5.680.000 a preços de janeiro de 2022. O [IPCA/IBGE, tabela 1737, variável 2266](https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/202201,202610?formato=json) informa índice 6.153,09 em 01/2022 e 7.706,59 em 10/2026, último mês verificado em 12/11/2026. Atualização: `5.680.000 × 7.706,59 / 6.153,09 = R$ 7.114.056,71`. Os parâmetros e URLs ficam no registro retornado por `vev_ipca_record()`.

## Reprodução

```powershell
python -c "from solar_v2 import SCENARIOS_V2, solar_balance, scenario_cost, vev_ipca_record; print(vev_ipca_record()); [print(k, solar_balance(s.led_w,s.battery_wh,s.pv_wp), scenario_cost(s,2000,s.spacing_m)) for k,s in SCENARIOS_V2.items()]"
```
