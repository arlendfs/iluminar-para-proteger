"""Comparação do protótipo solar com orçamento e premissas por sessão."""
import pandas as pd
import streamlit as st

from ptbr_text import number_ptbr
from solar_v2 import PRIMARY_V2, solar_balance
from solar_v31 import (CHECK_DATE, COMPATIBILITY, KITS, MODULAR, MODULAR_LABEL, PANEL_DATASHEET, PRODUCTS,
                      PROFILES, ROAD_STATUS, SINAPI_OCT_2026, TELEMETRY, WATTS, electrical_screen, equipment_design,
                      maintenance_unit, product_records, telemetry_alerts)


def modular_controls(container, params, prefix):
    row = container.columns(4)
    watts = row[0].selectbox("Potência por luminária (W)", WATTS,
                            index=WATTS.index(params.get("modular_w", 80)), key=f"{prefix}_ws")
    profiles = list(PROFILES)
    profile = row[1].selectbox("Perfil noturno modular", profiles,
                               index=profiles.index(params.get("modular_profile", profiles[1])), key=f"{prefix}_profile")
    ac = row[2].checkbox("Luminária CA (simular inversor)", params.get("modular_ac", False), key=f"{prefix}_ac")
    fee = row[3].number_input("Comunicação e plataforma (R$/poste/ano)",
                              min_value=0., value=float(params.get("modular_remote_annual", 0)),
                              key=f"{prefix}_fee", help="0 deixa OPEX remoto fora da estimativa. Informe hipótese explícita.")
    return {"modular_w": watts, "modular_profile": profile, "modular_ac": ac, "modular_remote_annual": fee}


