"""Relatório territorial independente do relatório científico nacional."""

from __future__ import annotations

from html import escape
from io import BytesIO
import re

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from territorial_case import BR447_SOURCE, MALHA_SOURCE, METRO_SOURCE, indicators, municipal_mesh, territorial_diagnostics, municipal_audit_text
from ptbr_text import quantity
from territorial_science import scientific_summary, mortality_explanation, economic_caption, phase_severity
from territorial_report_dynamic import (
    REPORT_V2_LABEL, break_even_note, equipment_budget_report, economic_figure, economic_report_table, report_date, report_table,
)


def _number(value: float | int | None, decimals: int = 0) -> str:
    if value is None or pd.isna(value):
        return "Não estimável"
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _segment_name(name: str) -> str:
    label = re.sub(r"(?<=\d)\.(?=\d)", ",", str(name))
    return re.sub(r"\bKM\s+(\d+(?:,\d+)?)\s*[-–]\s*(\d+(?:,\d+)?)", r"km \1 a \2", label, flags=re.I)


def _map_image(data: pd.DataFrame, audit: pd.DataFrame, scope: str):
    import geopandas as gpd
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    geojson, geometries = municipal_mesh()
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    others = [geom for code, geom in geometries.items() if code != "3205200"]
    gpd.GeoSeries(others, crs="EPSG:4326").plot(ax=ax, facecolor="#E2E8F0", edgecolor="#64748B", linewidth=.5)
    gpd.GeoSeries([geometries["3205200"]], crs="EPSG:4326").plot(ax=ax, facecolor="#FDE68A", edgecolor="#B45309", linewidth=1.5)
    regional = data.loc[data.index.intersection(audit.index)]
    regional = regional.loc[audit.loc[regional.index, "dentro_metropole"] & audit.loc[regional.index, "coordenada_valida"]]
    shown = regional.sort_values("id").head(500)
    if not shown.empty:
        within = audit.loc[shown.index, "dentro_vila_velha"]
        ax.scatter(shown.loc[~within, "longitude"], shown.loc[~within, "latitude"], s=5, color="#38BDF8", alpha=.55, label="Outros municípios")
        ax.scatter(shown.loc[within, "longitude"], shown.loc[within, "latitude"], s=8, color="#B45309", alpha=.75, label="Vila Velha")
        ax.legend(loc="lower left", fontsize=6)
    if scope.startswith("Vila Velha"):
        ax.set_xlim(-40.60, -40.15)
        ax.set_ylim(-20.65, -20.17)
    else:
        ax.set_xlim(-40.74, -40.16)
        ax.set_ylim(-20.79, -19.83)
    ax.set_xlabel("Longitude (WGS 84)", fontsize=7)
    ax.set_ylabel("Latitude (WGS 84)", fontsize=7)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.2f}".replace(".", ",")))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.2f}".replace(".", ",")))
    ax.set_title("Vila Velha e Grande Vitória: limites IBGE 2025 e ocorrências", fontsize=8)
    ax.tick_params(labelsize=6)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=150)
    plt.close(fig)
    buffer.seek(0)
    return buffer, len(shown), len(regional)


