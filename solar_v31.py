"""V3.1: pré-dimensionamento e orçamento de referência independente da V2."""
from dataclasses import dataclass, replace
from math import ceil

from solar_v2 import PROFILE, SCENARIOS_V2, SolarScenario, post_count, solar_balance

MODULAR = "v31_modular"
MODULAR_LABEL = "V3.1 — Modular econômico exploratório"
MODULAR_ECONOMICS = ("A V3.1 reaplica a triagem histórica de fatores PRF com o custo do equipamento modular. "
                     "As projeções de benefício usam hipóteses exploratórias e ficam separadas da auditoria histórica V3.")
ROAD_STATUS = "NÃO VALIDADO PARA APLICAÇÃO RODOVIÁRIA"
PRICE_STATUS_MODULAR = "Estimativa composta: anúncios de varejo e itens não cotados"
CHECK_DATE = "2026-11-28"
SINAPI = "https://www.caixa.gov.br/poder-publico/modernizacao-gestao/sinapi/paginas/default.aspx"
SINAPI_LIGHT = "https://www.caixa.gov.br/Downloads/sinapi-cadernos-tecnicos/SINAPI-CT-LUMINARIAS-EXTERNAS.pdf"
SINAPI_OCT_2026 = "https://www.caixa.gov.br/Downloads/sinapi-relatorios-mensais/SINAPI-2026-10-formato-xlsx.zip"
PANEL_DATASHEET = "https://www.piedade.sp.leg.br/transparencia/avisos-e-editais-de-licitacoes-e-compras/pregao-eletronico-no-7-2025/at_download/file"
WATTS = (40, 80, 100, 150, 200)
PROFILES = {"Contínuo 100% por 12 h": ((12., 1.),), "Perfil V2 de referência (100/80/60%)": PROFILE}
REFERENCE_PROFILE = "Perfil V2 de referência (100/80/60%)"
PACK_WH = 5120
PANEL_WP = 585
REFERENCE_BUDGET = 21_883.35


@dataclass(frozen=True)
class Product:
    name: str
    url: str
    price: float | None
    availability: str
    specs: str
    battery_wh: int | float | None = None
    panel_wp: int | None = None
    effective_w: int | None = None


