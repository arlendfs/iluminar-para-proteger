"""Pré-dimensionamento solar V2. Valores físicos e preços são hipóteses, não projeto executivo."""

from __future__ import annotations

import math
from dataclasses import dataclass


PHOTOMETRY_STATUS = "PRÉ-DIMENSIONADO — CONFORMIDADE FOTOMÉTRICA NÃO VERIFICADA"
PRICE_STATUS = "ESTIMATIVA NÃO COTADA"
PROFILE = ((4.0, 1.0), (4.0, 0.8), (4.0, 0.6))
SOURCE_VEV = "https://www.gov.br/transportes/pt-br/assuntos/transporte-terrestre/copy_of__SNTT__Produto_1.D.1_21112022.pdf"
SOURCE_IPCA = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/202201,202610?formato=json"
SOURCE_SUNDATA = "https://www.cresesb.cepel.br/index.php?section=sundata"
SOURCE_ZTL8 = "https://www.neosolar.com.br/loja/poste-solar-ztroon-ztl8-8-metros-luminaria-led-80w-14000lml.html"
SOURCE_ZTL8_DATASHEET = "https://www.neosolar.com.br/amfile/file/download/file/333/product/35389/"
ZTL8_CHECK_DATE = "22 nov. 2026"
VEV_BASE = 5_680_000.0
IPCA_BASE = 6153.09
IPCA_REFERENCE = 7706.59
VEV_CURRENT = round(VEV_BASE * IPCA_REFERENCE / IPCA_BASE, 2)


@dataclass(frozen=True)
class SolarScenario:
    led_w: int
    battery_wh: int
    pv_wp: int
    height_m: float = 8.0
    spacing_m: int = 35
    layout: str = "dois_paineis"


PRIMARY_V2 = "v2_80"
PRIMARY_V2_LABEL = "V2 — Cenário C (Comercial)"


def scenario_label(key: str) -> str:
    return PRIMARY_V2_LABEL if key == PRIMARY_V2 else f"V2 {SCENARIOS_V2[key].led_w} W"


@dataclass(frozen=True)
class SocialAssumptions:
    vev: float = VEV_CURRENT
    discount: float = 0.08
    horizon: int = 15
    replacement_interval: int = 5
    first_replacement: int = 5
    residual: float = 0.0

    def replacement_years(self):
        return range(self.first_replacement, self.horizon, self.replacement_interval)


REDUCTIONS = (("Nulo", 0.0), ("Conservador", .10), ("Intermediário", .20), ("Exploratório", .35))


SCENARIOS_V2 = {
    "v2_40": SolarScenario(40, 2500, 240, spacing_m=50, layout="integrado"),
    "v2_80": SolarScenario(80, 4500, 500),
    "v2_100": SolarScenario(100, 5400, 600),
    "v2_150": SolarScenario(150, 8000, 900, layout="separado"),
    "v2_200": SolarScenario(200, 10500, 1200, layout="separado"),
}
SPACINGS_M = (25, 30, 35, 40, 50)
LAYOUTS = ("integrado", "dois_paineis", "separado", "hibrido")


