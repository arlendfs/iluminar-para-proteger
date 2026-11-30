"""PDF do território ativo, sem apropriar evidências da comunidade extensionista."""

from __future__ import annotations

from html import escape
from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO
import re
import textwrap

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import pandas as pd
from shapely.geometry import box, shape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from territorial_case import indicators, municipal_audit_text
from territorial_science import mechanism_table, phase_severity, scientific_summary, economic_table, economic_caption, annual_phase_counts
from territorial_science import mortality_explanation
from ptbr_text import quantity
from territorial_road_audit import SOURCE as ROAD_SOURCE, road_geojson
from config import CENARIOS_ORCAMENTO, FINANCIAL_PARAMS
from solar_v2 import SOURCE_ZTL8, SOURCE_ZTL8_DATASHEET, ZTL8_CHECK_DATE, SOURCE_VEV, SOURCE_IPCA

REPORT_V2_LABEL = "Cenário V2 — Pré-dimensionamento Reforçado"
REPORT_C_LABEL = "Cenário C — Comercial Histórico"


def _n(value, digits=0):
    if value is None or pd.isna(value):
        return "Não estimável"
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def report_table(frame, style, widths):
    rows = [[Paragraph(escape(str(value)), style) for value in row]
            for row in [list(frame.columns), *frame.itertuples(index=False, name=None)]]
    table = Table(rows, colWidths=[value * cm for value in widths], repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return table


def economic_report_table(finance, style):
    columns = {"Redução": "%", "Óbitos evitados no período": "Óbitos evitados",
               "Benefício no período (R$)": "Benefício no período (R$)",
               "Equilíbrio descontado (anos)": "Equilíbrio (anos)"}
    compact = ParagraphStyle("EconomicCell", parent=style, fontSize=7, leading=9, splitLongWords=False)
    return report_table(economic_table(finance).rename(columns=columns), compact,
                        [2.25, 1.0, 1.85, 2.65, 2.55, 2.65, 1.05, 1.7])


def report_date():
    return datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y")


def break_even_note(finance):
    threshold = finance["counterfactual"][0]["break_even_effect"]
    if threshold is None or threshold <= 1:
        return ""
    return (
        f"A redução de {_n(100 * threshold, 2)}% para atingir VPL zero é matematicamente válida, "
        "porém fisicamente inviável por exceder 100%. Nas condições e premissas adotadas, não existe "
        "percentual viável de redução de fatalidades capaz de produzir VPL social positivo para os segmentos selecionados."
    )


def budget_memory(story, cost, factor, style):
    """One audit trail for the national, territorial and extension reports."""
    c = CENARIOS_ORCAMENTO["cenario_c"]
    historic_subtotal = c["custo_kit"] + c["custo_instalacao_fundacao"] + c["custo_telemetria"]
    historical = [
        ("Kit ZTL8-80: poste, LED, painel, bateria e MPPT", c["custo_kit"], "Preço especial anunciado no varejo"),
        ("Fundação e instalação", c["custo_instalacao_fundacao"], "Estimativa histórica não cotada"),
        ("Telemetria", c["custo_telemetria"], "Estimativa histórica não cotada"),
        ("Contingência de 15%", historic_subtotal * c["contingencia_pct"], "Estimativa histórica não cotada"),
        ("CAPEX unitário histórico", c["custo_unitario_total"], "Soma dos itens acima"),
    ]
    current = {row["componente"]: row["preco"] for row in cost["components"]}
    groups = [
        ("Poste, fundação e suportes", ("poste_robusto", "fundacao", "bracos_suportes")),
        ("Luminária e painel FV", ("luminaria", "painel_fv")),
        ("Bateria inicial LiFePO4", ("bateria_lifepo4",)),
        ("MPPT/BMS, proteção e telemetria", ("mppt_bms", "protecao_eletrica", "telemetria")),
        ("Transporte, instalação e sinalização", ("transporte", "instalacao", "sinalizacao_obra")),
        ("Engenharia", ("engenharia",)),
    ]
    v2 = [(name, sum(current[key] for key in keys) * factor, "Estimativa paramétrica não cotada")
          for name, keys in groups]
    v2 += [("Contingência V2", cost["contingency_unit"] * factor, "Estimativa paramétrica não cotada"),
           ("CAPEX unitário V2", cost["unit"] * factor, "Soma dos itens acima")]
    compact = ParagraphStyle("BudgetCell", parent=style, fontSize=7.4, leading=9, spaceAfter=0)
    for title, rows in ((REPORT_C_LABEL, historical), (REPORT_V2_LABEL, v2)):
        story.append(KeepTogether([
            Paragraph(f"<b>{title}</b>", style),
            report_table(pd.DataFrame([(item, _n(value, 2), basis) for item, value, basis in rows],
                                      columns=["Componente", "R$/poste", "Fonte ou premissa"]),
                         compact, [7.15, 2.5, 6.25]),
        ]))
    story.append(Paragraph(
        f'NEOSOLAR. <link href="{SOURCE_ZTL8}" color="#1769aa">Poste solar ZTROON ZTL8-80</link>. '
        f'Acesso em {ZTL8_CHECK_DATE}. Preço especial anunciado de R$ {_n(c["custo_kit"],2)} e '
        'disponibilidade sob consulta. Kit de 8 m e 80 W, painel de 340 Wp, bateria de 1.144 Wh e MPPT. '
        f'<link href="{SOURCE_ZTL8_DATASHEET}" color="#1769aa">Ficha comercial ZTROON</link>. '
        'Frete e eletrônica adicional sem valor separado comprovado no C histórico. '
        'A V2 é uma composição paramétrica hipotética, sem cotação como produto comercial.',
        style,
    ))
    maintenance = FINANCIAL_PARAMS["custo_manutencao_anual_por_poste"]
    replacement = FINANCIAL_PARAMS["custo_substituicao_bateria_un"]
    story.append(Paragraph(
        f"C histórico com a geometria territorial de 290 postes: CAPEX R$ {_n(c['custo_unitario_total'] * 290,2)}, "
        f"manutenção R$ {_n(maintenance * 290,2)}/ano e duas reposições a R$ {_n(replacement,2)}/poste "
        f"(R$ {_n(replacement * 290 * 2,2)} no total). É uma reconstituição histórica. "
        "Manutenção e trocas futuras são fluxos separados do CAPEX inicial.",
        style,
    ))


def equipment_budget_report(story, cost, factor, style, *, scenario_id, height, luminaires, hsp, options):
    """Mirror the dashboard assumptions and retain the historical A–E comparison."""
    from xml.sax.saxutils import escape, quoteattr
    from solar_v2 import PRIMARY_V2
    from solar_v31 import (CHECK_DATE, COMPATIBILITY, MODULAR, MODULAR_LABEL, PRODUCTS,
                          REFERENCE_BUDGET, ROAD_STATUS, SINAPI_LIGHT, SINAPI_OCT_2026, equipment_design)

    common = dict(length_m=cost["length_m"], spacing=cost["spacing_m"], rows=cost["rows"],
                  height=height, luminaires=luminaires, hsp=hsp)
    base, base_energy, base_cost = equipment_design(PRIMARY_V2, **common)
    modular, energy, modular_cost = equipment_design(MODULAR, **common, options=options)
    budget_memory(story, base_cost if scenario_id == MODULAR else cost, factor, style)
    rows = []
    for label, model, balance, estimate in ((REPORT_V2_LABEL, base, base_energy, base_cost),
                                            (MODULAR_LABEL, modular, energy, modular_cost)):
        rows.append((label, f"{model.led_w} W / {model.pv_wp} Wp / {_n(model.battery_wh)} Wh",
                     f"{_n(balance['autonomy_eol_days'], 2)} / {_n(balance['actual_recovery_days'], 2)}",
                     _n(estimate["unit"] * factor, 2)))
    cell = ParagraphStyle("ModularBudgetCell", parent=style, fontSize=8, leading=10, spaceAfter=0)
    story.append(KeepTogether([
        Paragraph("<b>Comparação de equipamentos V2 × V3.1</b>", style),
        report_table(pd.DataFrame(rows, columns=["Cenário", "LED / FV / bateria", "EOL / recuperação (dias)", "R$/poste"]),
                     cell, [5.1, 4.1, 3.6, 2.4]),
    ]))
    economics = 100 * (1 - modular_cost["unit"] / base_cost["unit"])
    story.append(Paragraph(escape(
        f"V3.1: consumo {_n(energy['daily_wh'], 1)} Wh/dia, autonomia BOL/EOL "
        f"{_n(energy['autonomy_bol_days'], 2)} / {_n(energy['autonomy_eol_days'], 2)} sem geração. "
        f"Perfil: {energy['profile']}. Comparação sob a mesma geometria: diferença de custo frente à V2 de {_n(economics, 2)}% "
        f"(valor positivo indica economia). Contingência R$ {_n(modular_cost['contingency_unit'] * factor, 2)} por poste. "
        f"V3.1 no trecho de {_n(modular_cost['length_m'] / 1000, 1)} km: {_n(modular_cost['posts'])} postes, "
        f"CAPEX R$ {_n(modular_cost['capex'] * factor, 2)} e R$ {_n(modular_cost['cost_per_km'] * factor, 2)}/km. "
        f"Referência fornecida de R$ {_n(REFERENCE_BUDGET, 2)} é estimativa inicial. {ROAD_STATUS}."
    ), style))
    data = [(row["descricao"], _n(row["preco"] * factor, 2), row["status_cotacao"]) for row in modular_cost["components"]]
    story.append(report_table(pd.DataFrame(data, columns=["Memória V3.1 por poste", "R$", "Situação do preço"]),
                              cell, [7.5, 2.35, 5.35]))
    links = " · ".join(f'<link href={quoteattr(item.url)} color="#1769aa">{escape(item.name)}</link>'
                       for item in PRODUCTS.values())
    story.append(Paragraph(f"Fontes consultadas em {CHECK_DATE}: {links} · "
                           f'<link href="{SINAPI_LIGHT}" color="#1769aa">Caderno SINAPI/CAIXA</link> · '
                           f'<link href="{SINAPI_OCT_2026}" color="#1769aa">Relatório mensal 10/2026</link>. '
                           "Preços anunciados sujeitos a disponibilidade e condições de compra. Valores civis são provisórios, "
                           "com quantitativos e preços SINAPI/ES a confirmar. BMS incluso na bateria. Hardware de telemetria é hipótese. "
                           "Bluetooth é local; telemetria remota depende de gateway, cobertura, plataforma e operação.", style))
    story.append(Paragraph(escape(COMPATIBILITY), style))


def economic_figure(finance):
    from matplotlib.figure import Figure
    import numpy as np

    assumptions = finance["assumptions"]
    fig = Figure(figsize=(7.5, 2.6), layout="constrained")
    benefits, trajectory = fig.subplots(1, 2)
    scenarios = finance["counterfactual"]
    palette = ["#64748B", "#0F766E", "#1D4ED8", "#7C3AED"]
    benefits.bar([f"{row['effect']:.0%}" for row in scenarios],
                 [row["annual_benefit"] / 1e6 for row in scenarios], color=palette)
    benefits.set(title="Benefício social anual", xlabel="Redução hipotética", ylabel="R$ milhões/ano")
    years = np.arange(assumptions.horizon + 1)
    for row, color in zip(scenarios, palette):
        balance = np.cumsum(np.asarray(row["flows"]) / (1 + assumptions.discount) ** years)
        trajectory.plot(years, balance / 1e6, color=color, label=f"{row['effect']:.0%}")
    trajectory.axhline(0, color="#334155", linestyle="--", linewidth=.8)
    trajectory.set(title="VPL acumulado e equilíbrio", xlabel="Ano da projeção", ylabel="R$ milhões")
    trajectory.legend(fontsize=7, ncols=2)
    edition = "V3.1" if finance.get("cenario_id") == "v31_modular" else "V2"
    fig.suptitle(f"Simulação {edition} · {finance['years_observed']} anos de PRF · horizonte {assumptions.horizon} anos",
                 fontsize=10)
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=150)
    buffer.seek(0)
    return Image(buffer, width=15.1 * cm, height=5.23 * cm)


