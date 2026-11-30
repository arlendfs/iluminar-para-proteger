import pandas as pd
import pytest

from visibility_v32 import (ECONOMIC_METHODS, IPCA_201412, IPCA_REFERENCE, baseline_values,
                             classify, evaluate, evidence_for, pilot_cost, pilot_scope, pilot_windows, projection,
                             report_section, segment_filter, summary, valuation_memory)


def sample():
    return pd.DataFrame({"id": [522842, 686927, 3, 4, 5, 6], "uf": ["ES"]*6,
        "municipio": ["VILA VELHA"]*6, "br": [101]*6, "km": [312., 311.9, 311.86, 312.05, 312.5, 320.0],
        "ano": [2023, 2025, 2023, 2023, 2025, 2025],
        "fase_dia_oficial": ["Plena Noite", "Pleno dia", "Plena Noite", "Plena Noite", "Amanhecer", "Plena Noite"],
        "mortos": [1, 1, 0, 0, 0, 0], "feridos_graves": [0, 0, 1, 0, 0, 0], "feridos_leves": [1, 0, 0, 0, 1, 0],
        "tipo_acidente": ["Atropelamento de Pedestre", "Atropelamento de Pedestre",
                         "Colisão traseira", "Colisão lateral", "Incêndio", "Danos eventuais"]})


def factors():
    return pd.DataFrame({"id": [522842, 522842, 686927, 3, 3, 4, 5, 6],
                         "causa_acidente": ["Iluminação deficiente", "Iluminação deficiente", "Iluminação deficiente",
                            "Velocidade Incompatível", "Manobra de mudança de faixa", "Condutor Dormindo",
                            "Deficiência ou não Acionamento do Sistema de Iluminação/Sinalização do Veículo", "Ingestão de Álcool"]})


def test_precedence_preserves_people_aggregates_and_is_independent_of_day_phase():
    raw = sample()
    actual = classify(pd.concat([raw, raw.iloc[[0]]]), factors(), include_factors=True)
    assert list(actual.classe) == ["A", "A", "D", "E", "E", "E"]
    assert actual.loc[3, "sinal_C"] and actual.loc[3, "sinal_D"]
    assert actual.loc[522842, "fatores_prf"] == "Iluminação deficiente"
    assert summary(actual).ocorrencias.sum() == 6 and int(actual.mortos.sum()) == 2
    assert actual.classe.equals(classify(raw.assign(fase_dia_oficial="Anoitecer"), factors()).classe)


def test_modes_are_mutually_exclusive_and_zero_reduction_yields_negative_cost():
    raw = sample()
    classified = classify(raw, factors())
    modes = list(ECONOMIC_METHODS)
    values = baseline_values(classified, modes[0], 1000)
    assert values["mortos"] == 2000
    assert values["feridos_leves"] == pytest.approx((6987 + 6629.44) * IPCA_REFERENCE / IPCA_201412)
    assert "mortos" not in baseline_values(classified, modes[1], 1000)
    selected, legacy, scenarios, _ = evaluate(classified, raw, factors(), {}, years=3, assumptions=None,
                                               costs={"capex": 150000, "opex": 500, "replacement": 1000})
    assert list(selected.index) == [522842, 3] and legacy.empty
    assert scenarios[0]["annual_benefit"] == 0 and scenarios[0]["npv"] == -scenarios[0]["discounted_costs"]
    assert scenarios[3]["annual_benefit"] == sum(scenarios[3]["by_outcome"].values())
    assert evaluate(classified, raw, None, {}, years=0, assumptions=None, costs=None)[2] == []


def test_pilot_boundaries_and_evidence_scope_and_costs():
    raw = sample()
    pilot, start, end = pilot_scope(raw, 200)
    assert (start, end) == (311.85, 312.05)
    assert list(pilot.id) == [522842, 686927, 3]
    assert len(pilot_scope(raw, 2000)[0]) > len(pilot)
    assert {e["id_prf"] for e in evidence_for(pilot, municipality="Vila Velha", km_range=(start, end))} == {"522842", "686927", None}
    assert evidence_for(raw, municipality="Vitória") == []
    assert 105000 < pilot_cost(200, "Postes solares novos")["capex"] < 145000
    assert pilot_cost(200, "Modernização") is None
    assert pilot_cost(200, "Modernização", fixed=1000, variable=100, opex=10, replacement=0)["capex"] == 1020
    segments = pd.DataFrame({"br": [101, 101], "uf": ["ES", "ES"], "km_inicio": [311.8, 311.9], "km_fim": [312.1, 313]})
    assert len(segment_filter(raw, segments)) == 5


def test_report_memory_and_pilot_reconcile_with_projected_flows():
    raw = sample()
    causes = factors()
    classified = classify(raw, causes)
    windows = list(pilot_windows(classified, causes, {}, None, None, 3, 500))
    assert [row[0] for row in windows] == [200, 500, 1000, 2000]
    assert [len(row[3]) for row in windows] == [3, 4, 4, 5]
    assert all(row[4].mortos.sum() == 1 for row in windows)
    assert all(row[4].feridos_leves.sum() == 1 for row in windows)
    eligible, costs = windows[0][4:6]
    rates = {"mortos": .10, "feridos_graves": .15, "fatais": .25, "nao_fatais": .50}
    for mode in ECONOMIC_METHODS:
        memory = valuation_memory(eligible, mode, None, 3, rates)
        expected = projection(eligible, costs=costs, years_observed=3, mode=mode, rates=rates)
        assert sum(row[-2] for row in memory) == pytest.approx(expected["annual_benefit"])
        assert sum(row[-1] for row in memory) == pytest.approx(expected["discounted_benefit"])
        assert any(row[1] == "SNTT" for row in memory) == mode.startswith("A")

    from reportlab.lib.styles import getSampleStyleSheet
    story = []
    styles = getSampleStyleSheet()
    executive = report_section(story, raw.assign(municipio="VITORIA"), causes,
                               styles["Heading2"], styles["BodyText"], settings={}, municipality="Vitória")
    document = " ".join(executive + [element.getPlainText() for element in story if hasattr(element, "getPlainText")])
    assert "Sem investigação documental complementar cadastrada neste recorte." in document
    assert all(token not in document for token in ("Seringal", "522842", "2481/2025"))
