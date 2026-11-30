"""V3 documental. O cruzamento conserva a granularidade da ocorrência PRF."""
from functools import lru_cache
from pathlib import Path
import json

import pandas as pd

from territorial_case import normalize_municipality

TITLE = "Auditoria Histórica da Infraestrutura de Iluminação"
RANKING_TITLE = "Ranking exploratório de gravidade noturna — segmentos para investigação"
V2_CONTEXT = ("Simulação hipotética V2, anterior à auditoria histórica V3. "
              "Os benefícios estimados pertencem ao exercício V2 e usam sua própria base PRF.")
V3_VPL = ("O VPL social fundamentado não é estimável. Faltam um efeito causal quantificado e evidências "
          "suficientes sobre a infraestrutura histórica.")
V3_CONCLUSION = ("No estudo-piloto de Vila Velha, a condição histórica da iluminação de cada um dos cinco segmentos "
                 "permanece insuficientemente documentada para indicar uma intervenção específica. "
                 "O levantamento de campo deve verificar inventário, operação e fotometria. "
                 "O pré-dimensionamento solar V2 permanece como alternativa tecnológica conceitual.")
B_CRITERIA = ("B requer plena noite e pelo menos um destes sinais PRF: iluminação deficiente, reação tardia, "
              "ausência de reação, ultrapassagem ou atropelamento. C exige evidência específica revisada, "
              "posição SNV plausível e efeito causal quantificado sob hipótese explícita.")
UNKNOWN = "Desconhecida"
INCONCLUSIVE = "Sem avaliação conclusiva"
PRESENCE = "Presença documentada"
ABSENCE = "Ausência documentada"
LATER = "Instalação ou alteração posterior"
DEFICIENT = "Deficiência documentada"
COMPLIANT = "Conformidade técnica documentada"
SPECIFIC = "Evidência específica de limitação de visibilidade"
POTENTIAL = "Fator potencialmente compatível, sem comprovação"
INDEPENDENT = "Evidência de causa independente da iluminação"
INDETERMINATE = "Indeterminado"
PRIORITY = ((101, 310, 312), (101, 312, 314), (101, 314, 316), (447, 12, 14), (447, 14, 16))


@lru_cache(maxsize=1)
def catalog():
    path = Path(__file__).with_name("assets") / "iluminacao_historica_v3.json"
    return json.loads(path.read_text(encoding="utf-8"))


def numeric(series):
    return pd.to_numeric(series.astype(str).str.replace(",", ".", regex=False), errors="coerce")


def priority_records(data):
    if not {"uf", "br", "km"}.issubset(data):
        return data.iloc[:0]
    br, km = numeric(data["br"]), numeric(data["km"])
    match = pd.Series(False, index=data.index)
    for highway, start, end in PRIORITY:
        match |= br.eq(highway) & km.between(start, end, inclusive="left")
    return data.loc[data["uf"].eq("ES") & match]


def _id(value):
    s = str(value)
    return s[:-2] if s.endswith(".0") else s


def _minute(value):
    parts = str(value).split(":")
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        return None
    return hour * 60 + minute if 0 <= hour < 24 and 0 <= minute < 60 else None