def _segment_name(name: str) -> str:
    label = re.sub(r"(?<=\d)\.(?=\d)", ",", str(name))
    return re.sub(r"\bKM\s+(\d+(?:,\d+)?)\s*[-–]\s*(\d+(?:,\d+)?)", r"km \1 a \2", label, flags=re.I)


def _figure(data: pd.DataFrame, geometries: list, title: str, uf: str | None) -> BytesIO:
    fig, ax = plt.subplots(figsize=(7.0, 4.0), dpi=130)
    geo = data.dropna(subset=["latitude", "longitude"])
    geo = geo.loc[geo["latitude"].between(-34, 5.5) & geo["longitude"].between(-74, -32)].head(500)
    if not geo.empty:
        x0, x1 = float(geo.longitude.min()), float(geo.longitude.max())
        y0, y1 = float(geo.latitude.min()), float(geo.latitude.max())
        padx, pady = max((x1-x0)*.12, .025), max((y1-y0)*.12, .025)
        extent = box(x0-padx, y0-pady, x1+padx, y1+pady)
    else:
        extent = None
    if uf == "ES" and extent is not None:
        for feature in road_geojson()["features"]:
            road = shape(feature["geometry"]).intersection(extent)
            parts = road.geoms if hasattr(road, "geoms") else [road]
            for part in parts:
                if part.geom_type == "LineString" and not part.is_empty:
                    x, y = part.xy
                    ax.plot(x, y, color="#64748B", linewidth=.6, alpha=.7)
    for geom in geometries:
        if extent is not None:
            geom = geom.intersection(extent)
        parts = geom.geoms if hasattr(geom, "geoms") else [geom]
        for part in parts:
            if hasattr(part, "exterior"):
                x, y = part.exterior.xy
                ax.fill(x, y, facecolor="#DBEAFE", edgecolor="#1D4ED8", alpha=.7, linewidth=.7)
    if not geo.empty:
        ax.scatter(geo.longitude, geo.latitude, s=5, c="#F59E0B", alpha=.65, label="Ocorrências PRF")
        ax.legend(loc="best", fontsize=7)
        ax.set_xlim(extent.bounds[0], extent.bounds[2])
        ax.set_ylim(extent.bounds[1], extent.bounds[3])
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("Longitude WGS 84", fontsize=7)
    ax.set_ylabel("Latitude WGS 84", fontsize=7)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.2f}".replace(".", ",")))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.2f}".replace(".", ",")))
    ax.tick_params(labelsize=7)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)
    return buffer


