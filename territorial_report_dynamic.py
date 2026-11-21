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
    fig.suptitle(f"Simulação V2 · {finance['years_observed']} anos de PRF · horizonte {assumptions.horizon} anos",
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
    section("Resumo executivo", f"Geração: {report_date()}. {quantity(local['acidentes'], 'ocorrência única')} no recorte. "
            "Priorização exploratória de segmentos e simulação de iluminação solar sob hipóteses explícitas.")
    section("1. Identificação e fonte", f"{name}; microdados de acidentes da PRF carregados no dashboard. {method[:1].upper() + method[1:]}.")
    section("2. Problema observado", f"{quantity(local['acidentes'], 'ocorrência única')}, {quantity(local['obitos'], 'óbito')} e {quantity(local['feridos_graves'], 'ferido grave')} no recorte.")
    section("3. Metodologia", "Deduplicação por ID de ocorrência; causas relacionais como associações não exclusivas. Coordenadas municipais confrontadas com a Malha IBGE 2025 quando disponível.")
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
    section("10. Segmentos prioritários para investigação", ranking_scope + f"Score heurístico sem denominador de tráfego; não atesta falta de iluminação.{br447_caveat}")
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
        cost_text += (f" {finance['cenario']}: LED {_n(energy['led_w'])} W, FV {_n(energy['pv_wp'])} Wp, bateria {_n(energy['battery_wh'])} Wh; "
                      f"consumo {_n(energy['daily_wh'])} Wh/dia, autonomia EOL {_n(energy['autonomy_eol_days'],2)} dias, "
                      f"recuperação após três dias sem geração em {_n(energy['actual_recovery_days'],2)} dias de sol pleno. "
                      f"{finance['price_status']}. {finance['photometry_status']}. Estrutura, vento, fundação e compatibilidade elétrica não verificados. "
                      f"Disposição de postes {finance['pole_layout']}; fator de custo {_n(finance['cost_factor'],2)}. "
                      f"HSP {_n(energy['hsp'],1)} h é hipótese. Poste {_n(finance['scenario_v2'].height_m,1)} m, "
                      f"espaçamento {_n(finance['espacamento_m'],1)} m e {finance['luminaires_per_pole']} luminária(s) por poste. "
                      "Iluminação pública solar autônoma. Consultar SunData/CRESESB por local e mês.")
    section("11. Custos condicionais", cost_text)
    if finance.get("counterfactual"):
        section("11b. Simulação do benefício social", economic_caption(finance))
        story.append(economic_report_table(finance, styles["TerritoryBody"]))
        story.append(economic_figure(finance))
    if finance and selected_segments is not None and not selected_segments.empty:
        section("11a. Segmentos incluídos no custo", "; ".join(_segment_name(item) for item in selected_segments["trecho_id"]))
    section("12. Limitações", "Sem lux, inventário de iluminação, volume de tráfego, residência das vítimas ou confirmação da situação histórica de cada pista. A análise é observacional e não demonstra causalidade.")
    section("13. Conclusão", f"O recorte {name} permite descrever os registros disponíveis e priorizar verificação técnica. Não se conclui que iluminação evitaria um número determinado de acidentes ou óbitos.")
    section("14. Referências", "PRF: https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf",
            "IBGE, Malha Municipal Digital 2025: https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html",
            f"SNV/DNIT, camada ES quando aplicável: {ROAD_SOURCE}",
            "SNV/DNIT histórico 2020–2025: https://servicos.dnit.gov.br/dnitcloud/index.php/s/oTpPRmYs5AAdiNr",
            "FHWA, Nighttime Visibility: https://highways.dot.gov/safety/other/visibility/nighttime-visibility-overview")
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=1.7*cm, rightMargin=1.7*cm, topMargin=1.7*cm, bottomMargin=1.7*cm)
    def footer(canvas, document):
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(A4[0] - 1.7 * cm, 1 * cm, f"Página {document.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