def infrastructure_match(event, entries, snv_plausible):
    """Documentos pontuais e períodos de campanha não valem como vigência."""
    compatible, later, overlapping = [], [], []
    event_day = pd.to_datetime(event.get("data"), errors="coerce")
    for item in entries:
        if item["br"] != event["br"] or item["uf"] != event["uf"]:
            continue
        start, end, km = item.get("km_inicio"), item.get("km_fim"), event["km"]
        if start is None or end is None or not start <= km <= end:
            continue
        overlapping.append(item)
        # A ficha de uma passarela ou marginal não caracteriza a pista principal.
        if not snv_plausible or not item.get("pista_principal") or not item.get("sentido") or pd.isna(event_day):
            continue
        if item["sentido"] != "Ambos" and item["sentido"] != event.get("sentido"):
            continue
        effective = pd.to_datetime(item.get("vigencia_inicio"), errors="coerce")
        expires = pd.to_datetime(item.get("vigencia_fim"), errors="coerce")
        if pd.notna(effective) and item.get("instalacao_comprovada") and event_day < effective:
            later.append(item)
        elif pd.notna(effective) and pd.notna(expires) and effective <= event_day <= expires:
            if item.get("hora_inicio") or item.get("hora_fim"):
                minute = _minute(event.get("horario"))
                opening, closing = _minute(item.get("hora_inicio")), _minute(item.get("hora_fim"))
                if None in (minute, opening, closing) or not (
                    opening <= minute <= closing if opening <= closing else minute >= opening or minute <= closing
                ):
                    continue
            if item.get("classe") in (PRESENCE, ABSENCE):
                compatible.append(item)
    classes = {item["classe"] for item in compatible}
    if len(classes) == 1:
        qualities = {item.get("qualidade", INCONCLUSIVE) for item in compatible}
        quality = qualities.pop() if len(qualities) == 1 else INCONCLUSIVE
        return classes.pop(), quality, "Fonte específica com vigência e pista compatíveis", compatible
    if classes:
        return UNKNOWN, INCONCLUSIVE, "Fontes contemporâneas conflitantes", compatible
    if later:
        return LATER, INCONCLUSIVE, "Alteração posterior não descreve a condição anterior", later
    return UNKNOWN, INCONCLUSIVE, ("Sem vigência/pista compatível" if overlapping else "Sem cobertura espacial no inventário piloto"), overlapping


