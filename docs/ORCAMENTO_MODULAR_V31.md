# V3.1 — Orçamento modular e protótipo solar

Consulta em 28/11/2026. Os valores são anúncios públicos ou hipóteses discriminadas. Não houve proposta formal de fornecedor, medição do consumo, teste fotométrico, vistoria estrutural ou instalação. O cadastro completo, com condições comerciais, está no dashboard e no CSV de produtos.

| Produto | Evidência comercial e técnica |
|---|---|
| [RJE LP-SOL-150W](https://www.rjeiluminacao.com.br/luminarias/luminarias-publicas-led-solar/luminaria-publica-led-solar-150w) | 150 W e 15.000 lm anunciados, sensor e fotocélula, IP66, poste de 3 a 6 m e 1 ano de garantia. Publica 8 a 12 h e prazo de sete dias úteis na consulta. Preço, bateria em Wh, painel em Wp e potência efetiva não confirmados. |
| [Solar Light integrada 150 W](https://www.solarlight.com.br/produtos/luminaria-solar-150w-para-poste-publico-com-bateria-integrada-completo/) | Página exibiu R$ 140,00 e aviso de última unidade, sujeitos à variante e ao checkout. IP66, braço separado e sensor 50/100%. A bateria informada de 3,2 V × 16 Ah armazena 51,2 Wh nominais. A 150 W contínuos, isso corresponderia a cerca de 20 min sem perdas, um teste de consistência da alegação. |
| [NeoSolar ZTL8-80](https://www.neosolar.com.br/loja/poste-solar-ztroon-ztl8-8-metros-luminaria-led-80w-14000lml.html) | R$ 20.699,00 anunciado e disponibilidade sob consulta. 8 m, LED nominal de 80 W, 14.000 lm, 175 lm/W, painel 340 Wp, bateria 1.144 Wh e MPPT. Sob a carga comum de 816 Wh/dia, a estimativa é de 0,81 noite EOL. O cálculo não mede a autonomia sob o perfil comercial. |
| [Fotovolt — poste de aço 8 m](https://www.luminariasolar.com.br/product-page/poste-de-a%C3%A7o-8-metros-com-base-chumbadores-galvanizado-a-fogo-p-lumin%C3%A1ria) | R$ 2.190,00 anunciado com base e chumbadores. Sob encomenda, 20 dias corridos de fabricação e frete sob consulta. Confirmar classe estrutural, fundação e capacidade para o painel e os esforços de vento. |
| [Inohouse Thunder](https://lojainohouse.com.br/produto/bateria-solar-tecnologia-lifepo4-24v-200ah-512kwh-bms-jk-bluetooth-inohouse/) | R$ 5.999,99 anunciado e em estoque na consulta. Classe 24 V, 25,6 V nominal × 200 Ah = 5.120 Wh. BMS JK incluso, Bluetooth local e carcaça IP65. Confirmar limites de carga, temperatura e paralelo. |
| [Liteleds ILP-80W](https://www.liteleds.com.br/produto/ilp-80w-luminaria-publica-led/) | 80 W nominais, 14.960 lm, 187 lm/W, 100–277 VCA, NEMA 7 e classificação IESNA tipo II média limitada. Preço, estoque e arquivo fotométrico utilizável pendentes. A ligação ao banco CC depende de inversor e controle compatíveis. |
| [Excelência / Ourolux EX05127A](https://excelencialuminarias.com.br/produtos/luminaria-publica-led-100w-ip66-bivolt-150lm-w-7-pinos-4000k-m4/) | R$ 559,47 anunciado, estoque a confirmar. 100 W nominais, CA, 150 lm/W declarados, 4000 K, IP66/IK08, soquete NEMA 7 e garantia de cinco anos. Certificação anunciada pelo vendedor. Confirmar documentação do modelo, arquivo IES/LDT e interface de comando. |

## Energia e custos

O padrão de 80 W compara com a V2 reforçada sob a mesma geometria hipotética de 8 m e 35 m. A estimativa modular usa um painel comercial de **585 Wp**, potência próxima da referência de 550 Wp, e um MPPT de 30 A por módulo. O valor de R$ 709,00 aparece no catálogo NeoSolar para o painel e R$ 559,00 foi anunciado para o MPPT. A compra exige confirmação da variante, estoque e frete. [Painel DAH Solar](https://www.neosolar.com.br/loja/painel-solar-fotovoltaico-585w-dah-solar-dhn-72x16.html) · [Controlador Epever XTRA](https://www.neosolar.com.br/loja/controlador-carga-mppt-30a-12-24v-epever-xtra-3210n.html)

| Referência de 80 W | Valor |
|---|---:|
| Consumo no perfil 4h/100% + 4h/80% + 4h/60%, com auxiliares a 2 W contínuos | 816 Wh/dia |
| Energia utilizável EOL após DoD 80%, rendimento de descarga 90% e capacidade EOL 80% | 2.949,12 Wh |
| Autonomia sem geração com bateria inicialmente carregada, BOL / EOL | 4,52 / 3,61 noites |
| Recuperação após três noites sem geração, HSP 4,5 e rendimento FV 80% | 1,90 dias de geração equivalente |
| Subtotal / contingência de 15% | R$ 20.357,99 / R$ 3.053,70 |
| Custo modular unitário estimado | R$ 23.411,69 |
| Diferença ante R$ 39.744,00 da V2 reforçada, mesma geometria | 41,09% inferior |
| Trecho de 2 km com 58 postes | R$ 1.357.878,02 ou R$ 678.939,01/km |

O valor de R$ 21.883,35 é a referência inicial do pedido. A soma atual usa quantidades explícitas e separa varejo de estimativa. A luminária CC, a caixa antifurto, a fundação, o suporte FV, a instalação, o comissionamento, a engenharia e o hardware de comunicação ainda dependem de projeto ou cotação. BMS está no custo da bateria. O CAPEX inclui a bateria inicial, e a reposição usa o custo do conjunto de baterias nos anos configurados. O OPEX inclui manutenção de referência de R$ 500/poste/ano e, quando informados, comunicação e plataforma.

No perfil contínuo a 100% por 12 h, o consumo sobe para 1.008 Wh/dia. Uma bateria de 5.120 Wh fornece 2,93 noites EOL, então a alternativa calculada usa dois módulos iguais de bateria. As variantes de 40, 80, 100, 150 e 200 W calculam a capacidade mínima e arredondam para módulos de 5.120 Wh e 585 Wp. A estimativa CA inclui inversor e hipóteses de 90% de conversão e 5 W adicionais durante as 12 h noturnas. Verifique consumo, inrush e acionamento diurno no produto efetivo. A dimerização exige justificativa operacional e luminotécnica.

## Engenharia, SINAPI e telemetria

- A planilha SINAPI/ES de outubro de 2026, emitida em 12/11/2026, registra, sem desoneração, eletricista (88264) a R$ 41,98/h, auxiliar (88247) a R$ 33,08/h, escavação manual (96523) a R$ 129,36/m³ e concretagem de sapata com bomba (96558) a R$ 916,16/m³. O poste reto flangeado de 8 m (105949) e o braço de 1,20 m (101635) aparecem sem custo publicado. O CSV mantém os dois regimes de encargos, aba, linha, fonte e fração atribuída a SP. Esses valores unitários aguardam quantitativos e verificação de compatibilidade com o projeto antes de entrarem no CAPEX. [Planilha oficial 10/2026](https://www.caixa.gov.br/Downloads/sinapi-relatorios-mensais/SINAPI-2026-10-formato-xlsx.zip) · [Caderno CAIXA](https://www.caixa.gov.br/Downloads/sinapi-cadernos-tecnicos/SINAPI-CT-LUMINARIAS-EXTERNAS.pdf)
- Triagem por módulo: 585 Wp ante 780 W em 24 V do MPPT. Voc de referência 51,6 V a 25 °C, corrigida para cerca de 54,83 V a 0 °C, ante limite de 100 V. Exemplo de queda FV de 2,67% com 10 m de distância, cobre 4 mm², 13,36 A e 20 °C. São verificações parciais. Validar variante do painel, Isc, Vmp no calor, limites do controlador e BMS, cabos e proteções por circuito, aterramento, suporte, composição do vento e corrosão. [Ficha DAH Solar em anexo público](https://www.piedade.sp.leg.br/transparencia/avisos-e-editais-de-licitacoes-e-compras/pregao-eletronico-no-7-2025/at_download/file)
- O protótipo simula falhas de luz, bateria, MPPT, geração e enlace, além de manutenção preventiva. Bluetooth do BMS e RS485 do MPPT são interfaces locais. Enlace remoto por NB-IoT, LTE-M ou LoRaWAN depende de gateway, rede, plataforma e operação, ainda sem cotação confirmada.
- Para uso rodoviário, todos os cenários permanecem **NÃO VALIDADO PARA APLICAÇÃO RODOVIÁRIA**. O atendimento energético no modelo é separado do fotométrico. A auditoria PRF/SNV e o VPL fundamentado V3 permanecem independentes dos resultados econômicos exploratórios.

Na aba **Protótipo 3D**, abra **Orçamento Inteligente**, selecione V3.1 e aplique o cenário para propagá-lo a Trechos e finanças, Estudos Territoriais e relatórios. As ofertas comerciais do seletor são referências de compra. Os kits com dados insuficientes ficam fora do orçamento instalado. Reproduza os PDFs com `python scripts/validate_v2_reports.py --v31`.

A validação local registrou 189 testes aprovados e três PDFs de 12 páginas em `output/pdf/v31/`. O teste do protótipo no navegador verificou o canvas WebGL, a troca de potência e a interação de falha fotovoltaica. A execução pelo dashboard preservou 342.626 ocorrências nacionais, 126 de Vila Velha e a triagem V3 de 98 ocorrências, 16 candidatas B e zero elegíveis C.
