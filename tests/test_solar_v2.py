"""Checks for the independent V2 pre-sizing assumptions and conditional economics."""

import math

import pytest
import pandas as pd

from solar_v2 import (PHOTOMETRY_STATUS, PRICE_STATUS, SCENARIOS_V2,
                      cost_components, electrical_compatibility, hsp_sensitivity,
                      photometry_status, post_count, scenario_cost, social_cashflow,
                      solar_balance, vev_ipca_record)


@pytest.mark.parametrize("power", [40, 80, 100, 150, 200])
def test_five_scenarios_energy_and_cost(power):
    scenario = SCENARIOS_V2[f"v2_{power}"]
    energy = solar_balance(scenario.led_w, scenario.battery_wh, scenario.pv_wp)
    cost = scenario_cost(scenario, 2000, scenario.spacing_m)
    assert energy["daily_wh"] == power * 9.6 + 48
    assert energy["useful_eol_wh"] == pytest.approx(scenario.battery_wh * .8 * .9 * .8)
    assert energy["meets_autonomy_eol"] and energy["meets_recovery"]
    assert cost["posts"] == math.ceil(2000 / scenario.spacing_m)
    assert cost["capex"] == cost["unit"] * cost["posts"]
    assert cost["status_cotacao"] == PRICE_STATUS
    assert all(set(row) >= {"preco", "unidade", "fonte", "url", "data", "especificacao", "cenario", "status_cotacao"}
               and row["url"] is None and row["status_cotacao"] == PRICE_STATUS
               for row in cost_components(scenario))


def test_80w_balance_and_clouds():
    e = solar_balance(80, 4500, 500)
    assert e["daily_wh"] == 816
    assert e["minimum_battery_wh"] == pytest.approx(4250)
    assert e["minimum_pv_wp"] == pytest.approx(453.333333)
    assert e["useful_bol_wh"] == 3240
    assert e["useful_eol_wh"] == 2592
    assert e["solar_wh"] == 1800
    assert e["cloud_deficit_wh"] == 366
    assert e["recovery_debt_wh"] == 2448
    assert e["actual_recovery_days"] == pytest.approx(2448 / 984)
    assert solar_balance(80, 4500, 240)["generation_insufficient"] is False
    assert solar_balance(80, 4500, 240)["meets_recovery"] is False
    sensitivity = hsp_sensitivity(SCENARIOS_V2["v2_80"])
    assert sensitivity[3.5]["actual_recovery_days"] > 3
    assert sensitivity[5.5]["actual_recovery_days"] < 3


def test_geometry_electrical_and_photometry_limits():
    assert post_count(2000, 35) == 58
    assert post_count(2000, 35, 2) == 116
    assert "NÃO VERIFICADA" in electrical_compatibility(24)
    assert "INCOMPATÍVEL" in electrical_compatibility(24, 12, 48, 24, 100, 80)
    assert "COMPATÍVEL" in electrical_compatibility(24, 12, 48, 24, 60, 80)
    assert photometry_status(road_class="M3", ies_ldt="x.ies", geometry_verified=True,
                             reflectance_verified=True) == PHOTOMETRY_STATUS


def test_vev_update_and_conditional_cashflow():
    record = vev_ipca_record()
    assert record["valor_atualizado"] == pytest.approx(5_680_000 * 7706.59 / 6153.09)
    assert record["data_base_destino"] == "2026-10"
    result = social_cashflow(capex=100_000, posts=2, observed_deaths=10,
                             years_observed=5, effect=.1, vev=record["valor_atualizado"],
                             years=10, maintenance_per_post=500,
                             battery_replacement_per_post=2000)
    assert result["annual_deaths_avoided"] == pytest.approx(.2)
    assert result["flows"][0] == -100_000
    assert result["flows"][5] == pytest.approx(result["annual_benefit"] - 1000 - 4000)
    assert result["npv"] == pytest.approx(sum(flow / 1.08**year for year, flow in enumerate(result["flows"])))
    assert result["conditional"] is True