def audit_occurrences(data, causes=None, snv=None):
    if data.empty or not {"id", "uf", "br", "km"}.issubset(data):
        return pd.DataFrame()
    base = data.dropna(subset=["id"]).drop_duplicates("id")
    entries = catalog()
    related = {}
    if causes is not None and {"id", "causa_acidente"}.issubset(causes):
        selected = causes.loc[causes["id"].isin(base["id"]), ["id", "causa_acidente"]].dropna().drop_duplicates()
        related = {_id(key): sorted(set(values.astype(str))) for key, values in
                   selected.groupby("id", observed=True)["causa_acidente"]}
    history = {} if snv is None or snv.empty else snv.assign(id=snv["id"].map(_id)).drop_duplicates("id").set_index("id").to_dict("index")
    news = {item["id"]: item for item in entries["noticias"]}
    reviews = {item["id"]: item for item in entries.get("revisoes_tecnicas", [])
               if item.get("revisada") and item.get("justificativa") and item.get("fonte") in entries["fontes"]}
    result = []
    for row in base.assign(km=numeric(base["km"]), br=numeric(base["br"])).to_dict("records"):
        key = _id(row["id"])
        factors = related.get(key, [])
        normalized = normalize_municipality(" ".join(factors)).lower()
        kind = normalize_municipality(row.get("tipo_acidente", "")).lower()
        hist = history.get(key, {})
        day = str(row.get("data_inversa", ""))[:10]
        event = dict(id=key, data=day, horario=str(row.get("horario", "")), uf=row["uf"], br=row["br"],
                     km=row["km"], municipio=row.get("municipio"), sentido=row.get("sentido_via"),
                     pista=row.get("tipo_pista"), latitude=row.get("latitude"), longitude=row.get("longitude"),
                     tipo=row.get("tipo_acidente"), fase=row.get("fase_dia_oficial", row.get("fase_dia")),
                     meteorologia=row.get("condicao_metereologica"), fatores=" | ".join(factors),
                     mortos=row.get("mortos", 0), feridos_graves=row.get("feridos_graves", 0),
                     feridos_leves=row.get("feridos_leves", 0), total_feridos=row.get("total_feridos"),
                     versao_snv=hist.get("versao_snv"),
                     localizacao_snv=hist.get("status_localizacao", "Não avaliada"),
                     justificativa_snv=hist.get("justificativa"))
        plausible = str(event["localizacao_snv"]).startswith("Correspondência espacial plausível")
        infrastructure, quality, reason, matches = infrastructure_match(event, entries["inventario"], plausible)
        if "iluminacao deficiente" in normalized:
            relation = SPECIFIC
        elif any(word in normalized for word in ("reacao tardia", "ausencia de reacao", "ultrapassagem")) or "atropelamento" in kind:
            relation = POTENTIAL
        else:
            relation = INDETERMINATE
        review = reviews.get(key, {})
        if review.get("data") != day:
            review = {}
        if review.get("relacao") in (INDEPENDENT, SPECIFIC):
            relation = review["relacao"]
        item = news.get(key)
        source, confidence = "", ""
        if item and day == item["data"] and item["br"] == event["br"] and item["mortos"] == event["mortos"] and item["tipo"] in kind:
            time, other_time = _minute(event["horario"]), _minute(item["hora"])
            if time is not None and other_time is not None and abs(time - other_time) <= 15:
                if item["km"] is None:
                    source, confidence = item["fonte"], "Candidata — km não publicado"
                elif round(abs(item["km"] - event["km"]), 6) <= .2:
                    source = item["fonte"]
                    confidence = ("Candidata — divergência documental" if item.get("divergencia")
                                  else "Alta — data, hora, BR, km, dinâmica e óbito compatíveis")
        weather = normalize_municipality(event["meteorologia"]).lower()
        recorded_light = " | ".join(factor for factor in factors if "iluminacao" in normalize_municipality(factor).lower())
        is_b = event["fase"] == "Plena Noite" and relation in (SPECIFIC, POTENTIAL)
        is_c = bool(is_b and relation == SPECIFIC and plausible and review.get("contrafactual_validado")
                    and review.get("hipotese") and type(review.get("reducao")) in (int, float)
                    and 0 < review["reducao"] <= 1)
        name, url, published, news_note = entries["fontes"].get(source, ("", "", "", ""))
        signals = [factor for factor in factors if any(word in normalize_municipality(factor).lower()
                   for word in ("iluminacao deficiente", "reacao tardia", "ausencia de reacao", "ultrapassagem"))]
        if "atropelamento" in kind:
            signals.append(event["tipo"])
        favorable = " | ".join(dict.fromkeys(signals))
        alternative = " | ".join(factor for factor in factors if factor not in signals)
        event.update(infraestrutura=infrastructure, qualidade=quality, relacao=relation,
                     iluminacao_registrada_prf=recorded_light or "Sem fator de iluminação registrado nos dados PRF",
                     nota_relacao="Fator específico registrado pela PRF, sem laudo causal ou fotometria." if recorded_light else "",
                     cobertura=reason, fontes_infraestrutura=", ".join(dict.fromkeys(x["fonte"] for x in matches)),
                     clima="Neblina" if "neblina" in weather or "nevoeiro" in weather else
                           "Chuva" if "chuva" in weather or "garoa" in weather else "",
                     fonte_noticia=source, noticia=name, noticia_url=url, noticia_publicacao=published,
                     noticia_data_evento=item["data"] if source else "", nota_noticia=news_note, confianca_noticia=confidence,
                     fonte_revisao=review.get("fonte", ""), justificativa_revisao=review.get("justificativa", ""),
                     universo_a=True, universo_b=is_b, universo_c=is_c,
                     classificacao="A/B/C" if is_c else "A/B" if is_b else "A",
                     justificativa_b=(f"Plena Noite. Sinais de triagem: {favorable}." if is_b else
                                      "Fora da fase Plena Noite ou sem sinais compatíveis na classificação atual."),
                     justificativa_c=("Efeito específico revisado sob hipótese explícita." if is_c else
                                      "Sem efeito causal específico quantificado e validado para esta ocorrência."),
                     evidencias_favoraveis=favorable or "Nenhum sinal de triagem identificado",
                     evidencias_contrarias=("Mecanismos concorrentes registrados: " + alternative + ". " if alternative else "")
                         + (item.get("divergencia", "") if source else "")
                         or "Sem contraprova luminotécnica documentada",
                     evidencias_insuficientes=f"{reason}. {quality}.")
        result.append(event)
    return pd.DataFrame(result)


