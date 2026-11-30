"""Streamlit views for the shared V3.2 models."""
from weakref import ref

import pandas as pd
import streamlit as st

from ptbr_text import number_ptbr
from visibility_rules_v32 import CLASSES, DEFAULT_UNIVERSE, UNIVERSES
from visibility_v32 import (BENEFITS, ECONOMIC_METHODS, INTERVENTIONS, METHOD, NARRATIVE,
                             OUTCOME_NAMES, OUTCOMES, PILOT_LENGTHS, case_records, catalog,
                             classify, evaluate, evidence_for, finance_inputs, pilot_cost,
                             pilot_scope, ranking, segment_filter, summary, years_in)

STATE = "visibility_settings_v32"
PHASES = ("Plena Noite", "Amanhecer", "Anoitecer", "Pleno dia")
PROFILE_COLUMNS = ("condicao_metereologica", "tipo_acidente", "uf", "municipio")


def settings():
    return dict(st.session_state.get(STATE, {}))


def _statistics(data, causes, key, scope):
    cache_key = f"{key}_v32_aggregates"
    cached = st.session_state.get(cache_key)
    if cached and ((scope is not None and cached[0] == scope)
                   or (cached[1]() is data and cached[2]() is causes)):
        return cached[3]
    classified = classify(data, causes)
    split = classified.groupby(["fase_dia_oficial", "classe"], observed=True).size().unstack(fill_value=0)
    split["Denominador"] = split.sum(axis=1)
    profiles = {column: classified.groupby([column, "classe"], observed=True).size().unstack(fill_value=0)
                for column in PROFILE_COLUMNS}
    result = (summary(classified), split, classified.groupby("fase_dia_oficial", observed=True)[list(OUTCOMES)].sum(),
              profiles, int(classified.sinal_A.sum()), int(classified.sinal_D.sum()), ranking(classified).head(100).copy())
    st.session_state[cache_key] = (scope, ref(data), ref(causes) if causes is not None else lambda: None, result)
    return result


def _download(frame, name, *, index=False):
    st.download_button(f"Baixar {name} em CSV", frame.to_csv(index=index).encode("utf-8-sig"),
                       f"{name.replace(' ', '_')}_v32.csv", "text/csv")


def _evidence(data, municipality, window=None):
    records = evidence_for(data, municipality=municipality, km_range=window)
    if not records:
        st.caption("Sem investigação documental complementar cadastrada neste recorte.")
        return
    st.dataframe(pd.DataFrame(records), hide_index=True,
                 column_config={"url": st.column_config.LinkColumn("Fonte")})


def _economics_controls(active, key):
    universes, modes = list(UNIVERSES), list(ECONOMIC_METHODS)
    universe = st.selectbox("Universo econômico V3.2", universes,
                            index=universes.index(active.get("universe", DEFAULT_UNIVERSE)), key=f"{key}_universe")
    mode = st.radio("Valoração", modes, index=modes.index(active.get("mode", modes[0])), key=f"{key}_valuation")
    custom = active.get("custom", "ABCD")
    if universe == "Seleção personalizada":
        custom = "".join(st.multiselect("Classes principais", list(CLASSES), default=list(custom), key=f"{key}_classes"))
    phases = active.get("phases", ("Plena Noite",))
    if not universe.startswith(("Legado", "Noturno integral")):
        phases = tuple(st.multiselect("Fases incluídas na simulação", PHASES, default=list(phases), key=f"{key}_phases"))
    rates = active.get("rates")
    if st.checkbox("Editar reduções independentes por desfecho", value=rates is not None, key=f"{key}_rates"):
        old = rates or {}
        fields = OUTCOMES if mode.startswith("A") else OUTCOMES[3:]
        rates = {field: st.number_input(f"{OUTCOME_NAMES[field]} (%)", 0., 100., float(old.get(field, .20)*100),
                                       step=1., key=f"{key}_{field}") / 100 for field in fields}
    else:
        rates = None
    return active | dict(universe=universe, mode=mode, custom=custom, phases=phases, rates=rates)