PRODUCTS = {
    "rje": Product("RJE LP-SOL-150W",
                   "https://www.rjeiluminacao.com.br/luminarias/luminarias-publicas-led-solar/luminaria-publica-led-solar-150w",
                   None, "Página indica 7 dias úteis; confirmar variação e estoque",
                   "150 W e 15.000 lm anunciados, sem ensaio de potência/eficácia verificado. "
                   "8–12 h anunciadas com sensor/fotocélula, lítio e FV mono sem Wh ou Wp publicados. "
                   "IP66, 6500 K, montagem entre 3 e 6 m e garantia de 1 ano. IES/LDT e IK não localizados."),
    "solar_light": Product("Solar Light integrada 150 W",
                   "https://www.solarlight.com.br/produtos/luminaria-solar-150w-para-poste-publico-com-bateria-integrada-completo/",
                   140., "Página indica última unidade; preço exibido sujeito à variante e ao checkout",
                   "150 W anunciados. Bateria de 3,2 V × 16 Ah. Modo sensor anunciado de 50/100%, "
                   "8–12 h anunciadas, IP66, garantia de 1 ano e braço separado. "
                   "Potência efetiva, Wp, fluxo, IES/LDT, IK e altura não publicados na ficha consultada.", 51.2),
    "ztroon": Product("NeoSolar ZTROON ZTL8-80",
                   "https://www.neosolar.com.br/loja/poste-solar-ztroon-ztl8-8-metros-luminaria-led-80w-14000lml.html",
                   20699., "Sob consulta; R$ 18.629,10 no Pix na consulta",
                   "Poste 8 m, LED nominal 80 W, 14.000 lm, 175 lm/W, lente tipo III média, módulos IP68, "
                   "MPPT dimerizável e BMS. O anúncio de até 3 noites não informa comprovação EOL sob carga comparável.",
                   1144, 340),
    "poste": Product("Fotovolt — poste de aço 8 m",
                    "https://www.luminariasolar.com.br/product-page/poste-de-a%C3%A7o-8-metros-com-base-chumbadores-galvanizado-a-fogo-p-lumin%C3%A1ria",
                    2190., "Sob encomenda, 20 dias corridos para fabricação; frete sob consulta",
                    "Galvanizado a fogo, com base, chumbadores e garantia de 1 ano. "
                    "Conformidade do poste com a NBR 14744 declarada pelo vendedor. Carga admissível com painel e vento pendente."),
    "bateria": Product("Inohouse Thunder LiFePO4 200 Ah",
                       "https://lojainohouse.com.br/produto/bateria-solar-tecnologia-lifepo4-24v-200ah-512kwh-bms-jk-bluetooth-inohouse/",
                       5999.99, "Página indica em estoque; R$ 5.699,99 no Pix; confirmar condições do cadastro",
                       "Classe 24 V, 25,6 V nominal × 200 Ah, BMS JK e Bluetooth local, IP65. "
                       "Homologar carga, banco em paralelo, temperatura e instalação com o fabricante.", PACK_WH),
    "liteleds": Product("Liteleds ILP-80W",
                        "https://www.liteleds.com.br/produto/ilp-80w-luminaria-publica-led/",
                        None, "Preço e estoque não publicados",
                        "80 W nominais, 14.960 lm, 187 lm/W, 100–277 VCA, 4000 K e NEMA 7 com dimerização. "
                        "IESNA tipo II média limitada. Exige solução CA e ensaio de consumo; NEMA 7 não implica rádio instalado."),
    "excelencia": Product("Excelência / Ourolux EX05127A 100 W",
                          "https://excelencialuminarias.com.br/produtos/luminaria-publica-led-100w-ip66-bivolt-150lm-w-7-pinos-4000k-m4/",
                          559.47, "Botão de compra exibido; confirmar estoque e condições; Pix anunciado R$ 503,52",
                          "100 W nominais, 150 lm/W anunciados, bivolt CA, 4000 K, IP66/IK08, NEMA 7, "
                          "INMETRO declarado pelo vendedor e garantia de 5 anos. Confirmar certificado e arquivo IES/LDT."),
    "painel": Product("DAH Solar DHN-72X16 (585 Wp)",
                      "https://www.neosolar.com.br/loja/painel-solar-fotovoltaico-585w-dah-solar-dhn-72x16.html",
                      709., "Preço anunciado no catálogo NeoSolar; estoque e frete sujeitos à confirmação",
                      "Módulo comercial bifacial de 585 Wp, próximo à referência de 550 Wp, sem crédito por ganho traseiro. "
                      "Conferir Voc em frio, Vmp em calor, Isc e vento com ficha e local.",
                      panel_wp=PANEL_WP),
    "mppt": Product("NeoSolar Epever XTRA 3210N",
                     "https://www.neosolar.com.br/loja/controlador-carga-mppt-30a-12-24v-epever-xtra-3210n.html",
                     559., "Preço especial anunciado; confirmar oferta, estoque e frete",
                     "MPPT 12/24 V, 30 A, 780 W FV em 24 V, limite FV de 100 V e RS485 local. "
                     "Um controlador por módulo na estimativa; validar perfil LiFePO4 e coordenação em bancos maiores."),
}
KITS = ("rje", "solar_light", "ztroon")
ADVERTISED_W = {"rje": 150, "solar_light": 150, "ztroon": 80, "liteleds": 80, "excelencia": 100}


def product_records():
    return [vars(product) | dict(checked_at=CHECK_DATE, advertised_w=ADVERTISED_W.get(key),
              price_status="Preço anunciado" if product.price is not None else "Preço não disponível",
              confirmed_quote=None,
              road_status=ROAD_STATUS if key in ADVERTISED_W else "Compatibilidade de engenharia pendente")
            for key, product in PRODUCTS.items()]

