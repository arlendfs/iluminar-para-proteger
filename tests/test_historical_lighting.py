import pandas as pd

from historical_lighting import (
    INDEPENDENT, LATER, PRESENCE, SPECIFIC, UNKNOWN, audit_occurrences,
    candidate_cases, infrastructure_match, infrastructure_matrix, priority_records,
)


def test_verified_dates_road_km_direction_and_snv_are_all_required():
    event = {"br": 101, "uf": "ES", "km": 313., "sentido": "Crescente", "data": "2025-04-15"}
    item = {"br": 101, "uf": "ES", "km_inicio": 312, "km_fim": 314,
            "sentido": "Crescente", "pista_principal": True, "classe": PRESENCE,
            "vigencia_inicio": "2024-01-01", "vigencia_fim": "2025-12-31"}
    assert infrastructure_match(event, [item], True)[0] == PRESENCE
    assert infrastructure_match(event, [item], False)[0] == UNKNOWN
    for change in ({"br": 447}, {"uf": "BA"}, {"km": 315}, {"sentido": "Decrescente"}, {"data": "2026-01-01"}):
        assert infrastructure_match(event | change, [item], True)[0] == UNKNOWN
    assert infrastructure_match(event, [item | {"vigencia_fim": None}], True)[0] == UNKNOWN
    later = item | {"vigencia_inicio": "2025-05-01", "instalacao_comprovada": True}
    assert infrastructure_match(event, [later], True)[0] == LATER
    assert infrastructure_match(event, [item | {"pista_principal": False}], True)[0] == UNKNOWN
    overnight = item | {"hora_inicio": "18:00", "hora_fim": "05:00"}
    assert infrastructure_match(event | {"horario": "22:30"}, [overnight], True)[0] == PRESENCE
    assert infrastructure_match(event | {"horario": "03:00"}, [overnight], True)[0] == PRESENCE
    assert infrastructure_match(event | {"horario": "09:00"}, [overnight], True)[0] == UNKNOWN
    assert infrastructure_match(event, [overnight], True)[0] == UNKNOWN


def test_audit_retains_occurrences_and_does_not_sum_relational_causes(monkeypatch):
    rows = pd.DataFrame([{"id": 673936, "br": 101, "uf": "ES", "km": 313,
                          "data_inversa": "2025-04-15", "horario": "22:30:00",
                          "fase_dia_oficial": "Plena Noite", "tipo_acidente": "Colisão traseira",
                          "mortos": 1}] * 2)
    causes = pd.DataFrame({"id": [673936] * 3, "causa_acidente": ["Iluminação deficiente"] * 2 + ["Chuva"]})
    snapshot = rows.copy(deep=True)
    audit = audit_occurrences(priority_records(rows), causes)
    assert len(audit) == 1 and audit.mortos.sum() == 1
    assert audit.iloc[0].relacao == SPECIFIC and audit.iloc[0].infraestrutura == UNKNOWN
    assert audit.iloc[0].confianca_noticia.startswith("Alta")
    assert audit.iloc[0].universo_b and not audit.iloc[0].universo_c
    assert audit.iloc[0].fatores.count("Iluminação deficiente") == 1
    assert audit_occurrences(rows.assign(horario="20:10"), causes).iloc[0].fonte_noticia == ""
    pd.testing.assert_frame_equal(rows, snapshot)

    from historical_lighting import catalog
    original = catalog()
    monkeypatch.setattr("historical_lighting.catalog", lambda: original | {"revisoes_tecnicas": [{
        "id": "673936", "data": "2025-04-15", "fonte": "gazeta15",
        "revisada": True, "justificativa": "Hipótese sintética de teste", "relacao": INDEPENDENT,
    }]})
    independent = audit_occurrences(rows, causes)
    assert independent.iloc[0].relacao == INDEPENDENT and independent.iloc[0].classificacao == "A"
    assert candidate_cases(independent).empty
    assert len(independent) == 1 and independent.mortos.sum() == 1


def test_candidate_table_preserves_source_conflicts_and_original_prf_terms():
    rows = pd.DataFrame([dict(id=522842, uf="ES", br=101, km=312, municipio="VILA VELHA",
                              data_inversa="2023-05-13", horario="19:10", mortos=1,
                              fase_dia_oficial="Plena Noite", tipo_acidente="Atropelamento de Pedestre")])
    causes = pd.DataFrame({"id": [522842, 522842], "causa_principal": ["Não", "Sim"],
                           "causa_acidente": ["Iluminação deficiente", "Pedestre cruzava a pista fora da faixa"]})
    row = candidate_cases(audit_occurrences(rows, causes)).iloc[0]
    assert row.classificacao == "A/B"
    assert "Pedestre cruzava a pista fora da faixa" in row.fatores
    assert row.iluminacao_registrada_prf == "Iluminação deficiente"
    assert row.noticia_publicacao == "2023-05-14" and row.noticia_data_evento == "2023-05-13"
    assert row.noticia_url.startswith("https://") and row.confianca_noticia.startswith("Candidata")
    assert "ciclista" in row.evidencias_contrarias and "fotometria" in row.nota_relacao
    assert row.infraestrutura == UNKNOWN and not row.universo_c


def test_annual_matrix_marks_unlocated_and_outside_sources_as_unknown():
    matrix = infrastructure_matrix()
    assert len(matrix) == 25 and not matrix.duplicated(["segmento", "ano"]).any()
    assert matrix.situacao.eq(UNKNOWN).all()
    assert matrix[["implantacao", "operacao", "manutencao", "potencia_w", "quantidade_luminarias"]].isna().all().all()
    br447 = matrix.loc[matrix.segmento.str.startswith("BR-447") & matrix.ano.eq(2023)]
    assert br447.km.eq("Indeterminado").all() and br447.urls.str.contains("cariacica.es.gov.br").all()
    br101 = matrix.loc[matrix.segmento.str.startswith("BR-101") & matrix.ano.eq(2025)]
    assert br101.km.eq("Não").all() and br101.paginas.str.contains("11–12").all()