def test_active_scenario_changes_dashboard_and_territorial_costs():
    from dashboard import _v2_financial_summary
    from territorial_case import simulate_selected_segments

    top = pd.DataFrame({"trecho_id": ["BR-101 (ES) km 10,0 a 12,0"],
                        "mortos_noturno": [1]})
    legacy = {"anos_base": 5, "dimensionamento": {}, "cenarios": {}}
    _, summary_80 = _v2_financial_summary(top, legacy, scenario_id="v2_80")
    _, summary_200 = _v2_financial_summary(top, legacy, scenario_id="v2_200")
    assert summary_80["solar_v2"]["energy"]["daily_wh"] == 816
    assert summary_200["solar_v2"]["energy"]["daily_wh"] == 1968
    assert summary_200["investimento_total"] > summary_80["investimento_total"]
    assert summary_200["solar_v2"]["social"]["conditional"]

    territory = simulate_selected_segments(pd.DataFrame(), top, "v2_200", 35,
                                            allow_exploratory_vpl=False)
    assert territory["energy_v2"]["daily_wh"] == 1968
    assert territory["capex"] == summary_200["investimento_total"]
    assert territory["vpl_exploratorio_disponivel"] is False

    _, adjusted = _v2_financial_summary(top, legacy, scenario_id="v2_200", hsp=3.5,
                                        height_m=10, spacing_m=40, luminaires_per_pole=2,
                                        pole_layout="bilateral", cost_factor=1.2)
    local_adjusted = simulate_selected_segments(pd.DataFrame(), top, "v2_200", 40,
                                                 allow_exploratory_vpl=False, hsp=3.5,
                                                 height_m=10, luminaires_per_pole=2,
                                                 pole_layout="bilateral", cost_factor=1.2)
    assert local_adjusted["energy_v2"]["daily_wh"] == 3888
    assert local_adjusted["postes"] == 100
    assert local_adjusted["capex"] == adjusted["investimento_total"]
    assert local_adjusted["scenario_v2"].height_m == 10


def test_territorial_counterfactual_uses_union_and_schedules_replacements():
    from solar_v2 import SocialAssumptions
    from territorial_case import simulate_selected_segments

    data = pd.DataFrame({"id": [1, 1, 2, 3, 4], "uf": ["ES"] * 5, "br": [101] * 5,
                         "km": [314., 314., 315., 316., 315.],
                         "fase_dia_oficial": ["Plena Noite"] * 4 + ["Pleno dia"],
                         "mortos": [2, 2, 1, 1, 1]})
    causes = pd.DataFrame({"id": [1, 1, 1, 2, 3, 4], "causa_acidente": [
        "Reação tardia", "Ausência de reação", "Reação tardia", "Condutor dormindo",
        "Ultrapassagem indevida", "Reação tardia"]})
    segments = pd.DataFrame({"uf": ["ES"], "br": ["101"], "km_inicio": [314.], "km_fim": [316.]})
    assumptions = SocialAssumptions(vev=5_680_000, discount=.1, horizon=6, first_replacement=2,
                                    replacement_interval=3, residual=1000)
    result = simulate_selected_segments(data, segments, "v2_80", 35, assumptions=assumptions,
                                        causes=causes, years_observed=5)
    assert result["eligible_deaths"] == 2
    assert result["eligible_fatal_crashes"] == 1
    assert result["postes"] == 58
    null, _, _, exploratory = result["counterfactual"]
    assert null["replacement_years"] == [2, 5]
    assert null["flows"][2] == -result["manutencao_anual"] - result["replacement_total"]
    assert null["flows"][6] == -result["manutencao_anual"] + 1000
    assert exploratory["historical_benefit"] == pytest.approx(2 * .35 * 5_680_000)
    assert exploratory["annual_benefit"] == pytest.approx(exploratory["historical_benefit"] / 5)
    assert exploratory["npv"] == pytest.approx(sum(flow / 1.1**year for year, flow in enumerate(exploratory["flows"])))


def test_primary_budget_and_published_vev():
    from config import CENARIOS_ORCAMENTO, DEFAULT_SPACING_M, ECONOMIC_VALUES
    from solar_v2 import PRIMARY_V2, SocialAssumptions

    scenario = SCENARIOS_V2[PRIMARY_V2]
    c = CENARIOS_ORCAMENTO["cenario_c"]
    legacy_unit = (c["custo_kit"] + c["custo_instalacao_fundacao"] + c["custo_telemetria"]) * (1 + c["contingencia_pct"])
    v2 = scenario_cost(scenario, 2000)
    assert (scenario.led_w, scenario.height_m, scenario.spacing_m, scenario.pv_wp, scenario.battery_wh) == (80, 8, 35, 500, 4500)
    assert post_count(2000, DEFAULT_SPACING_M) == 40
    assert 5 * v2["posts"] == 290
    assert 290 * legacy_unit == pytest.approx(8_203_766.50)
    assert 5 * v2["capex"] == pytest.approx(11_525_760)
    assert SocialAssumptions().vev == ECONOMIC_VALUES["valor_vida_estatistica"] == 7_114_056.71