def _phase_figure(flags: pd.DataFrame) -> BytesIO:
    rates = phase_severity(flags)
    fig, ax = plt.subplots(figsize=(7, 2.4), dpi=130)
    palette = {"Plena Noite": "#1D4ED8", "Pleno dia": "#F59E0B", "Amanhecer": "#8B5CF6", "Anoitecer": "#64748B"}
    explanation = mortality_explanation(flags, len(flags))
    if not explanation and not rates.empty:
        bars = ax.bar(rates["Fase"], rates["Óbitos por 100 acidentes"], color=[palette.get(name, "#64748B") for name in rates["Fase"]])
        ceiling = max(float(rates["Óbitos por 100 acidentes"].max()), 1.0)
        ax.set_ylim(0, ceiling * 1.32)
        for bar, item in zip(bars, rates.itertuples(index=False)):
            ax.annotate(f"{quantity(item[3], 'óbito')} / {quantity(item[1], 'acidente')}", (bar.get_x() + bar.get_width()/2, bar.get_height()),
                        xytext=(0, 3), textcoords="offset points", ha="center", fontsize=6)
    else:
        ax.text(.5, .5, textwrap.fill(explanation or "Fases oficiais do dia não informadas para os acidentes registrados.", 58),
                ha="center", va="center", transform=ax.transAxes, fontsize=8)
        ax.set_xticks([])
        ax.set_yticks([])
    ax.set_ylabel("Óbitos por 100 acidentes", fontsize=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}".replace(".", ",")))
    ax.tick_params(axis="x", labelsize=7)
    ax.tick_params(axis="y", labelsize=7)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)
    return buffer


