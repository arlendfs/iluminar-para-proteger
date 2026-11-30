"""Interface sob demanda da auditoria de iluminação V3."""
from html import escape
from urllib.parse import urlsplit

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from shapely.geometry import shape
from shapely.ops import linemerge, substring
from streamlit_folium import folium_static

from historical_lighting import (
    B_CRITERIA, PRIORITY, UNKNOWN, V3_VPL, candidate_cases, catalog,
    infrastructure_matrix, numeric, pilot_audit, segment_findings,
)
from territorial_road_audit import road_geojson


def _map(events, inventory):
    points = events.assign(latitude=numeric(events.latitude), longitude=numeric(events.longitude))
    points = points.loc[points.latitude.between(-34, 5.5) & points.longitude.between(-74, -32)]
    if points.empty:
        return
    view = folium.Map([points.latitude.median(), points.longitude.median()], zoom_start=11)
    for feature in road_geojson()["features"]:
        props = feature["properties"]
        start, end = float(props["vl_km_inic"]), float(props["vl_km_fina"])
        if end <= start:
            continue
        geom = shape(feature["geometry"])
        if geom.geom_type == "MultiLineString":
            geom = linemerge(geom)
        if geom.geom_type != "LineString":
            continue
        for br, lo, hi in PRIORITY:
            left, right = max(start, lo), min(end, hi)
            if int(props["vl_br"]) == br and right > left and events.br.eq(br).any():
                part = substring(geom, (left-start)/(end-start), (right-start)/(end-start), normalized=True)
                folium.GeoJson(part.__geo_interface__, tooltip=f"BR-{br} · km {lo}–{hi} (SNV esquemático)",
                               style_function=lambda _: {"color": "#64748b", "weight": 3}).add_to(view)
    for row in points.itertuples():
        folium.CircleMarker([row.latitude, row.longitude], radius=4, color="#1d4ed8",
                            tooltip=f"PRF {escape(str(row.id))} · BR-{int(row.br)} km {row.km:g}").add_to(view)
    # Only a cartographic proxy for the documented km, not surveyed coordinates.
    for _, row in inventory.dropna(subset=["km_inicio"]).drop_duplicates(["br", "km_inicio"]).iterrows():
        for feature in road_geojson()["features"]:
            props = feature["properties"]
            start, end = float(props["vl_km_inic"]), float(props["vl_km_fina"])
            if int(props["vl_br"]) != row.br or not start <= row.km_inicio <= end or end <= start:
                continue
            geom = shape(feature["geometry"])
            if geom.geom_type == "MultiLineString":
                geom = linemerge(geom)
            if geom.geom_type != "LineString":
                continue
            point = geom.interpolate((row.km_inicio - start) / (end - start), normalized=True)
            folium.CircleMarker([point.y, point.x], radius=7, color="#047857", fill=True,
                                tooltip=f"Documento: km {row.km_inicio:g} · posição aproximada via SNV 202507A").add_to(view)
            break
    folium_static(view, height=425)
    st.caption("Azul: PRF. Verde: posição interpolada do km publicado, sem validação de localização física da luminária. BR-447 sem km no anúncio fica fora do mapa.")


def _csv(frame):
    # Justificativas importadas no Excel não devem ser interpretadas como fórmulas.
    frame = frame.copy()
    for name in frame.select_dtypes(include=["object", "string"]).columns:
        frame[name] = frame[name].map(lambda v: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v)
    return frame.to_csv(index=False).encode("utf-8-sig")