def segment_findings(audit):
    rows = []
    for road, start, end in PRIORITY:
        selected = audit.loc[audit["br"].eq(road) & audit["km"].between(start, end, inclusive="left")] if not audit.empty else audit
        definite = set(selected["infraestrutura"]) if len(selected) else set()
        quality = set(selected["qualidade"]) if len(selected) else set()
        if quality == {DEFICIENT}:
            action = "Estudar reforço ou modernização"
        elif quality == {COMPLIANT}:
            action = "Investigar outros mecanismos de segurança"
        elif definite == {ABSENCE}:
            action = "Estudar implantação de iluminação"
        else:
            action = "Levantar infraestrutura e fotometria antes de orçar"
        rows.append({"Segmento": f"BR-{road}/ES km {start}–{end}", "Ocorrências": len(selected),
                     "Infraestrutura": ", ".join(sorted(definite)) or UNKNOWN,
                     "Qualidade luminotécnica": ", ".join(sorted(quality)) or INCONCLUSIVE, "Encaminhamento": action})
    return pd.DataFrame(rows)


def infrastructure_matrix():
    """Cobertura documental por segmento e ano, independente dos filtros de acidentes."""
    entries = catalog()
    rows = []
    for road, start, end in PRIORITY:
        for year in range(2021, 2026):
            sources = ("snv",)
            limitation = "SNV documenta geometria; nenhuma ficha operacional aplicável localizada."
            km_compatible = "Indeterminado"
            compatible = []
            if road == 101 and year >= 2023:
                sources += (f"antt{year % 100}",)
                if year == 2023:
                    limitation = "A publicação anual agrega pontos e não os localiza no segmento."
                else:
                    limitation = "Os pontos inventariados mais próximos (309,2 e 320,8) ficam fora do segmento."
                    km_compatible = "Não"
            elif road == 447 and year == 2023:
                sources += ("cariacica", "dnit447")
                limitation = "O comunicado municipal registra obras LED em Cariacica. Faltam km, pista e energização."
            # Uma ficha pontual nunca caracteriza o segmento/ano inteiro.
            for item in entries["inventario"]:
                if item["br"] != road or item["uf"] != "ES" or not item.get("pista_principal"):
                    continue
                if (item.get("sentido") != "Ambos" or item.get("km_inicio") is None or item.get("km_fim") is None
                        or item["km_inicio"] > start or item["km_fim"] < end):
                    continue
                beginning, ending = str(item.get("vigencia_inicio", "")), str(item.get("vigencia_fim", ""))
                if (beginning and ending and beginning <= f"{year}-01-01" and ending >= f"{year}-12-31"
                        and item.get("classe") in (PRESENCE, ABSENCE) and not (item.get("hora_inicio") or item.get("hora_fim"))):
                    compatible.append(item)
            item = compatible[0] if len(compatible) == 1 else {}
            if compatible:
                sources += tuple(dict.fromkeys(doc["fonte"] for doc in compatible if doc["fonte"] not in sources))
                limitation = ("Documento cobre o segmento, ambos os sentidos e o ano." if item
                              else "Mais de uma ficha anual aplicável; reconciliação documental necessária.")
            refs = {code: entries["fontes"][code] for code in sources}
            pages = {"antt23": "pp. 9, 11–12, 14", "antt24": "pp. 14–16", "antt25": "pp. 11–12",
                     "snv": "acervo de versões"}
            if item.get("referencia"):
                pages[item["fonte"]] = item["referencia"]
            rows.append(dict(segmento=f"BR-{road}/ES km {start}–{end}", ano=year,
                             situacao=item.get("classe", UNKNOWN),
                             implantacao=item.get("data_implantacao"), operacao=item.get("data_operacao"),
                             manutencao=item.get("data_manutencao"), tecnologia=item.get("tecnologia"),
                             potencia_w=item.get("potencia_w"), quantidade_luminarias=item.get("luminarias"),
                             funcionamento=item.get("funcionamento"),
                             fontes=" | ".join(ref[0] for ref in refs.values()),
                             paginas=" | ".join(f"{ref[0]}: {pages.get(code, 'comunicado web')}" for code, ref in refs.items()),
                             urls=" | ".join(ref[1] for ref in refs.values()), codigos_fontes=",".join(sources),
                             br_uf="Sim, como referência documental", km="Sim" if item else km_compatible,
                             pista="Sim" if item else "Indeterminada", sentido="Ambos" if item else "Indeterminado",
                             periodo="Ano completo comprovado" if item else "Operação no ano não demonstrada",
                             confianca="Documentada no escopo da ficha" if item else "Sem confirmação para a pista",
                             limitacao=limitation))
    return pd.DataFrame(rows)