def _projection_view(annotated, data, causes, active, costs, assumptions, years):
    selected, legacy, rows, mode = evaluate(annotated, data, causes, active, costs=costs, assumptions=assumptions, years=years)
    st.caption(ECONOMIC_METHODS[mode])
    st.write(f"Legado V3.1 no mesmo recorte: {len(legacy)} ocorrências e {int(legacy.mortos.sum())} óbitos. "
             f"Universo ativo: {len(selected)} ocorrências e {int(selected.mortos.sum())} óbitos. Anos observados: {years}.")
    if not rows:
        st.caption("Simulação monetária aguarda os custos de intervenção e um período observado.")
        return
    data_rows = []
    by_outcome = []
    for row in rows:
        data_rows.append({"Hipótese": row["name"], "Benefício anual": row["annual_benefit"],
                          "Benefício acumulado": row["cumulative_benefit"], "VP benefício": row["discounted_benefit"],
                          "VP custos": row["discounted_costs"], "VPL social": row["npv"], "B/C": row["benefit_cost"],
                          "Ano de equilíbrio descontado": row["discounted_payback_years"],
                          "Redução uniforme mínima (%)": None if row["break_even_effect"] is None else row["break_even_effect"]*100})
        by_outcome.append({"Hipótese": row["name"], **{OUTCOME_NAMES[key]: value for key, value in row["by_outcome"].items()}})
    table = pd.DataFrame(data_rows).round(2)
    st.dataframe(table, hide_index=True)
    st.dataframe(pd.DataFrame(by_outcome).round(2), hide_index=True)
    st.caption(f"CAPEX R$ {number_ptbr(costs['capex'], 2)}. OPEX anual R$ {number_ptbr(costs['opex'], 2)}. "
               f"Reposições R$ {number_ptbr(costs['replacement'], 2)} por evento futuro. "
               "A projeção usa hipóteses explícitas e o VPL fundamentado da auditoria V3 permanece não estimável.")
    return table


def _pilot(data, causes, active, assumptions, municipality, key, finance, observed_years):
    st.markdown("**Projeto-piloto Seringal · BR-101 km 311,95**")
    st.caption("Janela de triagem longitudinal por km PRF, com limite superior exclusivo. "
               "Pista, sentidos e área fotométrica exigem validação de campo.")
    options = [*PILOT_LENGTHS, "Personalizada"]
    current = active.get("pilot_length", 200)
    choice = st.selectbox("Extensão do piloto (m)", options, index=options.index(current) if current in options else 4,
                          key=f"{key}_pilot")
    length = st.number_input("Extensão personalizada (m)", 1, 10000, value=int(current), key=f"{key}_meters") if choice == "Personalizada" else choice
    data_local, start, end = pilot_scope(data, length)
    st.write(f"Km {number_ptbr(start, 3)} a {number_ptbr(end, 3)}: {data_local.id.nunique()} ocorrências únicas.")
    interventions = list(INTERVENTIONS)
    intervention = st.selectbox("Intervenção sob hipótese", interventions,
                                index=interventions.index(active.get("pilot_intervention", interventions[0])),
                                key=f"{key}_intervention")
    intervention_key = f"{key}_action_{interventions.index(intervention)}"
    st.caption(INTERVENTIONS[intervention])
    prior_costs = dict(active.get("pilot_costs_by_action", {}))
    previous = prior_costs.get(intervention, {})
    custom = st.checkbox("Informar custos próprios desta alternativa", value=bool(previous), key=f"{intervention_key}_costs")
    amount = {}
    if custom:
        amount = {name: st.number_input(label, min_value=0., value=float(previous.get(name, 0)), step=100.,
                                        key=f"{intervention_key}_{name}")
                  for name, label in (("fixed", "Custo fixo (R$)"), ("variable", "Variável (R$/poste solar ou R$/km nas demais)"),
                                      ("opex", "OPEX anual total (R$)"), ("replacement", "Reposição total por evento (R$)"))}
    prior_costs[intervention] = amount
    prior_rates = dict(active.get("pilot_rates_by_action", {}))
    rates = None
    if st.checkbox("Hipóteses próprias por desfecho para esta alternativa",
                   value=intervention in prior_rates, key=f"{intervention_key}_rates"):
        previous_rates = prior_rates.get(intervention, active.get("rates") or {})
        fields = OUTCOMES if active.get("mode", next(iter(ECONOMIC_METHODS))).startswith("A") else OUTCOMES[3:]
        rates = {field: st.number_input(f"Piloto · {OUTCOME_NAMES[field]} (%)", 0., 100.,
                                       float(previous_rates.get(field, .20) * 100), step=1.,
                                       key=f"{intervention_key}_{field}") / 100 for field in fields}
        prior_rates[intervention] = previous_rates | rates
    else:
        prior_rates.pop(intervention, None)
    cost = pilot_cost(length, intervention, finance=finance, **amount)
    if cost:
        st.caption(f"Fixo R$ {number_ptbr(cost['fixed'], 2)} · Variável R$ {number_ptbr(cost['variable_total'], 2)}.")
    annotated = classify(data_local, causes, include_factors=True)
    st.dataframe(annotated[["km", "fase_dia_oficial", "classe", "mortos", "feridos_graves", "feridos_leves", "fatores_prf"]])
    _projection_view(annotated, data_local, causes, active | {"rates": rates or active.get("rates")},
                     cost, assumptions, observed_years)
    with st.expander("Fontes e casos dentro da janela"):
        _evidence(data_local, municipality, (start, end))
        cases = case_records(data_local, causes)
        if not cases.empty:
            st.dataframe(cases, hide_index=True)
    return active | dict(pilot_length=length, pilot_intervention=intervention, pilot_costs=amount,
                         pilot_costs_by_action=prior_costs, pilot_rates_by_action=prior_rates)