def render_historical_lighting(data, causes, snv):
    st.subheader("Infraestrutura e Visibilidade Histórica")
    st.caption("Piloto BR-101 km 310–316 e BR-447 km 12–16. Inventário pontual, fatos observados e hipóteses são exibidos separadamente.")
    if not st.checkbox("Abrir auditoria documental V3", key="show_historical_lighting"):
        return
    entries = catalog()
    inventory = pd.DataFrame(entries["inventario"])
    inventory["documento"] = inventory["fonte"].map(lambda key: entries["fontes"][key][0])
    inventory["data_documento"] = inventory["fonte"].map(lambda key: entries["fontes"][key][2])
    inventory["url"] = inventory["fonte"].map(lambda key: entries["fontes"][key][1])
    for column in ("potencia_w", "fluxo_lm", "fotometria", "energizacao"):
        if column not in inventory:
            inventory[column] = None
    st.markdown("**Fatos documentados**")
    st.dataframe(inventory, hide_index=True)
    st.download_button("Baixar inventário V3", _csv(inventory), "inventario_iluminacao_v3.csv", "text/csv")
    matrix = infrastructure_matrix().drop(columns=["codigos_fontes"])
    with st.expander("Matriz histórica de iluminação por trecho e ano"):
        st.caption("Matriz documental fixa do piloto de Vila Velha, 2021–2025. Campos vazios indicam dados não documentados.")
        st.dataframe(matrix, hide_index=True)
        st.download_button("Baixar matriz histórica V3", _csv(matrix), "matriz_iluminacao_v3.csv", "text/csv")
    with st.expander("Documentos consultados e lacunas"):
        for name, url, date, note in entries["fontes"].values():
            st.markdown(f"[{name}]({url}) · {date} · {note}")
    audit = pilot_audit(data, causes, snv)
    st.dataframe(segment_findings(audit), hide_index=True)
    if audit.empty:
        st.info("Nenhuma ocorrência do corredor piloto neste recorte.")
        return
    st.markdown("**Triagem de ocorrências e hipóteses**")
    st.write(f"A: {data['id'].nunique()} ocorrências PRF no recorte, {len(audit)} no piloto. "
             f"B: {audit.universo_b.sum()} candidatas no piloto. C: {audit.universo_c.sum()} elegíveis a um contrafactual específico. "
             f"Infraestrutura inconclusiva: {audit.infraestrutura.eq(UNKNOWN).sum()}/{len(audit)} no piloto. "
             f"Sobreposição espacial no inventário: {audit.fontes_infraestrutura.ne('').sum()}/{len(audit)}.")
    st.info(V3_VPL)
    st.caption(B_CRITERIA + " A fase do dia indica luz ambiente natural. Chuva e neblina podem afetar dispersão e ofuscamento.")
    years = sorted(audit.data.str[:4].unique())
    a, b, c = st.columns(3)
    year = a.multiselect("Ano V3", years, default=years)
    roads = sorted(audit.br.unique())
    road = b.multiselect("BR V3", roads, default=roads)
    classes = sorted(audit.infraestrutura.unique())
    status = c.multiselect("Iluminação V3", classes, default=classes)
    km_min, km_max = float(audit.km.min()), float(audit.km.max())
    km = st.slider("Intervalo km V3", km_min, km_max, (km_min, km_max)) if km_min < km_max else (km_min, km_max)
    only_evidence = st.checkbox("Apenas ocorrências com notícia, fator específico PRF ou ficha compatível")
    view = audit.loc[audit.data.str[:4].isin(year) & audit.br.isin(road) & audit.infraestrutura.isin(status) & audit.km.between(*km)]
    if only_evidence:
        view = view.loc[view.fonte_noticia.ne("") | view.nota_relacao.ne("") | view.fontes_infraestrutura.ne("")]
    st.dataframe(view, hide_index=True)
    st.download_button("Baixar auditoria V3", _csv(view), "ocorrencias_auditoria_v3.csv", "text/csv")
    with st.expander("Ocorrências candidatas à investigação (B)"):
        candidates = candidate_cases(view)
        st.caption(f"{len(candidates)} candidatas nos filtros V3 ativos. Os fatores usam a nomenclatura original da PRF.")
        st.dataframe(candidates, hide_index=True, column_config={"noticia_url": st.column_config.LinkColumn("URL da notícia")})
        st.download_button("Baixar candidatas B", _csv(candidates), "candidatas_b_v3.csv", "text/csv")
    if not view.empty:
        _map(view, inventory)
        timeline = pd.concat([
            view.assign(grupo="Ocorrência PRF", marcador=view["id"])[["data", "grupo", "marcador"]],
            inventory.assign(data=inventory.data_documento, grupo="Documento de infraestrutura", marcador=inventory.tipo)[["data", "grupo", "marcador"]],
        ])
        timeline["data"] = pd.to_datetime(timeline.data, errors="coerce")
        st.plotly_chart(px.scatter(timeline, x="data", y="grupo", color="grupo", hover_name="marcador",
                                   title="Datas PRF e datas dos documentos"), width="stretch")
    fatal = view.loc[view.fase.eq("Plena Noite") & view.mortos.gt(0)]
    if not fatal.empty:
        chosen = st.selectbox("Ocorrência fatal em plena noite", fatal["id"])
        case = fatal.loc[fatal.id.eq(chosen)].iloc[0]
        st.dataframe(fatal.loc[fatal.id.eq(chosen)], hide_index=True)
        if case.fonte_noticia:
            name, url, _, note = entries["fontes"][case.fonte_noticia]
            st.markdown(f"[{name}]({url}) · {case.confianca_noticia} · {note}")
        else:
            st.caption("Sem notícia validada para este ID no catálogo.")
    with st.expander("Registrar evidência manual"):
        st.caption("Anotação desta sessão, exportável. A classificação e os cálculos exigem revisão técnica independente.")
        with st.form("historical_lighting_note"):
            event_id = st.selectbox("ID PRF", audit.id)
            url = st.text_input("URL da fonte")
            reason = st.text_area("Justificativa e fato observado")
            if st.form_submit_button("Registrar anotação"):
                try:
                    parts = urlsplit(url.strip())
                    valid_url = parts.scheme in ("http", "https") and bool(parts.hostname)
                except ValueError:
                    valid_url = False
                if valid_url and reason.strip():
                    entries = st.session_state.setdefault("historical_lighting_notes", [])
                    entries.append({"id": event_id, "fonte": url.strip(), "justificativa": reason.strip(),
                                    "situacao": "Anotação não revisada"})
                else:
                    st.error("Informe uma URL HTTP/HTTPS e a justificativa.")
        notes = pd.DataFrame(st.session_state.get("historical_lighting_notes", []))
        if not notes.empty:
            st.dataframe(notes, hide_index=True)
            st.download_button("Baixar anotações V3", _csv(notes), "anotacoes_v3.csv", "text/csv")