def candidate_cases(audit):
    if audit.empty:
        return audit
    return audit.loc[audit.universo_b].sort_values(["data", "horario", "id"])


def report_lines(audit):
    if audit.empty:
        count = "O recorte carregado não contém ocorrências no corredor piloto."
    else:
        fatal = audit.loc[audit["fase"].eq("Plena Noite") & audit["mortos"].gt(0)]
        confirmed = fatal.loc[fatal["confianca_noticia"].str.startswith("Alta"), "id"].tolist()
        count = (f"Estudo-piloto de Vila Velha: {len(audit)} ocorrências (A no piloto), "
                 f"{int(audit['universo_b'].sum())} candidatas (B), {int(audit['universo_c'].sum())} elegíveis ao contrafactual específico (C). "
                 f"Fatais em plena noite: {len(fatal)}. Correspondências de notícias com confiança alta: {', '.join(confirmed) or 'nenhuma'}. "
                 f"Infraestrutura desconhecida: {int(audit['infraestrutura'].eq(UNKNOWN).sum())}.")
    return [
        count,
        "ANTT/Eco101 2023–2025: as tabelas de 2024 e 2025 documentam instalações em 309,2 e 320,8, fora de 310–316. "
        "Em 2023, o resumo público não permite atribuir os pontos ao piloto. Cariacica anunciou obras LED na BR-447 em 21/12/2023, sem km ou energização confirmados.",
        "A versão histórica SNV oferece triagem espacial, não inventário de luminárias. Omissão no inventário, falta de fichas e falta de prova de iluminação são condições distintas de ausência documentada. "
        "Registro PRF de iluminação deficiente é evidência relatada na ocorrência, sem validação fotométrica nem prova causal.",
        B_CRITERIA,
        V3_VPL + " A investigação documental abrange somente o piloto de Vila Velha. Os segmentos do ranking nacional permanecem no universo exploratório.",
    ]


def pilot_audit(data, causes=None, snv=None):
    from territorial_case import territorial_audit
    from territorial_historical_audit import audit_historical_positions

    subset = priority_records(data)
    if subset.empty:
        return pd.DataFrame()
    geography = territorial_audit(subset)
    if geography.empty:
        return pd.DataFrame()
    subset = subset.loc[geography.index[geography["vila_elegivel"]]]
    if snv is None and not subset.empty:
        snv = audit_historical_positions(subset)
    return audit_occurrences(subset, causes, snv)