def render_solar_budget(params):
    st.subheader("Orçamento Inteligente — Comparação de Kits Solares")
    st.caption("Use as alternativas de engenharia em Trechos e Finanças. As ofertas comerciais têm escopo de fornecimento próprio.")
    options = [PRIMARY_V2, MODULAR, *KITS]
    labels = {PRIMARY_V2: "V2 reforçada — 80 W", MODULAR: MODULAR_LABEL,
              **{key: PRODUCTS[key].name for key in KITS}}
    active = params.get("scenario", PRIMARY_V2)
    selected = st.selectbox("Kit para comparar", options, index=options.index(active) if active in options else 0,
                            format_func=labels.get, key="solar_budget_choice")
    modular = modular_controls(st, params, "prototype_modular")
    common = dict(length_m=params.get("length", 2.) * 1000, hsp=params.get("hsp", 4.5),
                  spacing=params.get("spacing", 35.), height=params.get("height", 8.),
                  luminaires=params.get("luminaires_per_pole", 1),
                  rows=2 if params.get("pole_layout") == "bilateral" else 1)
    _, _, standard = equipment_design(PRIMARY_V2, **common)
    count = st.number_input("Quantidade de postes para o CAPEX comparativo", 1, value=standard["posts"], step=1)
    if selected in KITS:
        product = PRODUCTS[selected]
        if product.price is not None:
            st.metric("Preço anunciado por kit", f"R$ {number_ptbr(product.price, 2)}")
            st.caption(f"Fornecimento anunciado para {count} unidades: R$ {number_ptbr(product.price * count, 2)}, "
                       "sem orçamento de implantação.")
        st.write(product.specs)
        if product.battery_wh is not None:
            st.caption(f"Capacidade nominal informada: {number_ptbr(product.battery_wh, 1)} Wh.")
        if selected == "solar_light":
            st.caption("A 150 W contínuos, 51,2 Wh durariam aproximadamente 20 minutos mesmo sem perdas. "
                       "Essa conta testa a alegação nominal e não mede a potência do produto.")
        if selected == "ztroon":
            reference = solar_balance(80, product.battery_wh, product.panel_wp)
            st.caption(f"Aplicando ao kit a carga de referência do projeto (816 Wh/dia): autonomia teórica BOL/EOL de "
                       f"{number_ptbr(reference['autonomy_bol_days'], 2)} / {number_ptbr(reference['autonomy_eol_days'], 2)} noites. "
                       "É uma comparação sob carga comum, sem ensaio do perfil comercial.")
        st.caption(f"Consulta {CHECK_DATE}. {product.availability}. {ROAD_STATUS}. "
                   "CAPEX instalado, autonomia EOL comparável e VPL dependem de dados técnicos e de instalação.")
        st.link_button("Abrir oferta comercial", product.url)
    else:
        scenario, energy, cost = equipment_design(selected, **common, options=modular)
        factor = params.get("cost_factor", 1.)
        a, b, c, d = st.columns(4)
        for column, label, number in (
            (a, "R$/poste", cost["unit"] * factor), (b, "CAPEX para a quantidade selecionada", count * cost["unit"] * factor),
            (c, "R$/km no trecho configurado", cost["cost_per_km"] * factor),
            (d, "Economia % frente à V2 80 W", 100 * (1 - cost["unit"] / standard["unit"])),
        ):
            column.metric(label, number_ptbr(number, 2))
        st.write(f"Carga de projeto: {scenario.led_w} W/poste. Consumo: {number_ptbr(energy['daily_wh'], 1)} Wh/dia. "
                 f"FV: {scenario.pv_wp} Wp. Bateria: {scenario.battery_wh} Wh. "
                 f"Autonomia sem sol BOL/EOL: {number_ptbr(energy['autonomy_bol_days'], 2)} / "
                 f"{number_ptbr(energy['autonomy_eol_days'], 2)} noites. "
                 f"Recuperação: {number_ptbr(energy['actual_recovery_days'], 2)} dias equivalentes de geração.")
        st.caption(f"Autonomia EOL ≥3: {'atende ao modelo' if energy['meets_autonomy_eol'] else 'abaixo da meta'}. "
                   f"Recuperação ≤3 dias: {'atende ao modelo' if energy['meets_recovery'] else 'fora da meta'}. "
                   f"{ROAD_STATUS}. Os resultados usam HSP hipotética e banco inicialmente carregado.")
        st.caption(f"Contingência por poste: R$ {number_ptbr(cost['contingency_unit'] * factor, 2)}. "
                   f"Manutenção anual por poste: R$ {number_ptbr(maintenance_unit(selected, modular) * factor, 2)}.")
        st.dataframe(pd.DataFrame(cost["components"]), hide_index=True,
                     column_config={"url": st.column_config.LinkColumn("Fonte")})
        if st.button("Aplicar cenário ao protótipo, Trechos e relatórios", key="apply_solar_budget"):
            st.session_state["active_v2_params"] = dict(params, scenario=selected, **modular)
            for field in ("scenario", "spacing", "hsp", "height", "luminaires", "pole_layout", "cost_factor"):
                st.session_state.pop(f"territory_{field}", None)
            st.rerun()
    with st.expander("Variantes modulares · 40 a 200 W"):
        rows = []
        for watts in WATTS:
            scenario, e, c = equipment_design(MODULAR, **common, options=modular | {"modular_w": watts})
            rows.append({"W por luminária": watts, "Wh/dia": e["daily_wh"], "Bateria mínima Wh": e["minimum_battery_wh"],
                         "Bateria escolhida Wh": scenario.battery_wh, "FV mínimo Wp": e["minimum_pv_wp"],
                         "FV escolhido Wp": scenario.pv_wp, "Noites EOL": e["autonomy_eol_days"],
                         "Recuperação dias": e["actual_recovery_days"], "R$/poste": c["unit"] * params.get("cost_factor", 1.)})
        st.dataframe(pd.DataFrame(rows).round(2), hide_index=True)
        st.caption("Dimerização é hipótese explícita de sensibilidade. A adoção depende de estudo luminotécnico e operacional.")
    with st.expander("Produtos verificados e compatibilidade"):
        records = pd.DataFrame(product_records()).rename(columns={
            "name": "Produto", "url": "URL", "price": "Preço anunciado R$", "advertised_w": "Potência anunciada W",
            "effective_w": "Potência efetiva medida W", "specs": "Ficha", "price_status": "Situação do preço",
            "road_status": "Status técnico", "availability": "Disponibilidade", "checked_at": "Consulta",
            "confirmed_quote": "Cotação confirmada R$", "battery_wh": "Bateria Wh", "panel_wp": "Painel Wp",
        })
        st.dataframe(records, hide_index=True, column_config={"URL": st.column_config.LinkColumn("Fornecedor")})
        st.caption(COMPATIBILITY)
        electrical = electrical_screen()
        st.caption(f"Triagem por módulo/MPPT: Voc a 0 °C de {number_ptbr(electrical['voc_cold_v'], 2)} V ante limite de 100 V; "
                   f"queda no circuito FV de {number_ptbr(electrical['pv_drop_pct'], 2)}% no exemplo com "
                   "10 m de trecho, cobre 4 mm² a 20 °C e 13,36 A. "
                   "Confirmar variante, Isc, ampacidade, condições térmicas e demais circuitos.")
        st.markdown(f"[Ficha DAH Solar em anexo público]({PANEL_DATASHEET})")
        st.markdown(f"[SINAPI/CAIXA · ES · outubro de 2026]({SINAPI_OCT_2026}) — sem desoneração: "
                    "eletricista 88264, R$ 41,98/h; auxiliar 88247, R$ 33,08/h; escavação 96523, R$ 129,36/m³; "
                    "concretagem 96558, R$ 916,16/m³. Poste reto flangeado de 8 m (105949) sem custo publicado. "
                    "Os preços aplicáveis ao CAPEX dependem dos quantitativos e da composição de projeto.")
    with st.expander("Telemetria e manutenção"):
        st.table(pd.DataFrame(TELEMETRY, columns=["Alerta", "Regra de monitoramento proposta"]))
        st.caption("Bluetooth do BMS e RS485 do MPPT são locais. Serviço remoto requer gateway NB-IoT, LTE-M ou LoRaWAN, "
                   "cobertura, plataforma e operação. Hardware é estimativa; conectividade e plataforma aguardam cotação.")
        demos = {
            "Funcionamento normal": {},
            "Luminária apagada": {"lamp_current_ok": False},
            "Baixa carga ou falha no BMS": {"soc_percent": 15, "bms_alarm": True},
            "Falha FV / MPPT": {"controller_alarm": True, "yield_ratio": .25},
            "Geração anormal": {"yield_ratio": .45},
            "Comunicação indisponível": {"heartbeat_ok": False},
            "Preventiva programada": {"maintenance_due": True},
        }
        demo = st.selectbox("Evento simulado de telemetria", list(demos))
        signals = dict(heartbeat_ok=True, lamp_command=True, lamp_current_ok=True, soc_percent=80,
                       bms_alarm=False, controller_alarm=False, irradiance_sufficient=True,
                       yield_ratio=1., maintenance_due=False)
        alerts = telemetry_alerts(**(signals | demos[demo]))
        st.write(" · ".join(alerts) if alerts else "Sem alerta na amostra simulada.")
        st.caption("Exemplo: SOC abaixo de 20% e geração abaixo de 60% da referência. Ajustar limites e persistência em campo.")