TELEMETRY = (
    ("Carga apagada", "Comando noturno ativo e corrente da luminária abaixo do limite com persistência."),
    ("Bateria / BMS", "SOC baixo ou alarme do BMS; validar interface, temperatura, tensão e calibração de SOC."),
    ("Painel / MPPT", "Falha do controlador ou produção baixa durante janela solar; cruzar tensão, corrente e irradiação."),
    ("Geração anormal", "Comparar série histórica com referência de irradiância e faixa de tolerância ajustada no local."),
    ("Comunicação", "Perda de batimentos do gateway; estado da luminária permanece desconhecido durante a perda."),
    ("Preventiva", "Horas de uso, tendência de capacidade e inspeções de fixação, cabos, vedação e limpeza."),
)
COMPATIBILITY = ("Triagem energética paramétrica. A luminária CC de 80 W e seu driver ainda exigem cotação e validação "
                 "da faixa da bateria. Liteleds e Excelência são CA; avalie inversor, perdas em carga parcial, "
                 "corrente de partida e dimerização. Conferir Voc no frio, Vmp no calor, Isc, carga LiFePO4, "
                 "coordenação MPPT/BMS, ampacidade, queda de tensão, proteção CC e aterramento. "
                 "Poste, suporte FV, fundação, rajadas, corrosão e ambiente exigem projeto e responsabilidade técnica.")


def modular_design(*, led_w=80, hsp=4.5, height=8., spacing=35., luminaires=1,
                   profile=REFERENCE_PROFILE, ac=False):
    if led_w not in WATTS or luminaires < 1:
        raise ValueError("Potência ou número de luminárias inválido")
    schedule = PROFILES[profile]
    # The AC inputs are hypotheses, to be replaced by measurements at the operating load.
    load = led_w * luminaires / (.9 if ac else 1.)
    equivalent_aux = 2 + (5 * sum(hours for hours, _ in schedule) / 24 if ac else 0)
    kwargs = dict(hsp=hsp, profile=schedule, telemetry_w=equivalent_aux)
    minimum = solar_balance(load, PACK_WH, PANEL_WP, **kwargs)
    packs = ceil(minimum["minimum_battery_wh"] / PACK_WH)
    panels = ceil(minimum["minimum_pv_wp"] / PANEL_WP)
    scenario = SolarScenario(led_w * luminaires, packs * PACK_WH, panels * PANEL_WP,
                            height_m=height, spacing_m=spacing, layout="separado")
    energy = solar_balance(load, scenario.battery_wh, scenario.pv_wp, **kwargs)
    energy.update(led_w=scenario.led_w, profile=profile, ac=ac,
                  auxiliary_w=equivalent_aux, packs=packs, panels=panels,
                  current_screen_a=load / 25.6, charge_limit_a=panels * 30)
    return scenario, energy


def modular_cost(scenario, energy, length_m, *, rows=1, contingency=.15):
    if not 0 <= contingency < 1:
        raise ValueError("Contingência inválida")
    items = []

    def line(key, label, value, count=1, product=None, url=None, notes=""):
        item = PRODUCTS.get(product)
        items.append(dict(componente=key, descricao=label, preco=round(value * count, 2),
                          preco_unitario=value, quantidade=count, url=item.url if item else url,
                          fonte=item.name if item else "Hipótese interna não cotada",
                          status_cotacao="Preço anunciado" if item else "Estimativa não cotada",
                          data=CHECK_DATE, especificacao=notes))

    led = scenario.led_w
    pole = PRODUCTS["poste"]
    if scenario.height_m == 8:
        line("poste_robusto", pole.name, pole.price, product="poste")
    else:
        line("poste_robusto", f"Poste de {scenario.height_m:g} m (sensibilidade)", pole.price * scenario.height_m / 8,
             url=pole.url, notes="Escala linear sobre a referência de 8 m, sem cotação para altura diferente.")
    for key, product, count in (("painel_fv", "painel", energy["panels"]),
                                ("bateria_lifepo4", "bateria", energy["packs"]),
                                ("mppt", "mppt", energy["panels"])):
        item = PRODUCTS[product]
        line(key, item.name, item.price, count, product)
    line("luminaria", "Luminária + driver ou interface de dimerização", 540 + 12 * led,
         notes="Envelope por poste. Confirmar modelo, potência real e preço.")
    if energy["ac"]:
        line("inversor", "Inversor senoidal e comando noturno", 1500)
    for key, label, value, url in (
        ("fundacao", "Fundação civil", 2000, SINAPI),
        ("bracos_suportes", "Braço e suporte FV", 1200, SINAPI_LIGHT),
        ("protecao_eletrica", "Caixa antifurto, cabos e proteções", 1400, None),
        ("telemetria", "Sensores e hardware de comunicação", 900, None),
        ("transporte", "Transporte", 800, None),
        ("instalacao", "Instalação e comissionamento", 1800, SINAPI_LIGHT),
        ("sinalizacao_obra", "Sinalização de obra", 400, None),
        ("engenharia", "Engenharia e ensaios", 900, None),
    ):
        line(key, label, value, url=url)
    subtotal = round(sum(item["preco"] for item in items), 2)
    reserve = round(subtotal * contingency, 2)
    unit = round(subtotal + reserve, 2)
    posts = post_count(length_m, scenario.spacing_m, rows)
    return dict(components=items, subtotal_unit=subtotal, contingency_unit=reserve, unit=unit,
                posts=posts, capex=unit * posts, cost_per_km=unit * posts / (length_m / 1000),
                spacing_m=scenario.spacing_m, length_m=length_m, rows=rows,
                status_cotacao=PRICE_STATUS_MODULAR)