def append_report(story, data, causes, heading, body, snv=None, *, include_empty=True):
    from xml.sax.saxutils import escape, quoteattr
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import CondPageBreak, Paragraph, Table, TableStyle

    audit = pilot_audit(data, causes, snv)
    if audit.empty and not include_empty:
        return False
    story.append(Paragraph(TITLE, heading))
    story.extend(Paragraph(escape(line), body) for line in report_lines(audit))
    compact = ParagraphStyle("V3AuditCell", parent=body, fontName="Helvetica", fontSize=8,
                             leading=10.5, spaceBefore=0, spaceAfter=0)

    def source_link(code):
        name, url, *_ = catalog()["fontes"][code]
        return f'<link href={quoteattr(url)} color="#1769aa">{escape(name)}</link>'

    def add_table(headings, rows, widths):
        content = [[Paragraph(f"<b>{name}</b>", compact) for name in headings]]
        content.extend([Paragraph(value, compact) for value in row] for row in rows)
        table = Table(content, colWidths=widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, 0), .5, colors.HexColor("#93A9C3")),
        ]))
        story.append(table)

    matrix = infrastructure_matrix()
    story.append(CondPageBreak(145))
    story.append(Paragraph("Matriz histórica de iluminação por trecho e ano", heading))
    story.append(Paragraph("ND = dados não documentados para o trecho e o ano. A malha SNV indica a rodovia e o km de referência. "
                           "A operação, a pista e o sentido requerem ficha própria.", body))
    add_table(["Segmento", "Ano", "Situação", "Fontes, compatibilidade e limitações"],
              ((escape(row.segmento), str(row.ano), escape(row.situacao),
                " · ".join(source_link(code) for code in row.codigos_fontes.split(","))
                + f"<br/>{escape(row.paginas)}. {escape(row.limitacao)}<br/>"
                  f"Km: {escape(row.km.lower())}. Pista: {escape(row.pista.lower())}. Sentido: {escape(row.sentido.lower())}. "
                  f"{escape(row.periodo)}. {escape(row.confianca)}.<br/>"
                  + escape(" · ".join(f"{label}: {value if pd.notna(value) else 'ND'}" for label, value in (
                      ("Impl.", row.implantacao), ("Oper.", row.operacao), ("Manut.", row.manutencao),
                      ("Tecnologia", row.tecnologia), ("W", row.potencia_w), ("Qtd.", row.quantidade_luminarias),
                      ("Funcionamento", row.funcionamento))))
               ) for row in matrix.itertuples()), [89, 35, 76, 272])
    candidates = candidate_cases(audit)
    if candidates.empty:
        return True
    story.append(CondPageBreak(145))
    story.append(Paragraph("Ocorrências candidatas à investigação (B)", heading))
    story.append(Paragraph("Fatores aparecem com a nomenclatura PRF. Evidências favoráveis sustentam a triagem; os mecanismos concorrentes "
                           "preservam outras explicações. C exige efeito causal específico, ausente nos casos abaixo. "
                           "M/G/L = mortos, feridos graves e feridos leves.", body))
    rows = []
    for row in candidates.itertuples():
        km_text = f"{row.km:g}".replace(".", ",")
        location = f"PRF {row.id}<br/>{row.data} · {row.horario}<br/>BR-{row.br:g} km {km_text}"
        observation = f"{row.municipio} · {row.fase} · {row.tipo} · {row.meteorologia}"
        victims = "/".join(str(int(value)) if pd.notna(value) else "ND"
                           for value in (row.mortos, row.feridos_graves, row.feridos_leves))
        evidence = (f"<b>{row.classificacao}</b>. {escape(row.justificativa_b)}<br/>"
                    f"{escape(row.evidencias_contrarias)}<br/>{escape(row.evidencias_insuficientes)}")
        if row.fonte_noticia:
            evidence += (f"<br/>{source_link(row.fonte_noticia)} ({row.noticia_publicacao}). "
                         f"{escape(row.confianca_noticia)}. {escape(row.nota_noticia)}")
        factors_text = escape(row.fatores or "Sem fator informado.")
        rows.append((location, f"{escape(observation)}<br/>M/G/L: {victims}.<br/>{factors_text}", evidence))
    add_table(["Ocorrência", "Registro e fatores PRF", "Triagem e evidências"], rows, [96, 163, 213])
    return True