def solar_balance(
    led_w: float, battery_wh: float, pv_wp: float, *, hsp: float = 4.5,
    generation_yield: float = 0.8, dod: float = 0.8,
    discharge_efficiency: float = 0.9, eol_capacity: float = 0.8,
    autonomy_days: float = 3, recovery_days: float = 3,
    cloud_factor: float = 0.25, telemetry_w: float = 2,
    profile: tuple[tuple[float, float], ...] = PROFILE,
) -> dict:
    """Energy in Wh delivered to loads; generation and discharge losses are separate."""
    if min(led_w, battery_wh, pv_wp, hsp, autonomy_days, recovery_days) <= 0:
        raise ValueError("Potência, capacidade, HSP e dias devem ser positivos")
    if any(not 0 < v <= 1 for v in (generation_yield, dod, discharge_efficiency, eol_capacity, cloud_factor)):
        raise ValueError("Rendimentos e frações devem estar em (0, 1]")
    if telemetry_w < 0 or any(h < 0 or not 0 <= f <= 1 for h, f in profile):
        raise ValueError("Perfil noturno inválido")
    equivalent_hours = sum(h * fraction for h, fraction in profile)
    led_wh = led_w * equivalent_hours
    telemetry_wh = telemetry_w * 24
    daily_wh = led_wh + telemetry_wh
    minimum_battery_wh = daily_wh * autonomy_days / (dod * discharge_efficiency * eol_capacity)
    minimum_pv_wp = daily_wh * (1 + autonomy_days / recovery_days) / (hsp * generation_yield)
    useful_bol_wh = battery_wh * dod * discharge_efficiency
    useful_eol_wh = useful_bol_wh * eol_capacity
    solar_wh = pv_wp * hsp * generation_yield
    surplus_wh = solar_wh - daily_wh
    deficit_cloud_wh = max(0.0, daily_wh - solar_wh * cloud_factor)
    debt_wh = daily_wh * autonomy_days
    actual_recovery_days = debt_wh / surplus_wh if surplus_wh > 0 else math.inf
    return {
        "led_w": led_w, "battery_wh": battery_wh, "pv_wp": pv_wp,
        "equivalent_hours": equivalent_hours, "led_wh": led_wh,
        "telemetry_wh": telemetry_wh, "daily_wh": daily_wh,
        "minimum_battery_wh": minimum_battery_wh, "minimum_pv_wp": minimum_pv_wp,
        "useful_bol_wh": useful_bol_wh, "useful_eol_wh": useful_eol_wh,
        "autonomy_bol_days": useful_bol_wh / daily_wh,
        "autonomy_eol_days": useful_eol_wh / daily_wh,
        "solar_wh": solar_wh, "surplus_wh": surplus_wh,
        "cloud_deficit_wh": deficit_cloud_wh,
        "recovery_debt_wh": debt_wh, "actual_recovery_days": actual_recovery_days,
        "wasted_when_full_wh": max(0.0, surplus_wh),
        "generation_insufficient": surplus_wh <= 0,
        "meets_autonomy_eol": useful_eol_wh >= debt_wh,
        "meets_recovery": actual_recovery_days <= recovery_days,
        "hsp": hsp, "generation_yield": generation_yield,
        "discharge_efficiency": discharge_efficiency,
    }


def hsp_sensitivity(scenario: SolarScenario, hsp_values=(3.5, 4.5, 5.5)) -> dict:
    """Illustrative HSP values until monthly SunData location data are supplied."""
    return {float(hsp): solar_balance(scenario.led_w, scenario.battery_wh, scenario.pv_wp, hsp=hsp)
            for hsp in hsp_values}


def post_count(length_m: float, spacing_m: float, rows: int = 1) -> int:
    if length_m <= 0 or spacing_m <= 0 or rows <= 0:
        raise ValueError("Extensão, espaçamento e fileiras devem ser positivos")
    return math.ceil(length_m / spacing_m) * rows


def physical_screen(scenario: SolarScenario, *, module_efficiency: float = 0.20,
                    areal_mass_kg_m2: float = 12.0, wind_pressure_pa: float | None = None) -> dict:
    """Area and mass are screening estimates; structure/foundation need site and product data."""
    if not 0 < module_efficiency <= 1 or areal_mass_kg_m2 <= 0:
        raise ValueError("Hipóteses físicas inválidas")
    area_m2 = scenario.pv_wp / (1000 * module_efficiency)
    return {
        "panel_area_m2": area_m2, "panel_mass_kg": area_m2 * areal_mass_kg_m2,
        "wind_exposed_area_m2": area_m2,
        "wind_force_n": area_m2 * wind_pressure_pa if wind_pressure_pa is not None else None,
        "layout": scenario.layout,
        "structure_status": "NÃO VERIFICADA — requer vento local, fixação, fundação e ficha do módulo",
        "maintenance_access_status": "NÃO VERIFICADO — requer plano de acesso em altura",
    }