def render(data, causes, *, key, municipality=None, finance=None, segments=None, finance_view=False,
           observed_years=None, statistics_scope=None):
    with st.expander("V3.2 · Potencial de mitigação por visibilidade"):
        st.caption("Metodologia exploratória MPMV. O ranking e as estatísticas anteriores permanecem disponíveis.")
        if not st.checkbox("Abrir análise V3.2", key=f"{key}_open"):
            return
        st.write(METHOD)
        active = settings()
        if finance_view:
            years = years_in(data) if observed_years is None else observed_years
            active = _economics_controls(active, key)
            scoped = segment_filter(data, segments)
            costs, assumptions = finance_inputs(finance)
            table = _projection_view(classify(scoped, causes), scoped, causes, active, costs, assumptions, years)
            if table is not None:
                _download(table, "simulação MPMV")
            if municipality == "Vila Velha" and not data.empty:
                active = _pilot(data, causes, active, assumptions, municipality, key, finance, years)
            st.session_state[STATE] = active
        else:
            result, split, by_outcome, profiles, direct, concurrent, ranked = _statistics(data, causes, key, statistics_scope)
            st.dataframe(result, hide_index=True)
            _download(result, "classes MPMV")
            st.dataframe(split)
            st.dataframe(by_outcome, column_config=OUTCOME_NAMES)
            with st.expander("Perfil, causas e ranking MPMV"):
                group = st.selectbox("Distribuir por", PROFILE_COLUMNS, key=f"{key}_dist")
                st.dataframe(profiles[group])
                st.caption(f"Iluminação deficiente literal: {direct}. "
                           f"Ocorrências com mecanismo e fator concorrente: {concurrent}.")
                st.dataframe(ranked, hide_index=True)
                st.caption("Ranking noturno por óbitos e frequência de ocorrências em classes A–D, em janelas de 2 km. "
                           "Contagens descritivas, sem denominador de exposição ao tráfego.")
                if st.checkbox("Preparar exportação de ocorrências e fatores originais", key=f"{key}_raw"):
                    _download(classify(data, causes, include_factors=True), "ocorrências MPMV", index=True)
        if municipality:
            _evidence(data, municipality)
        with st.expander("Literatura e benefícios complementares"):
            for ref in catalog()["references"]:
                st.markdown(f"[{ref['title']}]({ref['url']}) · {ref['year']}. {ref['scope']} {ref['result']} {ref['limit']}")
            st.write(BENEFITS)
            st.write(NARRATIVE)