def scenario_support(key):
    return key in SCENARIOS_V2 or key == MODULAR


def modular_inputs(params):
    return dict(led_w=params.get("modular_w", 80), profile=params.get("modular_profile", REFERENCE_PROFILE),
                ac=params.get("modular_ac", False))


def equipment_design(key, *, length_m, spacing, height, hsp, luminaires, rows, options=None):
    from solar_v2 import scenario_cost

    if key == MODULAR:
        scenario, energy = modular_design(spacing=spacing, height=height, hsp=hsp,
                                         luminaires=luminaires, **modular_inputs(options or {}))
        return scenario, energy, modular_cost(scenario, energy, length_m, rows=rows)
    base = SCENARIOS_V2[key]
    scenario = replace(base, led_w=base.led_w*luminaires, battery_wh=base.battery_wh*luminaires,
                       pv_wp=base.pv_wp*luminaires, height_m=height)
    energy = solar_balance(scenario.led_w, scenario.battery_wh, scenario.pv_wp, hsp=hsp)
    return scenario, energy, scenario_cost(scenario, length_m, spacing, rows=rows)


def maintenance_unit(key, options=None):
    from config import FINANCIAL_PARAMS

    connectivity = float((options or {}).get("modular_remote_annual", 0)) if key == MODULAR else 0.
    return FINANCIAL_PARAMS["custo_manutencao_anual_por_poste"] + connectivity


def electrical_screen(*, conductor_m=10., cross_section_mm2=4., minimum_cell_c=0.):
    """Exemplo para um módulo e um MPPT, com condutores de cobre a 20 °C."""
    voc_cold = 51.6 * (1 + .0025 * (25 - minimum_cell_c))
    drop = 2 * .0175 * conductor_m * 13.36 / cross_section_mm2
    return dict(voc_cold_v=voc_cold, pv_drop_pct=100 * drop / 43.8,
                within_voc_and_power=voc_cold < 100 and PANEL_WP <= 780)


def telemetry_alerts(*, heartbeat_ok, lamp_command, lamp_current_ok, soc_percent, bms_alarm,
                     controller_alarm, irradiance_sufficient, yield_ratio, maintenance_due):
    """Estados já filtrados por persistência, sem inferir falha na perda de comunicação."""
    if not heartbeat_ok:
        return ["Comunicação indisponível; estado do equipamento desconhecido"]
    alerts = []
    if lamp_command and not lamp_current_ok:
        alerts.append("Luminária sem corrente quando comandada")
    if soc_percent < 20 or bms_alarm:
        alerts.append("Baixa carga ou alarme do BMS")
    if controller_alarm:
        alerts.append("Alarme do controlador")
    if irradiance_sufficient and yield_ratio < .6:
        alerts.append("Geração abaixo da referência; investigar painel e MPPT")
    if maintenance_due:
        alerts.append("Manutenção preventiva programada")
    return alerts
