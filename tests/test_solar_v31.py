import pandas as pd
import pytest

from dashboard import _v2_financial_summary
from solar_v2 import SocialAssumptions
from solar_v31 import (MODULAR, PROFILES, REFERENCE_PROFILE, WATTS, electrical_screen,
                       equipment_design, modular_cost, modular_design, telemetry_alerts)
from territorial_case import simulate_selected_segments


@pytest.mark.parametrize("watts", WATTS)
@pytest.mark.parametrize("profile", PROFILES)
def test_modular_quantities_cover_autonomy_and_recovery(watts, profile):
    scenario, energy = modular_design(led_w=watts, hsp=3.5, profile=profile)
    assert energy["meets_autonomy_eol"] and energy["meets_recovery"]
    assert scenario.battery_wh >= energy["minimum_battery_wh"] > scenario.battery_wh - 5120
    assert scenario.pv_wp >= energy["minimum_pv_wp"] > scenario.pv_wp - 585


def test_baseline_cost_and_ac_and_full_power_are_distinct():
    scenario, baseline = modular_design()
    assert baseline["daily_wh"] == 816
    assert baseline["autonomy_eol_days"] == pytest.approx(3.61411765)
    assert baseline["actual_recovery_days"] == pytest.approx(1.89767442)
    cost = modular_cost(scenario, baseline, 2000)
    assert cost["subtotal_unit"] == pytest.approx(sum(item["preco"] for item in cost["components"]))
    assert cost["contingency_unit"] == round(cost["subtotal_unit"] * .15, 2)
    assert cost["unit"] == 23411.69
    assert cost["capex"] == pytest.approx(cost["unit"] * 58)
    assert sum(item["componente"] == "bateria_lifepo4" for item in cost["components"]) == 1
    full, continuous = modular_design(profile="Contínuo 100% por 12 h")
    assert continuous["daily_wh"] == 1008 and full.battery_wh == 10240
    ac_scenario, ac = modular_design(ac=True)
    assert ac["daily_wh"] > baseline["daily_wh"] and ac["meets_autonomy_eol"]
    assert any(row["componente"] == "inversor" for row in modular_cost(ac_scenario, ac, 2000)["components"])


def test_common_budget_reaches_both_financial_paths_and_respects_replacement():
    ranking = pd.DataFrame({"br": [101], "uf": ["ES"], "km_inicio": [310], "km_fim": [312],
                            "mortos_noturno": [0]})
    options = {"modular_w": 100, "modular_profile": REFERENCE_PROFILE, "modular_remote_annual": 120}
    _, energy, cost = equipment_design(MODULAR, length_m=2000, spacing=35, height=8, hsp=4.5,
                                       luminaires=1, rows=1, options=options)
    _, national = _v2_financial_summary(ranking, {"anos_base": 5}, scenario_id=MODULAR,
                                        equipment_options=options)
    local = simulate_selected_segments(pd.DataFrame(), ranking, MODULAR, spacing_m=35, equipment_options=options)
    assert local["energy_v2"] == national["solar_v2"]["energy"] == energy
    assert local["capex"] == national["investimento_total"] == cost["capex"]
    assert national["opex_anual"] == local["manutencao_anual"] == 58 * 620
    replacement_years = len(SocialAssumptions().replacement_years())
    assert local["reserva_reposicoes_baterias_15_anos"] == pytest.approx(58 * 2 * 5999.99 * replacement_years)
    assert national["vpl"] < -national["investimento_total"]


def test_electrical_screen_and_loss_of_link_are_not_certification():
    screen = electrical_screen()
    assert screen["voc_cold_v"] > 51.6 and screen["within_voc_and_power"]
    assert screen["pv_drop_pct"] == pytest.approx(2.66894977)
    signals = dict(heartbeat_ok=False, lamp_command=True, lamp_current_ok=False, soc_percent=10,
                   bms_alarm=True, controller_alarm=True, irradiance_sufficient=True,
                   yield_ratio=.4, maintenance_due=True)
    assert telemetry_alerts(**signals) == ["Comunicação indisponível; estado do equipamento desconhecido"]
    assert len(telemetry_alerts(**(signals | {"heartbeat_ok": True}))) == 5