def generate_selected_territory_report(
    data: pd.DataFrame, national: pd.DataFrame, meta: dict, flags: pd.DataFrame,
    ranking: pd.DataFrame, finance: dict, road_summary: dict | None = None,
    historical_summary: dict | None = None, selected_segments: pd.DataFrame | None = None,
    ibge_audit: pd.DataFrame | None = None,
    v3_causes: pd.DataFrame | None = None, v3_snv: pd.DataFrame | None = None,
    visibility_settings: dict | None = None,
) -> bytes:
    """Usa exclusivamente o recorte ativo para resultados e custos."""
    name, uf = meta["nome"], meta.get("uf")
    scope = meta.get("abrangencia", "território selecionado")
    if scope == "Estado" and uf == "ES":
        name = "Espírito Santo"
    local, country = indicators(data), indicators(national)
    years = sorted(data["ano"].dropna().astype(int).unique()) if "ano" in data else []
    period = ", ".join(str(year) for year in years) or "não informado"
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TerritoryTitle", parent=styles["Title"], fontSize=14, leading=18, spaceAfter=9,
                              textColor=colors.HexColor("#172554")))
    styles.add(ParagraphStyle(name="TerritoryHead", parent=styles["Heading2"], fontSize=10, leading=13,
                              spaceBefore=11, spaceAfter=4, textColor=colors.HexColor("#1D4ED8")))
    styles.add(ParagraphStyle(name="TerritoryBody", parent=styles["BodyText"], fontSize=8.4, leading=11.8, spaceAfter=5))
    story = [Paragraph(escape(f"Iluminar para Proteger — Relatório territorial: {name}"), styles["TerritoryTitle"]),
             Paragraph(escape(f"Abrangência: {scope} | Recorte: {name} | UF: {uf or 'Brasil'} | Código IBGE: {meta.get('codigo_ibge') or 'não aplicável'} | Anos: {period}"), styles["TerritoryBody"])]
    if scope == "Estado":
        municipalities = sorted(data["municipio"].dropna().astype(str).unique()) if "municipio" in data else []
        section_note = f"{quantity(len(municipalities), 'município')} PRF {'presente' if len(municipalities) == 1 else 'presentes'} no recorte: " + "; ".join(municipalities)
        story.append(Paragraph(escape(section_note), styles["TerritoryBody"]))

    def section(title, *paragraphs):
        block = [Paragraph(title, styles["TerritoryHead"])]
        block.extend(Paragraph(escape(str(item)), styles["TerritoryBody"]) for item in paragraphs)
        story.append(KeepTogether(block))

    method = str(meta.get("metodo", ""))
    visibility_blocks = []
    executive = []
    if visibility_settings is not None:
        from visibility_v32 import NARRATIVE, report_section
        executive = report_section(visibility_blocks, data, v3_causes, styles["TerritoryHead"], styles["TerritoryBody"],
                                   settings=visibility_settings, finance=finance, segments=selected_segments,
                                   municipality=name if scope == "Município" else None)
    story.append(Paragraph("Resumo executivo", styles["TerritoryHead"]))
    for text in executive or [f"Geração: {report_date()}. {quantity(local['acidentes'], 'ocorrência única')} no recorte. "
                              "Priorização exploratória de segmentos e simulação de iluminação solar sob hipóteses explícitas."]:
        story.append(Paragraph(escape(text), styles["TerritoryBody"]))
    section("1. Identificação e fonte", f"{name}; microdados de acidentes da PRF carregados no dashboard. {method[:1].upper() + method[1:]}.")
    section("2. Problema observado", f"{quantity(local['acidentes'], 'ocorrência única')}, {quantity(local['obitos'], 'óbito')} e {quantity(local['feridos_graves'], 'ferido grave')} no recorte.")
    section("3. Metodologia", "Deduplicação por ID de ocorrência; causas relacionais como associações não exclusivas. Coordenadas municipais confrontadas com a Malha IBGE 2025 quando disponível. O estudo-piloto V3 compara inventários históricos, versões SNV e evidências individuais por BR, km, pista, sentido e período.")
    road_text = (road_summary.get("Resumo") or "; ".join(f"{status}: {count}" for status, count in road_summary.items())) if road_summary else "SNV contemporâneo não verificado neste recorte"
    historical_text = "; ".join(f"{status}: {count}" for status, count in historical_summary.items()) if historical_summary else "não realizada neste recorte"
    section("4. Auditoria geográfica", f"Método: {meta.get('metodo', 'não informado')}. {road_text.rstrip('.')}. Confronto com versões históricas por mês de referência: {historical_text}. Datas exatas de publicação e abertura operacional não verificadas; proximidade não confirma pista.")
    if ibge_audit is not None:
        story.append(Paragraph(escape(municipal_audit_text(national, ibge_audit)), styles["TerritoryBody"]))
    section("5. Indicadores", f"Plena noite: {_n(local['noturnos'])}; pleno dia: {_n(local['diurnos'])}; acidentes fatais: {_n(local['acidentes_fatais'])}; feridos leves: {_n(local['feridos_leves'])}; óbitos por 100 acidentes: {_n(local['obitos_por_100'], 2)}.")
    annual = annual_phase_counts(data)
    if not annual.empty:
        section("5a. Evolução anual observada", "Fonte: PRF. Contagens de ocorrências únicas e pessoas mortas em todas as fases.")
        story.append(report_table(annual.groupby("ano", observed=True)[["Acidentes", "Óbitos"]].sum().reset_index(),
                                  styles["TerritoryBody"], [2, 3, 3]))
    if national["uf"].dropna().nunique() == 27:
        section("6. Referência nacional", f"Brasil na base carregada: {quantity(country['acidentes'], 'acidente')}, {quantity(country['obitos'], 'óbito')}. São dados contextuais, não resultados de {name}.")
    else:
        section("6. Referência nacional", "Indisponível: a base carregada não contém as 27 UFs.")
    section("7. Visibilidade, percepção e reação", scientific_summary(data, flags, name),
            "Faróis, contraste, velocidade, distância de percepção e frenagem, chuva, neblina e ofuscamento são mecanismos físicos possíveis; não foram medidos diretamente pela PRF neste estudo.")
    story.append(Image(_phase_figure(flags), width=15.5*cm, height=5.3*cm))
    explanation = mortality_explanation(flags, local["acidentes"])
    if explanation:
        story.append(Paragraph(escape(explanation), styles["TerritoryBody"]))
    phases = phase_severity(flags)
    phase_rows = {row["Fase"]: row for _, row in phases.iterrows()}
    section("7a. Denominadores das quatro fases oficiais", "; ".join(
        f"{phase}: {quantity(phase_rows[phase]['Acidentes'] if phase in phase_rows else 0, 'acidente')} e "
        f"{quantity(phase_rows[phase]['Óbitos'] if phase in phase_rows else 0, 'óbito')}"
        for phase in ("Plena Noite", "Pleno dia", "Amanhecer", "Anoitecer")),
        "Fases com menos de 20 acidentes têm amostra pequena; suas taxas são instáveis." if (not phases.empty and phases["Acidentes"].lt(20).any()) else "Taxas descritivas, sem ajuste por exposição ao tráfego.")
    rows = [["Fase", "Fator", "N", "Denom.", "%", "Óbitos"]]
    if not phases.empty:
        displayed = phases[["Fase", "Acidentes", "Acidentes fatais", "Óbitos", "Feridos graves",
                            "Fatalidade (%)", "Óbitos por 100 acidentes"]].copy()
        for col in ("Fatalidade (%)", "Óbitos por 100 acidentes"):
            displayed[col] = displayed[col].map(lambda value: _n(value, 2))
        story.append(report_table(displayed, styles["TerritoryBody"], [2.5, 2, 2.3, 1.5, 2, 2.2, 2.8]))
    table_data = mechanism_table(flags)
    for item in table_data.to_dict("records"):
        rows.append([item["Fase"], item["Fator registrado"], str(item["Ocorrências associadas"]),
                     str(item["Denominador de acidentes"]), _n(item["Participação (%)"], 1),
                     str(item["Pessoas mortas"])])
    section("8. Fatores registrados por fase", "As linhas de causas podem se sobrepor; os denominadores são acidentes únicos de cada fase.")
    table = Table(rows, colWidths=[2.0*cm, 4.5*cm, 1.1*cm, 1.6*cm, 1.2*cm, 1.2*cm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("FONTSIZE", (0, 0), (-1, -1), 6.8),
                               ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#CBD5E1"))]))
    story.append(table)
    section("9. Mapa", "Pontos com coordenadas válidas; até 500 pontos são exibidos. O enquadramento acompanha as ocorrências e pode omitir partes distantes do território. O mapa não identifica locais de instalação.")
    story.append(Image(_figure(data, meta.get("geometrias", []), name, uf), width=15.5*cm, height=8.9*cm))
    br447_present = data["br"].astype(str).str.replace(r"\D", "", regex=True).eq("447").any() if "br" in data else False
    br447_caveat = " BR-447 exige triagem histórica: a malha SNV registra trechos com classificação física e quilometragem variáveis entre 2021 e 2025." if br447_present else ""
    ranking_shown = ranking.head(40)
    ranking_scope = (f"{quantity(len(ranking), 'segmento')} {'identificado' if len(ranking) == 1 else 'identificados'} por BR/KM; "
                     f"{quantity(len(ranking_shown), 'segmento')} {'apresentado' if len(ranking_shown) == 1 else 'apresentados'} em ordem de score. "
                     + ("Ranking parcial: primeiras 40 posições. " if len(ranking_shown) < len(ranking) else "Ranking completo. "))
    story.extend(visibility_blocks)
    from historical_lighting import RANKING_TITLE, V2_CONTEXT, V3_CONCLUSION, append_report
    section(f"10. {RANKING_TITLE}", ranking_scope + f"Score heurístico sem denominador de tráfego; não atesta falta de iluminação.{br447_caveat}")
    if not ranking.empty:
        rows = [["#", "Segmento", "Acidentes", "Noite", "Score", "SNV P/D/I"]]
        rows += [[str(position), _segment_name(item.trecho_id), str(item.n_acidentes_total), str(item.n_acidentes_noturnos),
                  _n(item.score_iluminacao_solar, 1), getattr(item, "triagem_snv", "n/d")]
                 for position, item in enumerate(ranking_shown.itertuples(), 1)]
        ranking_table = Table(rows, colWidths=[.7*cm, 5.9*cm, 1.8*cm, 1.5*cm, 1.7*cm, 3.9*cm], repeatRows=1)
        ranking_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
                                           ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                                           ("FONTSIZE", (0, 0), (-1, -1), 7),
                                           ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#CBD5E1"))]))
        story.append(ranking_table)
        section("10a. Legenda SNV", "P = correspondência espacial plausível, sem confirmação histórica; D = divergência identificada; I = informação insuficiente. Nenhum segmento foi certificado operacionalmente.")
    cost_text = (f"{quantity(finance['segmentos'], 'segmento')}, {_n(finance['extensao_km'],1)} km geométricos, {quantity(finance['postes'], 'poste')} {'hipotético' if finance['postes'] == 1 else 'hipotéticos'}, CAPEX R$ {_n(finance['capex'],2)}. Espaçamento longitudinal não substitui projeto luminotécnico." if finance else "Nenhum segmento selecionado para custo.")
    if finance and finance.get("energy_v2"):
        energy = finance["energy_v2"]
        label = finance["cenario"] if finance.get("cenario_id") == "v31_modular" else REPORT_V2_LABEL
        cost_text += (f" {label}: LED {_n(energy['led_w'])} W, FV {_n(energy['pv_wp'])} Wp, bateria LiFePO4 {_n(energy['battery_wh'])} Wh; "
                      f"consumo {_n(energy['daily_wh'])} Wh/dia, autonomia EOL {_n(energy['autonomy_eol_days'],2)} dias, "
                      f"recuperação após três dias sem geração em {_n(energy['actual_recovery_days'],2)} dias de sol pleno. "
                      f"{finance['price_status']}. {finance['photometry_status']}. Estrutura, vento, fundação e compatibilidade elétrica não verificados. "
                      f"Disposição de postes {finance['pole_layout']}; fator de custo {_n(finance['cost_factor'],2)}. "
                      f"HSP {_n(energy['hsp'],1)} h é hipótese. Poste {_n(finance['scenario_v2'].height_m,1)} m, "
                      f"espaçamento {_n(finance['espacamento_m'],1)} m e {finance['luminaires_per_pole']} luminária(s) por poste. "
                      "Iluminação pública solar autônoma. Consultar SunData/CRESESB por local e mês.")
    from solar_v31 import MODULAR, MODULAR_ECONOMICS
    section("11. Evolução histórica: custos e simulações V2/V3.1" if executive else "11. Custos condicionais", V2_CONTEXT,
            *([MODULAR_ECONOMICS] if finance.get("cenario_id") == MODULAR else []), cost_text)
    if finance.get("counterfactual"):
        note = break_even_note(finance)
        section("11b. Simulação do benefício social", economic_caption(finance), *([note] if note else []))
        story.append(economic_report_table(finance, styles["TerritoryBody"]))
        story.append(economic_figure(finance))
    if finance.get("cost_v2"):
        section("11c. Memória de custos e fontes", "Preço comercial do conjunto histórico e composição paramétrica da V2 em valores por poste.")
        equipment_budget_report(story, finance["cost_v2"], finance["cost_factor"], styles["TerritoryBody"],
            scenario_id=finance["cenario_id"], height=finance["scenario_v2"].height_m,
            luminaires=finance["luminaires_per_pole"], hsp=finance["energy_v2"]["hsp"], options=finance.get("equipment_options", {}))
    if finance and selected_segments is not None and not selected_segments.empty:
        section("11a. Segmentos incluídos no custo", "; ".join(_segment_name(item) for item in selected_segments["trecho_id"]))
    section("12. Limitações", "Sem lux, inventário de iluminação, volume de tráfego, residência das vítimas ou confirmação da situação histórica de cada pista. A análise é observacional e não demonstra causalidade.")
    has_pilot = append_report(story, data, v3_causes, styles["TerritoryHead"], styles["TerritoryBody"], v3_snv,
                              include_empty=meta.get("codigo_ibge") == "3205200")
    conclusion = [NARRATIVE] if executive else [V3_CONCLUSION] if has_pilot else []
    section("13. Conclusão", f"O recorte {name} descreve os registros disponíveis e orienta a investigação.",
            *conclusion)
    if executive:
        from visibility_v32 import append_linked_references
        append_linked_references(story, "14. Referências geográficas", styles["TerritoryHead"], styles["TerritoryBody"], (
            ("IBGE. Malha Municipal Digital 2025.", "https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html"),
            ("DNIT. Sistema Nacional de Viação, camada ES quando aplicável.", ROAD_SOURCE),
            ("DNIT. Acervo histórico do Sistema Nacional de Viação, 2020–2025.", "https://servicos.dnit.gov.br/dnitcloud/index.php/s/oTpPRmYs5AAdiNr"),
        ))
    else:
        section("14. Referências", "PRF: https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf",
            "IBGE, Malha Municipal Digital 2025: https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html",
            f"SNV/DNIT, camada ES quando aplicável: {ROAD_SOURCE}",
            "SNV/DNIT histórico 2020–2025: https://servicos.dnit.gov.br/dnitcloud/index.php/s/oTpPRmYs5AAdiNr",
            "FHWA, Nighttime Visibility: https://highways.dot.gov/safety/other/visibility/nighttime-visibility-overview",
            f"SNTT; LABTRANS/UFSC. Referência do VEV (jan. 2022). 2022. Disponível em: {SOURCE_VEV}. Acesso em: 22 nov. 2026.",
            f"IBGE. IPCA: número-índice. SIDRA, tabela 1737, variável 2266. Disponível em: {SOURCE_IPCA}. Acesso em: 22 nov. 2026.")
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=1.7*cm, rightMargin=1.7*cm, topMargin=1.7*cm, bottomMargin=1.7*cm)
    def footer(canvas, document):
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(A4[0] - 1.7 * cm, 1 * cm, f"Página {document.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