def generate_territorial_report(
    scope: str, data: pd.DataFrame, national_data: pd.DataFrame,
    causes: pd.DataFrame, ranking: pd.DataFrame, selected_segments: pd.DataFrame,
    finance: dict, audit: pd.DataFrame, evidence: dict | None = None,
    historical_summary: dict | None = None, flags: pd.DataFrame | None = None,
    road_summary: dict | None = None,
    v3_causes: pd.DataFrame | None = None, v3_snv: pd.DataFrame | None = None,
    visibility_settings: dict | None = None,
) -> bytes:
    """Gera PDF local sem reutilizar números do relatório nacional como municipais."""
    evidence = evidence or {}
    local, national = indicators(data), indicators(national_data)
    years = sorted(int(year) for year in data["ano"].dropna().unique()) if "ano" in data else []
    period = f"{years[0]}-{years[-1]}" if years else "não informado"
    national_available = "uf" in national_data and national_data["uf"].dropna().nunique() == 27
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=1.7 * cm, rightMargin=1.7 * cm,
                            topMargin=1.7 * cm, bottomMargin=1.6 * cm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CaseTitle", parent=styles["Title"], fontName="Helvetica-Bold",
                              fontSize=14, leading=17, textColor=colors.HexColor("#1A2332"), spaceAfter=10))
    styles.add(ParagraphStyle(name="CaseHeading", parent=styles["Heading2"], fontName="Helvetica-Bold",
                              fontSize=10, leading=13, textColor=colors.HexColor("#1D4ED8"), spaceBefore=12, spaceAfter=5))
    styles.add(ParagraphStyle(name="CaseBody", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=8.5, leading=12, spaceAfter=6))
    styles.add(ParagraphStyle(name="CaseSmall", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=7, leading=9, spaceAfter=5))
    story = [Paragraph("Iluminar para Proteger: Aplicação da Ciência de Dados à Segurança Viária de Vila Velha (ES) e seus Corredores Rodoviários", styles["CaseTitle"]),
             Paragraph("Estudo territorial observacional | Recorte: " + escape(scope) + " | Período disponível: " + period, styles["CaseBody"])]

    def section(title: str, paragraphs: list[str], keep: bool = False) -> None:
        items = [Paragraph(title, styles["CaseHeading"])]
        for text in paragraphs:
            items.append(Paragraph(escape(text), styles["CaseBody"]))
        story.append(KeepTogether(items) if keep else items[0])
        if not keep:
            story.extend(items[1:])

    visibility_blocks = []
    executive = []
    if visibility_settings is not None:
        from visibility_v32 import NARRATIVE, report_section
        executive = report_section(visibility_blocks, data, v3_causes, styles["CaseHeading"], styles["CaseBody"],
                                   settings=visibility_settings, finance=finance, segments=selected_segments,
                                   municipality=scope, extension=True)
    section("Resumo executivo", executive or [
        f"Geração: {report_date()}. Diagnóstico de {local['acidentes']} ocorrências únicas da PRF em {scope}. "
        "O produto extensionista desenvolvido é o dashboard com análises e relatórios. A apresentação comunitária depende de evidências."
    ])
    section("1. Comunidade beneficiária", [
        "Vila Velha, Espírito Santo. A aplicação extensionista consiste em disponibilizar e apresentar o dashboard à comunidade; não houve implantação física de postes pelo projeto.",
        "Público-alvo previsto: moradores, usuários dos corredores federais e organizações comunitárias interessadas em segurança viária."
    ])
    section("2. Justificativa territorial", [
        "Deslocamentos metropolitanos e rodovias federais conectam Vila Velha a outros municípios. Ocorrências do entorno são apresentadas separadamente e não são atribuídas a moradores nem ao território municipal."
    ])
    section("3. Problema de pesquisa", [
        "Como se distribuem os acidentes noturnos e sua gravidade no recorte selecionado, e quais segmentos registrados justificam investigação exploratória de iluminação? A hipótese de visibilidade não equivale a prova causal."
    ])
    section("3a. Objetivos e desenvolvimento", [
        "Objetivo geral: oferecer à comunidade uma leitura auditável da gravidade dos sinistros e orientar investigações de visibilidade e iluminação.",
        "Objetivos específicos: reconciliar ocorrências e vítimas, analisar as fases do dia, conferir a posição dos segmentos, auditar a infraestrutura histórica, investigar acidentes individualmente e simular cenários econômicos hipotéticos.",
        "Foram desenvolvidos o dashboard Streamlit, os filtros territoriais, o protótipo de poste solar e os relatórios reproduzíveis."
    ])
    diag = territorial_diagnostics(audit)
    section("4. Metodologia", [
        f"Microdados PRF do período {period}, em nível de ocorrência única; pessoas e causas são tabelas relacionais separadas. Município e UF são normalizados. Coordenadas são confrontadas com a Malha Municipal Digital 2025 do IBGE, originalmente SIRGAS 2000 (EPSG:4674), transformada para WGS 84 (EPSG:4326).",
        f"Auditoria no ES: {diag['rotulo_vila']} registros rotulados Vila Velha; {diag['vila_confirmada']} pontos dentro da malha municipal ({diag['ponto_vila_rotulo_outro']} com rótulo de outro município); {diag['rotulo_vila_ponto_fora']} rótulos Vila Velha com ponto fora; {diag['vila_sem_coordenada']} registros municipais sem coordenada; {diag['divergencias']} divergências município/coordenada. Pontos fora do limite não são atribuídos ao município pelo rótulo. A malha de 2025 é referência retrospectiva para 2021-2025.",
        "Confronto com versões SNV/DNIT de mês de referência anterior à ocorrência: " + ("; ".join(f"{key}: {value}" for key, value in historical_summary.items()) if historical_summary else "não executado neste relatório") + ". O mês da versão não comprova publicação anterior ao sinistro nem abertura operacional.",
        "A auditoria V3 compara documentos de iluminação, PRF e notícias por ocorrência. O cruzamento verifica rodovia, km, pista, sentido e período, com lacunas e divergências declaradas.",
    ])
    section("4a. Interpretação dos alertas", [municipal_audit_text(national_data, audit)]
            + ([road_summary["Resumo"]] if road_summary and "Resumo" in road_summary else []))
    section("5. Resultados observados no recorte", [
        f"O recorte {scope} contém {quantity(local['acidentes'], 'ocorrência única')}, {quantity(local['noturnos'], 'acidente')} em plena noite, {quantity(local['diurnos'], 'acidente')} em pleno dia, {quantity(local['obitos'], 'óbito')}, {quantity(local['feridos_graves'], 'ferido grave')} e {quantity(local['feridos_leves'], 'ferido leve')}.",
        f"Acidentes fatais: {_number(local['acidentes_fatais'])} ({_number(local['percentual_fatais'],2)}%). Óbitos por 100 acidentes: {_number(local['obitos_por_100'],2)}. Taxa noturna: {_number(local['taxa_noturna'],2)}; taxa diurna: {_number(local['taxa_diurna'],2)}.",
    ])
    national_lines = [
        f"A referência nacional, entre os dados carregados do período {period}, contém {quantity(national['acidentes'], 'ocorrência')} e {quantity(national['obitos'], 'óbito')}. Seu indicador de óbitos por 100 acidentes é {_number(national['obitos_por_100'],2)}. Esses totais nacionais não são resultados de Vila Velha.",
        "Comparações descritivas dependem do tamanho amostral e da composição das vias. Não se inferem riscos individuais ou efeito da iluminação.",
    ] if national_available else [
        "Referência nacional indisponível: a base carregada não cobre as 27 UFs. Nenhum total da base parcial é apresentado como total do Brasil."
    ]
    section("6. Comparação contextual com o Brasil", national_lines)
    if flags is not None:
        section("6a. Interpretação científica", [scientific_summary(data, flags, scope)])
        severity = phase_severity(flags)
        if not severity.empty:
            story.append(report_table(severity[["Fase", "Acidentes", "Acidentes fatais", "Óbitos", "Feridos graves"]],
                                      styles["CaseSmall"], [3.1, 2.3, 3, 2.2, 2.6]))
        mortality_note = mortality_explanation(flags, local["acidentes"])
        if mortality_note:
            story.append(Paragraph(escape(mortality_note), styles["CaseBody"]))
    if local["acidentes"] < 200:
        story.append(Paragraph("A amostra territorial é pequena para projeção econômica local; taxas podem ser instáveis.", styles["CaseBody"]))
    cause_text = "; ".join(f"{name}: {_number(count)}" for name, count in causes.head(8).itertuples(index=False, name=None)) if not causes.empty else "Causas não disponíveis neste recorte."
    type_text = "; ".join(f"{name}: {_number(count)}" for name, count in data["tipo_acidente"].value_counts().loc[lambda counts: counts.gt(0)].head(8).items()) if "tipo_acidente" in data else "Tipos não disponíveis."
    section("7. Causas e gravidade", [
        "Causas associadas a ocorrências: " + cause_text,
        "Tipos de acidente: " + type_text,
        "Uma ocorrência pode ter múltiplas causas; contagens de causas não devem ser somadas como acidentes únicos."
    ])
    map_buffer, shown, regional = _map_image(data, audit, scope)
    story.append(KeepTogether([
        Paragraph("8. Mapa e segmentos em triagem", styles["CaseHeading"]),
        Image(map_buffer, width=15.5 * cm, height=9.3 * cm),
        Paragraph(f"Mapa: {shown} de {regional} ocorrências do recorte com coordenadas válidas (limite visual de 500). Malha IBGE 2025. Os pontos não identificam locais de instalação.", styles["CaseSmall"]),
    ]))
    if not ranking.empty:
        from historical_lighting import RANKING_TITLE
        story.append(Paragraph(RANKING_TITLE, styles["CaseHeading"]))
        ranking_shown = ranking.head(40)
        story.append(Paragraph(f"{quantity(len(ranking), 'segmento')} em triagem por BR e KM; {quantity(len(ranking_shown), 'segmento')} na tabela, em ordem de score. "
                               + ("Ranking parcial: primeiras 40 posições. " if len(ranking_shown) < len(ranking) else "Ranking completo. ")
                               + f"O score é heurístico, não valida risco causal, falta de iluminação ou prioridade de obra. Segmentos selecionados para custo: {len(selected_segments)}.", styles["CaseBody"]))
        rows = [["#", "Segmento", "Acid. total", "Acid. not.", "Score", "SNV P/D/I"]]
        for position, row in enumerate(ranking_shown.itertuples(), 1):
            rows.append([str(position), _segment_name(row.trecho_id), str(row.n_acidentes_total), str(row.n_acidentes_noturnos), _number(row.score_iluminacao_solar, 1), getattr(row, "triagem_snv", "n/d")])
        table = Table(rows, colWidths=[.7 * cm, 5.7 * cm, 1.8 * cm, 1.8 * cm, 1.5 * cm, 4.0 * cm], repeatRows=1)
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
                                   ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                                   ("FONTSIZE", (0, 0), (-1, -1), 7),
                                   ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#CBD5E1")),
                                   ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(table)
        story.append(Paragraph("SNV P/D/I: P = correspondência espacial plausível sem confirmação histórica; D = divergência; I = informação insuficiente. Nenhum segmento está certificado para obra.", styles["CaseSmall"]))
    else:
        story.append(Paragraph("Sem segmentos elegíveis por BR e KM neste recorte.", styles["CaseBody"]))
    if "br" in data and {"latitude", "longitude"}.issubset(data):
        br447 = data.loc[data["br"].astype(str).str.replace(r"\D", "", regex=True).eq("447")]
        coordinates = len(br447[["latitude", "longitude"]].dropna().drop_duplicates())
        story.append(Paragraph(
            f"BR-447 no recorte: {quantity(len(br447), 'ocorrência')}, {quantity(coordinates, 'par distinto')} de coordenadas. "
            "A existência de registros permite descrição histórica, mas não valida risco em trechos novos ou modificados.",
            styles["CaseBody"],
        ))
    if finance and finance.get("energy_v2"):
        energy = finance["energy_v2"]
        label = finance["cenario"] if finance.get("cenario_id") == "v31_modular" else REPORT_V2_LABEL
        proposal = (f"{label}: poste de {_number(finance['scenario_v2'].height_m, 1)} m, LED {_number(energy['led_w'])} W, "
                    f"FV {_number(energy['pv_wp'])} Wp, bateria LiFePO4 {_number(energy['battery_wh'])} Wh e telemetria 2 W. "
                    f"Consumo {_number(energy['daily_wh'])} Wh/dia; autonomia EOL {_number(energy['autonomy_eol_days'],2)} dias; "
                    f"recuperação {_number(energy['actual_recovery_days'],2)} dias após três dias sem geração. "
                    f"Espaçamento {_number(finance['espacamento_m'])} m; disposição {finance['pole_layout']}; "
                    f"HSP {_number(energy['hsp'],1)} h hipotética; {finance['photometry_status']}. "
                    "Área, peso, vento, fixação, fundação, manutenção em altura e compatibilidade elétrica exigem fichas e projeto.")
    else:
        proposal = "Cenário histórico 40 W/240 Wp/2.500 Wh: hipótese anterior, sem certificação fotométrica ou estrutural."
    section("9. Proposta conceitual de iluminação solar", [proposal])
    economic = ["Nenhum orçamento territorial foi produzido porque não há segmentos selecionados."]
    if finance:
        scenario_name = label if finance.get("energy_v2") else finance["cenario"]
        economic = [
            f"{scenario_name}: {quantity(finance['segmentos'], 'segmento')} {'hipotético' if finance.get('hipotetico') and finance['segmentos'] == 1 else 'hipotéticos' if finance.get('hipotetico') else 'selecionado' if finance['segmentos'] == 1 else 'selecionados'}, {_number(finance['extensao_km'],1)} km, {quantity(finance['postes'], 'poste')} {'estimado' if finance['postes'] == 1 else 'estimados'}, custo unitário R$ {_number(finance['custo_unitario'],2)}, CAPEX R$ {_number(finance['capex'],2)}." + (f" Fator de custo {_number(finance['cost_factor'],2)}." if finance.get("energy_v2") else ""),
            f"Manutenção anual hipotética: R$ {_number(finance['manutencao_anual'],2)}; reserva de duas reposições de bateria no horizonte de 15 anos: R$ {_number(finance['reserva_reposicoes_baterias_15_anos'],2)}. Taxa social de desconto de 8% ao ano é hipótese. " + (finance.get("price_status", "Orçamento histórico, cotação atual não verificada") + "."),
        ]
        if not selected_segments.empty:
            economic.append("Segmentos incluídos no custo: " + "; ".join(_segment_name(item) for item in selected_segments["trecho_id"]) + ".")
        if finance.get("counterfactual"):
            note = break_even_note(finance)
            economic = [economic[0], economic_caption(finance)] + ([note] if note else []) + economic[2:]
        elif finance["vpl_exploratorio_disponivel"]:
            economic.append("VPL social exploratório por redução hipotética de acidentes noturnos: " + "; ".join(f"{reduction:.0%}: R$ {_number(value,2)}" for reduction, value in finance["sensibilidade"].items()) + ". Benefícios representam custos sociais potencialmente evitados, não receita financeira; redução de óbitos pressupõe proporcionalidade adicional.")
        else:
            economic.append("A amostra/seleção não sustenta VPL local. Os custos acima são exemplos hipotéticos, não estimativa de economia para Vila Velha.")
    from historical_lighting import V2_CONTEXT, V3_CONCLUSION, append_report
    from solar_v31 import MODULAR, MODULAR_ECONOMICS
    story.extend(visibility_blocks)
    section("10. Evolução histórica: simulações V2/V3.1" if executive else "10. Simulação econômica exploratória de equipamentos",
            [V2_CONTEXT] + ([MODULAR_ECONOMICS] if finance.get("cenario_id") == MODULAR else []) + economic)
    if finance.get("counterfactual"):
        story.append(economic_report_table(finance, styles["CaseSmall"]))
        story.append(economic_figure(finance))
    if finance.get("cost_v2"):
        section("10a. Memória de custos e fontes", ["Composição por poste e origem dos valores."])
        equipment_budget_report(story, finance["cost_v2"], finance["cost_factor"], styles["CaseSmall"],
            scenario_id=finance["cenario_id"], height=finance["scenario_v2"].height_m,
            luminaires=finance["luminaires_per_pole"], hsp=finance["energy_v2"]["hsp"], options=finance.get("equipment_options", {}))
    from solar_v2 import vev_ipca_record
    vev_rec = vev_ipca_record()
    section("11. Limitações", [
        "A PRF não disponibiliza inventário completo de iluminação; fase do dia não mede lux; visibilidade não foi medida diretamente; não há residência das vítimas. Os resultados são observacionais e diferenças entre períodos não demonstram causalidade. A malha municipal de 2025 é usada retrospectivamente. BR-447 possui trechos em implantação; ausência de acidentes em trecho novo não prova segurança.",
        "A ABNT NBR 5101:2024 requer classificação M/C conforme a via, geometria, refletância, arquivo IES/LDT, luminância ou iluminância conforme o caso, uniformidade e ofuscamento. Não foi executado DIALux. "
        f"O VEV de referência é R$ 5,68 milhões em janeiro de 2022 (SNTT/LabTrans); pelo IPCA/IBGE (índices {_number(vev_rec['indice_original'],2)} e {_number(vev_rec['indice_destino'],2)}), corresponde a R$ {_number(vev_rec['valor_atualizado'],2)} em {vev_rec['data_base_destino']}. "
        "Esse valor não é benefício territorial comprovado; custos de ferimentos não foram validados para este recorte."
    ], keep=True)
    section("12. Aplicação extensionista", [
        "Realizado: desenvolvimento do sistema, diagnóstico territorial e geração de relatórios.",
        "Planejado: apresentação, participação comunitária, devolutiva e registro da atividade; confirmar datas e resultados somente com evidência.",
        "Resultado esperado: ampliar o acesso comunitário aos dados de segurança viária e subsidiar a escolha de trechos para avaliação técnica."
    ] + ([] if any(evidence.values()) else ["Não foram fornecidas evidências de apresentação ou participação."]))
    append_report(story, data, v3_causes, styles["CaseHeading"], styles["CaseBody"], v3_snv)
    conclusion = NARRATIVE if executive else V3_CONCLUSION
    section("13. Conclusões e recomendações", [
        f"No recorte {scope}, os dados permitem descrever {quantity(local['acidentes'], 'ocorrência')} e identificar {quantity(len(ranking), 'segmento')} com BR/KM. A comparação noturno/diurno é descritiva.",
        conclusion,
        "ODS 11: acesso comunitário à informação e subsídios exploratórios para mobilidade mais segura."
    ])
    if executive:
        from visibility_v32 import append_linked_references
        append_linked_references(story, "14. Referências geográficas e normativas", styles["CaseHeading"], styles["CaseBody"], (
            ("IBGE. Malha Municipal Digital 2025, ES_Municipios_2025.zip.", MALHA_SOURCE),
            ("Governo do Espírito Santo. COMDEVIT: municípios da Região Metropolitana da Grande Vitória.", METRO_SOURCE),
            ("DNIT. Obras da BR-447/ES e acesso ao Porto de Capuaba, 2026.", BR447_SOURCE),
            ("DNIT. Acervo histórico do Sistema Nacional de Viação, 2020–2025.", "https://servicos.dnit.gov.br/dnitcloud/index.php/s/oTpPRmYs5AAdiNr"),
        ))
        story.append(Paragraph("ABNT. NBR 5101:2024: Iluminação viária — Procedimentos. 4. ed., versão corrigida 2. "
                               "Rio de Janeiro: ABNT, 2024.", styles["CaseBody"]))
    else:
        section("14. Referências", [
        "Polícia Rodoviária Federal. Microdados de acidentes carregados no sistema. https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf",
        "IBGE. Malha Municipal Digital 2025, ES_Municipios_2025.zip. " + MALHA_SOURCE,
        "Governo do Espírito Santo. COMDEVIT: sete municípios da Região Metropolitana da Grande Vitória. " + METRO_SOURCE,
        "DNIT. Obras da BR-447/ES e acesso ao Porto de Capuaba (2026). " + BR447_SOURCE,
        "DNIT. Acervo histórico SNV 2020–2025; versões e hashes em docs/METODOLOGIA_E_FONTES.md. https://servicos.dnit.gov.br/dnitcloud/index.php/s/oTpPRmYs5AAdiNr",
        "SNTT/LabTrans. VEV a preços de janeiro de 2022. https://www.gov.br/transportes/pt-br/assuntos/transporte-terrestre/copy_of__SNTT__Produto_1.D.1_21112022.pdf",
        f"IBGE/SIDRA. IPCA, tabela 1737, variável 2266, janeiro de 2022 e {vev_rec['data_base_destino']}. {vev_rec['fonte_indice']}",
        "ABNT. NBR 5101:2024: Iluminação viária — Procedimentos. 4. ed., versão corrigida 2. Rio de Janeiro: ABNT, 2024. Referência normativa. Conformidade não demonstrada."
        ])
    evidence_lines = []
    for key, label in (
        ("data_divulgacao", "Data da apresentação"), ("formato_apresentacao", "Formato da apresentação"),
        ("publicacao_linkedin", "Link da publicação no LinkedIn"), ("video_demonstrativo", "Link do vídeo demonstrativo"),
        ("github", "Link do repositório GitHub"), ("streamlit", "Link do dashboard Streamlit"),
        ("publico_alcancado", "Público alcançado"),
        ("participantes_registrados", "Participantes registrados"), ("feedback_voluntario", "Feedback recebido"),
        ("devolutivas", "Devolutivas recebidas"),
    ):
        value = evidence.get(key)
        display = str(value).strip() if value is not None else ""
        evidence_lines.append(f"{label}: {display or 'Pendente de comprovação'}")
    for key, label in (("sintese_interacoes", "Síntese das interações"),
                       ("resultados_apresentacao", "Resultados da apresentação"), ("fotos", "Fotos")):
        if evidence.get(key):
            evidence_lines.append(f"{label}: {evidence[key]}")
    section("15. Evidências da atividade extensionista", evidence_lines, keep=True)

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(1.7 * cm, 1.0 * cm, "Iluminar para Proteger | Estudo de Caso Vila Velha (ES)")
        canvas.drawRightString(A4[0] - 1.7 * cm, 1.0 * cm, f"Página {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
