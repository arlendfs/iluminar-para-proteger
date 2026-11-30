"""Generate and validate the three PDFs from the normal Streamlit entry points."""
from io import BytesIO
from pathlib import Path
import sys

from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    v321 = "--v321" in sys.argv
    v32 = "--v32" in sys.argv or v321
    v31 = "--v31" in sys.argv or v32
    v3 = "--v3" in sys.argv or v31
    output = ROOT / "output" / "pdf"
    if v3:
        output /= "v321" if v321 else "v32" if v32 else "v31" if v31 else "v3"
    output.mkdir(parents=True, exist_ok=True)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180).run()
    app.checkbox(key="use_local_folder").set_value(True).run()
    app.multiselect[0].set_value(
        [f"acidentes{year}_todas_causas_tipos.parquet" for year in range(2021, 2026)]
    ).run()
    app.button(key="btn_carregar_dados").click().run()
    app.radio(key="active_dashboard_module").set_value("Estudos Territoriais").run()
    assert app.selectbox(key="territory_city").value == "Vila Velha"
    assert app.selectbox(key="territory_scenario").value == "v2_80"
    assert app.number_input(key="territory_spacing").value == 35
    if v3:
        import pandas as pd
        from historical_lighting import candidate_cases, catalog, infrastructure_matrix, pilot_audit, segment_findings
        from territorial_case import territorial_audit

        app.checkbox(key="show_historical_lighting").set_value(True).run()
        assert not app.exception, [item.message for item in app.exception]
        assert any(button.label == "Baixar candidatas B" for button in app.get("download_button"))
        assert any(button.label == "Baixar matriz histórica V3" for button in app.get("download_button"))
        app.checkbox(key="show_historical_lighting").set_value(False).run()
        data = app.session_state["cached_analyzer_data"]
        causes = app.session_state["cached_analyzer_causas"]
        people = app.session_state["cached_analyzer_pessoas"]
        assert len(data) == data.id.nunique() == 342_626
        assert int(territorial_audit(data)["vila_elegivel"].sum()) == 126
        assert not people.duplicated(["id", "pesid"]).any()
        audit = pilot_audit(data, causes)
        candidates = candidate_cases(audit)
        matrix = infrastructure_matrix().drop(columns="codigos_fontes")
        assert len(matrix) == 25 and not matrix.duplicated(["segmento", "ano"]).any()
        assert matrix.situacao.eq("Desconhecida").all() and matrix.potencia_w.isna().all()
        candidates.to_csv(output / "candidatas_b_v3.csv", index=False, encoding="utf-8-sig")
        matrix.to_csv(output / "matriz_iluminacao_v3.csv", index=False, encoding="utf-8-sig")
        audit.to_csv(output / "ocorrencias_piloto_v3.csv", index=False, encoding="utf-8-sig")
        segment_findings(audit).to_csv(output / "segmentos_v3.csv", index=False, encoding="utf-8-sig")
        entries = catalog()
        inventory = pd.DataFrame(entries["inventario"])
        inventory["url"] = inventory.fonte.map(lambda key: entries["fontes"][key][1])
        inventory["data_documento"] = inventory.fonte.map(lambda key: entries["fontes"][key][2])
        for column in ("potencia_w", "fluxo_lm", "fotometria", "energizacao"):
            if column not in inventory:
                inventory[column] = None
        inventory.to_csv(output / "inventario_v3.csv", index=False, encoding="utf-8-sig")
        fatal = audit.loc[audit.fase.eq("Plena Noite") & audit.mortos.gt(0)]
        fatal.to_csv(output / "fatais_noturnos_v3.csv", index=False, encoding="utf-8-sig")
        assert len(audit) == audit.id.nunique() == 98
        assert int(audit.universo_b.sum()) == 16 and not audit.universo_c.any()
        assert len(fatal) == fatal.mortos.sum() == 7
        assert set(fatal.loc[fatal.confianca_noticia.str.startswith("Alta"), "id"]) == {"673936", "686927"}
        assert set(fatal.loc[fatal.confianca_noticia.str.startswith("Candidata"), "id"]) == {"522842", "733538"}
        print("V3", len(audit), int(audit.universo_b.sum()), int(audit.universo_c.sum()), len(fatal), flush=True)
        if v32:
            from config import get_current_rss_mb
            from time import perf_counter
            from visibility_v32 import case_records, classify, pilot_scope, summary, evaluate, pilot_cost

            started, rss = perf_counter(), get_current_rss_mb()
            national = classify(data, causes)
            assert len(national) == 342626 and int(national.mortos.sum()) == 28668
            assert summary(national).ocorrencias.sum() == len(national)
            summary(national).to_csv(output / "mpmv_brasil.csv", index=False, encoding="utf-8-sig")
            print(f"MPMV nacional: {perf_counter()-started:.2f} s, RSS {rss:.1f} -> {get_current_rss_mb():.1f} MiB", flush=True)
            del national
            geo = territorial_audit(data)
            vila = data.loc[geo.index[geo.vila_elegivel]]
            local = classify(vila, causes)
            assert len(local) == 126 and tuple(local[["mortos","feridos_graves","feridos_leves"]].sum()) == (16, 34, 97)
            summary(local).to_csv(output / "mpmv_vila_velha.csv", index=False, encoding="utf-8-sig")
            cases = case_records(vila, causes)
            assert set(cases.id) == {"522842", "686927"} and cases.mortos.sum() == 2
            cases.to_csv(output / "casos_seringal.csv", index=False, encoding="utf-8-sig")
            items = []
            for length in (200, 500, 1000, 2000):
                sample, begin, end = pilot_scope(vila, length)
                costs = pilot_cost(length, "Postes solares novos")
                scope = classify(sample, causes)
                selected, legacy, flows, _ = evaluate(scope, sample, causes, {}, costs=costs, assumptions=None, years=5)
                items.append(dict(extensao_m=length, km_inicio=begin, km_fim=end, acidentes=len(scope),
                                  obitos=int(scope.mortos.sum()), mpmv_acidentes=len(selected),
                                  mpmv_obitos=int(selected.mortos.sum()), legado_obitos=int(legacy.mortos.sum()),
                                  vpl_35=flows[-1]["npv"], **costs))
            pd.DataFrame(items).to_csv(output / "extensoes_seringal.csv", index=False, encoding="utf-8-sig")
            from territorial_case import local_ranking, simulate_selected_segments
            from solar_v2 import SocialAssumptions
            from solar_v31 import MODULAR
            from visibility_v32 import finance_inputs, segment_filter
            top = local_ranking(vila).head(5)
            assumptions = SocialAssumptions()
            finance = simulate_selected_segments(vila, top, MODULAR, spacing_m=35, assumptions=assumptions,
                                                  causes=causes, years_observed=5)
            costs, _ = finance_inputs(finance)
            target = segment_filter(local, top)
            selected, legacy, modeled, _ = evaluate(target, vila.loc[vila.id.isin(target.index)], causes, {},
                                                    costs=costs, assumptions=assumptions, years=5)
            comparison = pd.DataFrame([
                dict(modelo="Legado V3.1 · somente VEV", ocorrencias=len(legacy), obitos=int(legacy.mortos.sum()),
                     beneficio_anual=finance["counterfactual"][3]["annual_benefit"],
                     vpl=finance["counterfactual"][3]["npv"], **costs),
                dict(modelo="V3.2 · A+B+C+D e modo A", ocorrencias=len(selected), obitos=int(selected.mortos.sum()),
                     beneficio_anual=modeled[3]["annual_benefit"], vpl=modeled[3]["npv"], **costs),
            ])
            comparison.to_csv(output / "comparativo_vila_velha_35.csv", index=False, encoding="utf-8-sig")
            legacy_b = audit.loc[audit.universo_b]
            print(f"V3 B: {len(legacy_b)} ocorrências, {int(legacy_b.mortos.sum())} óbitos; todos fatais noturnos: {len(fatal)}", flush=True)
    if v31:
        from solar_v31 import MODULAR, modular_cost, modular_design, product_records

        app.radio(key="active_dashboard_module").set_value("Protótipo 3D").run()
        assert not app.exception, [item.message for item in app.exception]
        app.selectbox(key="solar_budget_choice").set_value(MODULAR).run()
        app.button(key="apply_solar_budget").click().run()
        assert not app.exception and app.session_state["active_v2_params"]["scenario"] == MODULAR
        app.radio(key="active_dashboard_module").set_value("Estudos Territoriais").run()
        assert app.selectbox(key="territory_scenario").value == MODULAR
        if v32:
            app.checkbox(key="territory_v32_finance_open").set_value(True).run()
            assert not app.exception, [item.message for item in app.exception]
            app.selectbox(key="territory_v32_finance_pilot").set_value(500).run()
            assert not app.exception and app.session_state["visibility_settings_v32"]["pilot_length"] == 500
            app.checkbox(key="territory_v32_finance_open").set_value(False).run()
        scenario, energy = modular_design()
        cost = modular_cost(scenario, energy, 2000)
        pd.DataFrame(cost["components"]).to_csv(output / "memoria_modular_v31.csv", index=False, encoding="utf-8-sig")
        pd.DataFrame(product_records()).to_csv(output / "produtos_v31.csv", index=False, encoding="utf-8-sig")

    def save(button, state, index, filename, expected):
        app.button(key=button).click().run()
        assert not app.exception, [item.message for item in app.exception]
        raw = app.session_state[state][index]
        document = PdfReader(BytesIO(raw))
        content = " ".join(" ".join(page.extract_text().split()) for page in document.pages)
        if v3:
            version = "v321" if v321 else "v32" if v32 else "v31" if v31 else "v3"
            filename = filename.replace("_v2_", f"_{version}_")
            assert "Auditoria Histórica da Infraestrutura de Iluminação" in content
            assert "O VPL social fundamentado não é estimável" in content
            assert "Matriz histórica de iluminação por trecho e ano" in content
            assert "Ocorrências candidatas à investigação (B)" in content
            assert "Simulação hipotética V2, anterior à auditoria histórica V3" in content
            assert "98 ocorrências (A no piloto), 16 candidatas (B), 0 elegíveis" in content
            assert all(f"PRF {case_id}" in content for case_id in candidates.id)
            assert content.index("Ocorrências candidatas à investigação (B)") < content.casefold().index(
                "11. conclusões" if state == "generated_pdf" else "13. conclusão" if state == "territory_generated"
                else "13. conclusões")
        for token in expected:
            assert token in content, (filename, token)
        if v31:
            for token in ("V3.1 — Modular econômico exploratório", "5.120 Wh", "585 Wp", "3,61",
                          "23.411,69", "NÃO VALIDADO PARA APLICAÇÃO RODOVIÁRIA"):
                assert token in content, (filename, token)
        if v32:
            assert "Matriz de Potencial de Mitigação por Visibilidade" in content
            assert "A investigação territorial orienta a priorização" in content
            if state.startswith("territory"):
                assert "Piloto de 500 m" in content and "Legado V3.1 no mesmo conjunto" in content
            if state == "generated_pdf":
                print(f"Pico RSS PDF nacional: {app.session_state['peak_pdf_rss_mib']:.1f} MiB", flush=True)
                print(f"RSS por etapa: {dict(app.session_state['peak_pdf_stages_mib'])}", flush=True)
        if v321:
            assert content.index("Matriz de Potencial de Mitigação por Visibilidade") < content.index("Memória de valoração do cenário")
            assert content.index("Memória de valoração do cenário") < content.casefold().index("evolução histórica")
            assert "7.706,59" in content and "Benefício anual = valor atualizado" in content
            if state.startswith("territory"):
                assert "janela de 200 m é candidata econômica" in content and "Registros PRF com Iluminação deficiente: 522842, 686927" in content
            else:
                assert "classe A (Iluminação deficiente) reúne 5.470 ocorrências e 1.375 óbitos" in content
        if state == "territory_extension_generated":
            assert "15. Evidências da atividade extensionista" in content
            assert content.count("Pendente de comprovação") == 10
            assert "Link do dashboard Streamlit: Pendente de comprovação" in content
        if state.startswith("territory"):
            assert "fatalidade selecionada pela triagem exploratória de fatores PRF" in content
        assert "5.787.720,00" not in content
        assert "Cenário C — Comercial Histórico" in content
        assert "Cenário V2 — Pré-dimensionamento Reforçado" in content
        assert "composição paramétrica hipotética" in content
        assert "disponibilidade sob consulta" in content
        links = [ann.get_object().get("/A") for page in document.pages
                 for ann in page.get("/Annots", [])]
        assert any(action and "neosolar.com.br" in str(action.get("/URI", "")) for action in links)
        if v3:
            urls = {str(action.get("/URI", "")) for action in links if action}
            assert set(candidates.loc[candidates.noticia_url.ne(""), "noticia_url"]) <= urls
        (output / filename).write_bytes(raw)
        print(filename, len(document.pages), flush=True)

    common = ["4.500 Wh", "500 Wp", "7.114.056,71", "35", "80 W",
              "28.288,85", "39.744,00", "340 Wp", "1.144 Wh"]
    territory = [*common, "126 ocorrências", "290 postes", "191", "Conservador", "Intermediário",
                 "497.983,97"] + (["6.789.390,10"] if v31 else ["11.525.760,00", "-11.141.378,38", "126,48%",
                 "fisicamente inviável por exceder 100%",
                 "não existe percentual viável de redução de fatalidades capaz de produzir VPL social positivo"])
    save("territory_pdf", "territory_generated", 1, "relatorio_territorial_vila_velha_v2_final.pdf", territory)
    save("territory_extension_pdf", "territory_extension_generated", 2,
         "relatorio_extensionista_vila_velha_v2_final.pdf",
         territory)
    app.radio(key="active_dashboard_module").set_value("Relatório PDF").run()
    save("generate_lazy_pdf", "generated_pdf", 0, "relatorio_cientifico_nacional_v2_final.pdf",
         common + ["342.626 ocorrências", "28.668 óbitos"] + ([] if v31 else ["R$ 10.457.663,36"]))
    if v31:
        app.radio(key="active_dashboard_module").set_value("Trechos e finanças").run()
        assert not app.exception, [item.message for item in app.exception]
        assert app.session_state["trechos_full_cache"][2]["cenario_id"] == MODULAR


if __name__ == "__main__":
    main()