def electrical_compatibility(system_v: float, led_min_v: float | None = None,
                             led_max_v: float | None = None, controller_battery_v: float | None = None,
                             pv_voc_v: float | None = None, controller_pv_max_v: float | None = None) -> str:
    if any(x is None for x in (led_min_v, led_max_v, controller_battery_v, pv_voc_v, controller_pv_max_v)):
        return "NÃO VERIFICADA — faltam fichas elétricas da luminária, bateria, painel e controlador"
    if not (led_min_v <= system_v <= led_max_v) or controller_battery_v != system_v or pv_voc_v > controller_pv_max_v:
        return "INCOMPATÍVEL — revisar tensão e limites do controlador"
    return "COMPATÍVEL NOS LIMITES INFORMADOS — confirmar proteções e conectores"


def photometry_status(*, road_class: str | None = None, ies_ldt: str | None = None,
                      geometry_verified: bool = False, reflectance_verified: bool = False) -> str:
    # Even with inputs, this module does not run a photometric calculation.
    return PHOTOMETRY_STATUS


def vev_ipca_record(destination_index: float = IPCA_REFERENCE, destination_month: str = "2026-10") -> dict:
    """IBGE SIDRA table 1737, variable 2266, national monthly index; verified 2026-11-12."""
    original = VEV_BASE
    source_index = IPCA_BASE
    if destination_index <= 0:
        raise ValueError("Índice IPCA deve ser positivo")
    return {
        "valor_original": original, "data_base_original": "2022-01",
        "indice_original": source_index, "indice_destino": destination_index,
        "data_base_destino": destination_month,
        "valor_atualizado": original * destination_index / source_index,
        "fonte": SOURCE_VEV, "fonte_indice": SOURCE_IPCA,
    }


_COMPONENTS = (
    "poste_robusto", "fundacao", "bracos_suportes", "luminaria", "painel_fv",
    "bateria_lifepo4", "mppt_bms", "telemetria", "protecao_eletrica",
    "transporte", "instalacao", "sinalizacao_obra", "engenharia",
)


def cost_components(scenario: SolarScenario) -> list[dict]:
    """Explicit unquoted placeholders for preliminary sensitivity, never market quotations."""
    led, pv, battery = scenario.led_w, scenario.pv_wp, scenario.battery_wh
    values = (
        6500 + 18 * (led - 40), 3000 + 8 * (led - 40), 900 + 4 * (led - 40),
        1200 + 12 * led, 1000 + 4 * pv, 1200 + 1.5 * battery,
        800 + 1.5 * pv, 900, 550 + 0.5 * pv, 1200 + 4 * (led - 40),
        2500 + 6 * (led - 40), 700, 1800,
    )
    return [{"componente": key, "preco": float(value), "unidade": "R$/poste",
             "fonte": "Hipótese interna paramétrica V2; cotação pendente", "url": None,
             "data": "2026-11-12", "especificacao": f"LED {led} W; FV {pv} Wp; bateria {battery} Wh",
             "cenario": f"v2_{led}", "status_cotacao": PRICE_STATUS}
            for key, value in zip(_COMPONENTS, values)]


def scenario_cost(scenario: SolarScenario, length_m: float, spacing_m: float | None = None,
                  *, rows: int = 1, contingency: float = 0.15) -> dict:
    if not 0 <= contingency < 1:
        raise ValueError("Contingência inválida")
    components = cost_components(scenario)
    subtotal = sum(item["preco"] for item in components)
    unit = subtotal * (1 + contingency)
    spacing = spacing_m or scenario.spacing_m
    posts = post_count(length_m, spacing, rows)
    return {"components": components, "subtotal_unit": subtotal,
            "contingency_unit": subtotal * contingency, "unit": unit,
            "posts": posts, "capex": unit * posts,
            "cost_per_km": unit * posts / (length_m / 1000),
            "cost_per_segment": unit * posts, "spacing_m": spacing,
            "length_m": length_m, "rows": rows,
            "status_cotacao": PRICE_STATUS}


def social_cashflow(*, capex: float, posts: int, observed_deaths: float, years_observed: float,
                    effect: float, vev: float | None = None, discount: float = 0.08,
                    years: int = 15, maintenance_per_post: float = 500,
                    battery_replacement_per_post: float = 0,
                    replacement_interval: int = 5, first_replacement: int | None = None,
                    residual: float = 0.0, annual_benefit_override: float | None = None,
                    baseline_annual_override: float | None = None) -> dict:
    """Conditional social model; only death risk is valued to avoid mixed injury costs."""
    if years_observed <= 0 or not 0 <= effect <= 1 or discount <= -1 or years <= 0 or replacement_interval <= 0:
        raise ValueError("Parâmetros econômicos inválidos")
    vev = vev if vev is not None else vev_ipca_record()["valor_atualizado"]
    annual_deaths_avoided = observed_deaths / years_observed * effect
    annual_benefit = annual_deaths_avoided * vev
    if annual_benefit_override is not None:
        annual_benefit = annual_benefit_override
    annual_opex = posts * maintenance_per_post
    replacement_years = list(range(first_replacement or replacement_interval, years, replacement_interval))
    flows = [-capex] + [annual_benefit - annual_opex -
                        (posts * battery_replacement_per_post if year in replacement_years else 0)
                        + (residual if year == years else 0)
                        for year in range(1, years + 1)]
    discounted_benefits = sum(annual_benefit / (1 + discount) ** year for year in range(1, years + 1))
    discounted_costs = capex + sum((annual_benefit - flow) / (1 + discount) ** year
                                   for year, flow in enumerate(flows[1:], 1))
    npv = discounted_benefits - discounted_costs
    annuity_factor = sum(1 / (1 + discount) ** year for year in range(1, years + 1))
    baseline_annual = (observed_deaths / years_observed * vev if baseline_annual_override is None
                       else baseline_annual_override)
    baseline_pv = baseline_annual * annuity_factor
    cumulative = -capex
    payback = None
    discounted_cumulative = -capex
    discounted_payback = None
    for year, flow in enumerate(flows[1:], 1):
        previous = cumulative
        cumulative += flow
        if payback is None and cumulative >= 0 and flow > 0:
            payback = year - 1 + abs(previous) / flow
        discounted_flow = flow / (1 + discount) ** year
        previous_discounted = discounted_cumulative
        discounted_cumulative += discounted_flow
        if discounted_payback is None and discounted_cumulative >= 0 and discounted_flow > 0:
            discounted_payback = year - 1 + abs(previous_discounted) / discounted_flow
    def npv_at(rate):
        return sum(flow / (1 + rate) ** year for year, flow in enumerate(flows))
    irr = None
    low, high = -0.99, 10.0
    if npv_at(low) * npv_at(high) < 0:
        for _ in range(90):
            middle = (low + high) / 2
            if npv_at(low) * npv_at(middle) <= 0:
                high = middle
            else:
                low = middle
        irr = (low + high) / 2
    return {"annual_deaths_avoided": annual_deaths_avoided,
            "annual_benefit": annual_benefit, "annual_opex": annual_opex,
            "flows": flows, "npv": npv, "irr": irr,
            "benefit_cost": discounted_benefits / discounted_costs if discounted_costs > 0 else None,
            "payback_years": payback, "discounted_payback_years": discounted_payback,
            "discount": discount, "discounted_costs": discounted_costs,
            "break_even_effect": max(0, discounted_costs) / baseline_pv if baseline_pv > 0 else None,
            "break_even_deaths_equivalent": max(0, discounted_costs) / vev if vev > 0 else None,
            "replacement_years": replacement_years,
            "effect": effect, "vev": vev, "conditional": True}
