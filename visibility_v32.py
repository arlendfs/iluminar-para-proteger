"""Triage MPMV, evidências territoriais e economia condicional V3.2."""
import json
from functools import lru_cache
from pathlib import Path

import pandas as pd

from historical_lighting import numeric
from solar_v2 import IPCA_REFERENCE, REDUCTIONS, SOURCE_VEV, SocialAssumptions, social_cashflow
from territorial_case import normalize_municipality
from visibility_rules_v32 import CAUSES, CLASSES, DEFAULT_UNIVERSE, PRECEDENCE, TYPES, UNIVERSES, VERSION

NARRATIVE = ("As evidências observacionais, os mecanismos físicos de percepção visual e os resultados publicados na literatura "
             "sustentam a iluminação adequada como medida preventiva complementar. A investigação territorial orienta a priorização "
             "de intervenções e a análise socioeconômica de cenários, cuja eficácia local deverá ser mensurada após validação técnica "
             "e eventual implantação.")
MECHANISM = ("Visibilidade pode antecipar a percepção de pedestres, animais, obstáculos, veículos, curvas e limites da pista, "
             "aumentando o tempo para decidir, frear ou corrigir manobras. Em ultrapassagens, pode favorecer a avaliação de distâncias, "
             "trajetórias e interrupção segura. Álcool, velocidade, distração e sono continuam como mecanismos concorrentes. "
             "Distância física de frenagem depende da velocidade e da aderência. Considerar chuva, neblina, contraste, "
             "luminância, uniformidade, ofuscamento e geometria. Potência elétrica e luz diurna têm significado distinto.")
BENEFITS = ("Possíveis benefícios complementares incluem visibilidade de pedestres e ciclistas, travessias, mobilidade noturna, "
            "identificação de obstáculos, percepção de segurança e prevenção patrimonial. Welsh et al. observaram redução agregada "
            "de 14% em crimes totais nas áreas tratadas. O resultado para crimes violentos não foi significativo. "
            "Benefícios criminais ficam fora do VPL.")
METHOD = ("A MPMV é exploratória e sem validação preditiva externa. Prioridade A > B > D > C > E. D identifica mecanismos "
          "moderados com fator concorrente; os sinais diretos e elevados mantêm precedência. Uma classe principal por ID. "
          "As associações secundárias podem se sobrepor. As classes não são probabilidades nem CMFs. "
          "Fase do dia, condição histórica, hipótese de intervenção, evidência externa e causalidade local são informações distintas.")
ECONOMIC_METHODS = {
    "A — VEV e componentes incrementais": "VEV por óbito; atendimento médico de feridos e custos institucionais/patrimoniais por ocorrência. Exclui perda de produção, custo integral e dano a veículos sem apuração específica.",
    "B — Custos integrais por acidente": "Ipea por categoria mutuamente exclusiva: fatal, não fatal com feridos, sem vítimas. Inclui os componentes agregados da fonte e exclui VEV e valores por pessoa.",
}
IPCA_201412 = 4059.86
SOURCE_IPCA = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/201412,202201,202610?formato=json"
SOURCE_IPEA_INTEGRAL = "https://repositorio.ipea.gov.br/bitstream/11058/7456/1/RP_Estimativa_2015.pdf"
SOURCE_IPEA_COMPONENTS = "https://www.icict.fiocruz.br/sites/www.icict.fiocruz.br/files/IPEA%202015_relatorio_acidentes_transito.pdf"
SOURCE_PRF = "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf"
BIBLIOGRAPHY = {
    "FHWA · Proven Safety Countermeasures: Lighting":
        "Federal Highway Administration. Proven Safety Countermeasures: Lighting. FHWA-SA-21-050, 2021.",
    "FHWA · Nighttime Visibility for Safety":
        "Federal Highway Administration. Every Day Counts (EDC-7): Nighttime Visibility for Safety. Ciclo 2023–2024.",
    "Beyer e Ker · Revisão Cochrane CD004728":
        "Beyer, Fiona R.; Ker, Katharine. Street lighting for preventing road traffic injuries. Cochrane Database of "
        "Systematic Reviews, n. 1, CD004728, 2009. DOI 10.1002/14651858.CD004728.pub2.",
    "FHWA · Lighting Handbook: Policy and Guidance":
        "Federal Highway Administration. FHWA Lighting Handbook. Policy and Guidance. 2012.",
    "FHWA · Lighting Handbook":
        "Gibbons, Ronald; McLean, Don; Lutkevich, Paul J.; Bhagavathula, Rajaram; Keith, David. "
        "2023 FHWA Lighting Handbook. FHWA Office of Safety, FHWA-SA-23-004, 2023.",
    "Welsh, Farrington e Douglas · Revisão de prevenção criminal":
        "Welsh, Brandon C.; Farrington, David P.; Douglas, Stephen. The impact and policy relevance of street lighting for "
        "crime prevention: A systematic review based on a half-century of evaluation research. Criminology & Public Policy, "
        "21(3), 739–765, 2022. DOI 10.1111/1745-9133.12585.",
    "FHWA · Referência HSM / CMF 192":
        "Federal Highway Administration. FHWA Lighting Handbook. Federal Guidance and Recommendations, seção 2. 2012.",
}
DATA_REFERENCES = (
    ("Carvalho, Carlos Henrique Ribeiro de (coord.). Acidentes de trânsito nas rodovias federais brasileiras: "
     "caracterização, tendências e custos para a sociedade. Brasília: Ipea/PRF, 2015. Tabelas 6A e 6C.",
     SOURCE_IPEA_COMPONENTS),
    ("Carvalho, Carlos Henrique Ribeiro de (coord.). Estimativa dos custos dos acidentes de trânsito no Brasil com base na "
     "atualização simplificada das pesquisas anteriores do Ipea. Brasília: Ipea, 2015. Tabela 3.", SOURCE_IPEA_INTEGRAL),
    ("SNTT; LabTrans/UFSC. Produto 1.D.1: Metodologia da modelagem financeira para exploração dos serviços de transporte "
     "ferroviário de passageiros dos trechos prioritários selecionados. Novembro de 2022. VEV de janeiro de 2022.", SOURCE_VEV),
    ("Instituto Brasileiro de Geografia e Estatística. IPCA: número-índice. SIDRA, tabela 1737, variável 2266.", SOURCE_IPCA),
    ("Polícia Rodoviária Federal. Dados Abertos da PRF: acidentes agrupados por ocorrência e por pessoa. "
     "Extrações da série indicada no relatório.", SOURCE_PRF),
)
# Dez/2014. Soma pré-hospitalar, hospitalar e pós-hospitalar, na ordem não fatal, fatal.
MEDICAL = {"feridos_graves": (77117.34, 63393.39), "feridos_leves": (6629.44, 6987.00)}
CATEGORIES = ("fatais", "nao_fatais", "sem_vitimas")
INTEGRAL = dict(zip(CATEGORIES, (664821.46, 96747.79, 23498.77)))
INCREMENTAL = dict(zip(CATEGORIES, (653.06, 338.33, 453.35)))
OUTCOMES = ("mortos", "feridos_graves", "feridos_leves", *CATEGORIES)
OUTCOME_NAMES = dict(mortos="Óbitos", feridos_graves="Feridos graves", feridos_leves="Feridos leves",
                     fatais="Acidentes fatais", nao_fatais="Não fatais com feridos", sem_vitimas="Sem vítimas")
PILOT_CENTER = 311.95
PILOT_LENGTHS = (200, 500, 1000, 2000)
INTERVENTIONS = {
    "Postes solares novos": "Unidade instalada pelo cenário modular V3.1. Mobilização central é destacada do custo variável.",
    "Reforço localizado": "Pontos existentes e lacunas fotométricas a inventariar.",
    "Modernização": "Quantidade de pontos, rede, ativos aproveitáveis e substituições a cotar.",
    "Recuperação de luminárias": "Vistoria de ativos, alimentação, falhas e peças necessárias.",
    "Iluminação de travessias": "Local, geometria, fluxo e iluminação vertical na travessia.",
    "Iluminação convencional em rede": "Alimentação, extensão de rede, conexão, demanda e energia a orçar.",
}


def _norm(value):
    return normalize_municipality(value).lower().strip()


CAUSE_CODES = {_norm(text): cls for cls, words in CAUSES.items() for text in words}
TYPE_CODES = {_norm(text): cls for cls, words in TYPES.items() for text in words}


def classify(data, causes=None, *, include_factors=False):
    columns = ["id", "uf", "municipio", "br", "km", "data_inversa", "ano", "fase_dia_oficial",
               "condicao_metereologica", "tipo_acidente", "mortos", "feridos_graves", "feridos_leves",
               "classificacao_acidente"]
    out = pd.DataFrame({column: data[column] if column in data else float("nan") for column in columns},
                       index=data.index, copy=False)
    ids = out["id"]
    if ids.hasnans or not ids.is_unique:
        out = out.loc[ids.notna() & ~ids.duplicated()]
    out.index = pd.Index(out.pop("id"), name="id")
    kinds = {x: TYPE_CODES.get(_norm(x), "") for x in out.tipo_acidente.dropna().unique()}
    kind = out.tipo_acidente.map(kinds).astype("string").fillna("")
    if causes is None or not {"id", "causa_acidente"}.issubset(causes):
        factors = pd.DataFrame(columns=["id", "causa_acidente"])
    else:
        factors = causes.loc[causes.id.isin(out.index), ["id", "causa_acidente"]].dropna()
    # Map the observed vocabulary once, then aggregate by accident ID.
    mapping = {x: CAUSE_CODES.get(_norm(x), "") for x in factors.causa_acidente.unique()}
    mapped = factors.causa_acidente.map(mapping).astype("string").fillna("")
    for cls in CLASSES:
        hit = out.index.isin(factors.loc[mapped.eq(cls), "id"])
        if cls == "B":
            hit = hit | kind.eq(cls).to_numpy()
        if cls == "C":
            # A collision type alone cannot override isolated sleep/mechanical evidence.
            hit = hit | (kind.eq(cls) & ~out.index.isin(factors.loc[mapped.eq("E"), "id"])).to_numpy()
        out[f"sinal_{cls}"] = hit
    out["sinal_D"] &= out[["sinal_A", "sinal_B", "sinal_C"]].any(axis=1)
    out["classe"] = "E"
    for cls in reversed(PRECEDENCE[:-1]):
        out.loc[out[f"sinal_{cls}"], "classe"] = cls
    out["classe"] = pd.Categorical(out.classe, categories=list(CLASSES), ordered=True)
    for name in OUTCOMES[:3]:
        out[name] = pd.to_numeric(out[name], errors="coerce").clip(lower=0)
    out["fatais"] = out.mortos.gt(0)
    injuries = out.feridos_graves.fillna(0) + out.feridos_leves.fillna(0)
    out["nao_fatais"] = out.mortos.eq(0) & injuries.gt(0)
    out["sem_vitimas"] = (out.mortos.eq(0) & out.feridos_graves.eq(0) & out.feridos_leves.eq(0))
    out["gravidade_indeterminada"] = ~out[list(CATEGORIES)].any(axis=1)
    out["total_nao_fatais"] = out.nao_fatais | out.sem_vitimas
    if include_factors:
        out["fatores_prf"] = factors.drop_duplicates().groupby("id", observed=True).causa_acidente.agg(" | ".join)
        out["justificativa"] = out["classe"].map(dict(A="Fator literal Iluminação deficiente",
            B="Tipo ou fator PRF de reconhecimento antecipado", C="Manobra ou tipo com mecanismo visual plausível",
            D="Mecanismo visual e fator concorrente documentados", E="Mecanismo limitado ou indeterminado"))
    return out


def summary(classified):
    result = classified.groupby("classe", observed=False).agg(
        ocorrencias=("classe", "size"), **{key: (key, "sum") for key in (*OUTCOMES, "total_nao_fatais", "gravidade_indeterminada")})
    return result.astype(int).reset_index()


def segment_filter(data, segments):
    if segments is None:
        return data
    if segments.empty:
        return data.iloc[:0]
    km, br = numeric(data.km), numeric(data.br)
    selected = pd.Series(False, index=data.index)
    for row in segments.itertuples():
        selected |= br.eq(float(row.br)) & data.uf.eq(row.uf) & km.between(row.km_inicio, row.km_fim, inclusive="left")
    return data.loc[selected]


def ranking(classified):
    br, km = numeric(classified.br), numeric(classified.km)
    sample = classified.loc[br.gt(0) & km.ge(0) & classified.fase_dia_oficial.eq("Plena Noite")].copy()
    sample["br"] = br
    sample["km_inicio"] = km.floordiv(2) * 2
    sample["candidatas"] = sample.classe.isin("A B C D".split())
    sample["obitos_candidatos"] = sample.mortos.where(sample.candidatas, 0).fillna(0)
    result = sample.groupby(["uf", "br", "km_inicio"], observed=True).agg(
        ocorrencias_noite=("classe", "size"), candidatas=("candidatas", "sum"),
        obitos_candidatos=("obitos_candidatos", "sum")).reset_index()
    return result.loc[result.candidatas.gt(0)].sort_values(["obitos_candidatos", "candidatas"], ascending=False)


def selected_universe(classified, data, causes, *, universe=DEFAULT_UNIVERSE, custom="ABCD", phases=("Plena Noite",)):
    if universe == "Legado V3.1":
        from territorial_science import mechanism_flags
        if causes is None:
            causes = pd.DataFrame(columns=["id", "causa_acidente"])
        flags = mechanism_flags(data, causes)
        idx = flags.index[flags[["Reação tardia", "Ausência de reação", "Ultrapassagem indevida"]].any(axis=1)]
        return classified.loc[classified.index.isin(idx) & classified.fase_dia_oficial.eq("Plena Noite")]
    if universe.startswith("Noturno integral"):
        return classified.loc[classified.fase_dia_oficial.eq("Plena Noite")]
    letters = custom if universe == "Seleção personalizada" else UNIVERSES[universe]
    return classified.loc[classified.classe.isin(list(letters)) & classified.fase_dia_oficial.isin(phases)]


def baseline_values(selected, mode, vev):
    ipca = IPCA_REFERENCE / IPCA_201412
    volume = {key: float(selected[key].sum()) for key in OUTCOMES}
    if mode.startswith("B"):
        return {key: volume[key] * unit * ipca for key, unit in INTEGRAL.items()}
    values = {"mortos": volume["mortos"] * vev}
    for key, (nonfatal, fatal) in MEDICAL.items():
        values[key] = float((selected[key].where(selected.nao_fatais, 0).sum() * nonfatal
                            + selected[key].where(selected.fatais, 0).sum() * fatal) * ipca)
    return values | {key: volume[key] * unit * ipca for key, unit in INCREMENTAL.items()}


def valuation_memory(selected, mode, assumptions, observed_years, rates):
    """Detail the same baseline components and annual rates used by projection."""
    from solar_v2 import vev_ipca_record

    assumptions = assumptions or SocialAssumptions()
    ipca = IPCA_REFERENCE / IPCA_201412
    annuity = sum((1 + assumptions.discount) ** -year for year in range(1, assumptions.horizon + 1))
    components = []
    if mode.startswith("A"):
        vev = vev_ipca_record()
        components.append(("VEV / óbito", "SNTT", "jan/2022", "mortos", vev["valor_original"],
                           assumptions.vev, selected.mortos.sum()))
        for key, (nonfatal, fatal) in MEDICAL.items():
            for name, unit in (("nao_fatais", nonfatal), ("fatais", fatal)):
                label = f"{OUTCOME_NAMES[key]} / pessoa, {'fatal' if name == 'fatais' else 'não fatal'}"
                components.append((label, "6A", "dez/2014", key, unit, unit * ipca,
                                   selected.loc[selected[name], key].sum()))
    values = INCREMENTAL if mode.startswith("A") else INTEGRAL
    for key, unit in values.items():
        components.append((f"{OUTCOME_NAMES[key]} / ocorrência", "6C" if mode.startswith("A") else "3",
                           "dez/2014", key, unit, unit * ipca, selected[key].sum()))
    rows = []
    for label, source, date, key, original, updated, count in components:
        rate = rates.get(key, 0)
        annual = updated * count * rate / observed_years
        rows.append((label, source, date, original, updated, int(count), rate, annual, annual * annuity))
    return rows


def pilot_windows(annotated, causes, settings, finance, assumptions, years, meters):
    """Evaluate each window from its own IDs, using the already classified recorte."""
    for length in dict.fromkeys((*PILOT_LENGTHS, meters)):
        portion, start, end = pilot_scope(annotated, length)
        costs = pilot_cost(length, "Postes solares novos", finance=finance)
        universe = settings.get("universe", DEFAULT_UNIVERSE)
        eligible = selected_universe(portion, portion.index.to_frame(index=False), causes, universe=universe,
                                     custom=settings.get("custom", "ABCD"), phases=settings.get("phases", ("Plena Noite",)))
        mode = settings.get("mode", next(iter(ECONOMIC_METHODS)))
        flows = scenarios(eligible, costs, years, mode, assumptions)
        yield length, start, end, portion, eligible, costs, flows


def projection(selected, *, costs, years_observed, mode, rates, assumptions=None):
    if not costs or not years_observed:
        return None
    assumptions = assumptions or SocialAssumptions()
    baseline = baseline_values(selected, mode, assumptions.vev)
    if any(not 0 <= rate <= 1 for rate in rates.values()):
        raise ValueError("Redução por desfecho deve estar entre zero e um")
    annual = {key: value * rates.get(key, 0) / years_observed for key, value in baseline.items()}
    result = social_cashflow(capex=costs["capex"], posts=1, observed_deaths=float(selected.mortos.sum()),
        years_observed=years_observed, effect=rates.get("mortos", 0) if mode.startswith("A") else 0,
        vev=assumptions.vev, discount=assumptions.discount, years=assumptions.horizon,
        maintenance_per_post=costs["opex"], battery_replacement_per_post=costs["replacement"],
        replacement_interval=assumptions.replacement_interval, first_replacement=assumptions.first_replacement,
        residual=assumptions.residual, annual_benefit_override=sum(annual.values()),
        baseline_annual_override=sum(baseline.values()) / years_observed)
    return result | {"by_outcome": annual, "cumulative_benefit": sum(annual.values()) * assumptions.horizon,
                     "discounted_benefit": result["npv"] + result["discounted_costs"]}


def scenarios(selected, costs, years, mode, assumptions=None, custom_rates=None):
    sets = [(name, dict.fromkeys(OUTCOMES, rate)) for name, rate in REDUCTIONS]
    if custom_rates is not None:
        sets.append(("Personalizado", custom_rates))
    rows = []
    for name, rates in sets:
        projected = projection(selected, costs=costs, years_observed=years, mode=mode,
                               rates=rates, assumptions=assumptions)
        if projected is not None:
            rows.append({"name": name, **projected})
    return rows


def pilot_scope(data, length_m, center=PILOT_CENTER):
    if not 0 < length_m <= 10_000:
        raise ValueError("Extensão do piloto fora de 0 a 10 km")
    start, end = round(center - length_m / 2000, 6), round(center + length_m / 2000, 6)
    km, br = numeric(data.km), numeric(data.br)
    within = data.uf.eq("ES") & br.eq(101) & km.between(start, end, inclusive="left")
    return data.loc[within], start, end


def pilot_cost(length_m, intervention, *, fixed=None, variable=None, opex=None, replacement=None, finance=None):
    from solar_v31 import MODULAR, equipment_design, maintenance_unit
    if intervention == next(iter(INTERVENTIONS)):
        finance = finance or {}
        equipment = finance.get("equipment_options", {})
        _, _, cost = equipment_design(MODULAR, length_m=length_m, spacing=finance.get("espacamento_m", 35),
                                      height=getattr(finance.get("scenario_v2"), "height_m", 8),
                                      hsp=(finance.get("energy_v2") or {}).get("hsp", 4.5),
                                      luminaires=finance.get("luminaires_per_pole", 1),
                                      rows=2 if finance.get("pole_layout") == "bilateral" else 1, options=equipment)
        posts = cost["posts"]
        factor = finance.get("cost_factor", 1)
        # Transporte/engenharia são reagrupados como uma mobilização única por piloto.
        fixed_ref = sum(row["preco"] for row in cost["components"] if row["componente"] in ("transporte", "engenharia")) * 1.15
        fixed = fixed_ref * factor if fixed is None else fixed
        variable = (cost["unit"] - fixed_ref) * factor if variable is None else variable
        opex = maintenance_unit(MODULAR, equipment) * posts * factor if opex is None else opex
        battery = next(row["preco"] for row in cost["components"] if row["componente"] == "bateria_lifepo4")
        replacement = battery * posts * factor if replacement is None else replacement
    elif fixed is None or variable is None or opex is None or replacement is None:
        return None
    else:
        posts = 0
    variable_total = variable * (posts if posts else length_m / 1000)
    return dict(capex=fixed + variable_total, opex=opex, replacement=replacement, fixed=fixed,
                variable_total=variable_total, posts=posts)


@lru_cache(maxsize=1)
def catalog():
    return json.loads((Path(__file__).with_name("assets") / "visibility_v32.json").read_text(encoding="utf-8"))


def evidence_for(data, *, municipality=None, km_range=None):
    if not {"uf", "municipio", "br", "km"}.issubset(data):
        return []
    entries = [item for item in catalog()["evidence"]
               if municipality is None or _norm(municipality) == _norm(item["municipality"])]
    if not entries or data.empty:
        return []
    road, position = numeric(data.br), numeric(data.km)
    names = data.municipio.map(_norm) if municipality is None else None
    matched = []
    for item in entries:
        valid = data.uf.eq(item["uf"]) & road.eq(item["br"])
        if names is not None:
            valid &= names.eq(_norm(item["municipality"]))
        subset = data.loc[valid]
        if subset.empty:
            continue
        km = position.loc[valid]
        lo, hi = km_range or (km.min(), km.max())
        if not ((item["km_start"] < hi if km_range else item["km_start"] <= hi) and item["km_end"] >= lo):
            continue
        if item["id_prf"]:
            match = subset.id.astype(str).str.replace(r"\.0$", "", regex=True).eq(item["id_prf"]).any()
        else:
            years = pd.to_numeric(subset.get("ano", pd.Series(dtype=int)), errors="coerce").dropna()
            match = years.empty or years.eq(int(item["event_date"][:4])).any()
        if match:
            matched.append(item)
    return matched


def years_in(data):
    return int(data["ano"].dropna().nunique()) if "ano" in data else 0


def finance_inputs(finance):
    if not finance:
        return None, None
    if "capex" in finance and finance.get("counterfactual"):
        return dict(capex=finance["capex"], opex=finance["manutencao_anual"],
                    replacement=finance["replacement_total"]), finance["assumptions"]
    if "capex" in finance and finance.get("postes"):
        from config import FINANCIAL_PARAMS
        return dict(capex=finance["capex"], opex=finance["manutencao_anual"],
                    replacement=finance["postes"] * FINANCIAL_PARAMS["custo_substituicao_bateria_un"]), SocialAssumptions(
                    discount=finance["taxa_desconto"], horizon=finance["horizonte_anos"],
                    replacement_interval=FINANCIAL_PARAMS["intervalo_substituicao_bateria_anos"],
                    first_replacement=FINANCIAL_PARAMS["intervalo_substituicao_bateria_anos"])
    package = finance.get("solar_v2")
    if not package:
        return None, None
    from config import FINANCIAL_PARAMS

    battery = next(row["preco"] for row in package["cost"]["components"] if row["componente"] == "bateria_lifepo4")
    return dict(capex=finance["investimento_total"], opex=package["social"]["annual_opex"],
                replacement=battery * package["cost_factor"] * finance["dimensionamento"]["total_postes"]), package["assumptions"]


def evaluate(classified, data, causes, settings, *, costs, assumptions, years):
    universe = settings.get("universe", DEFAULT_UNIVERSE)
    mode = settings.get("mode", next(iter(ECONOMIC_METHODS)))
    selected = selected_universe(classified, data, causes, universe=universe,
                                 custom=settings.get("custom", "ABCD"), phases=settings.get("phases", ("Plena Noite",)))
    legacy = selected_universe(classified, data, causes, universe="Legado V3.1")
    comparisons = scenarios(selected, costs, years, mode, assumptions, settings.get("rates"))
    return selected, legacy, comparisons, mode


def case_records(data, causes):
    from historical_lighting import audit_occurrences
    from territorial_historical_audit import audit_historical_positions

    ids = data.id.astype(str).str.replace(r"\.0$", "", regex=True)
    selected = data.loc[ids.isin(("522842", "686927"))]
    return audit_occurrences(selected, causes, audit_historical_positions(selected)) if not selected.empty else pd.DataFrame()


def append_linked_references(story, title, heading, body, entries):
    from xml.sax.saxutils import escape, quoteattr
    from reportlab.platypus import Paragraph

    story.append(Paragraph(escape(title), heading))
    for label, url in entries:
        story.append(Paragraph(f'<link href={quoteattr(url)} color="#1769aa">{escape(label)}</link>', body))


def report_section(story, data, causes, heading, body, *, settings, finance=None, segments=None, municipality=None, extension=False):
    """Build the current analysis once and return its executive summary."""
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import CondPageBreak, Paragraph
    from territorial_report_dynamic import report_table
    from xml.sax.saxutils import escape, quoteattr
    from ptbr_text import number_ptbr

    cell = ParagraphStyle("MPMVCell", parent=body, fontSize=7.5, leading=9, spaceAfter=0, splitLongWords=False)
    fmt = lambda value: number_ptbr(value, 2) if value is not None else "ND"
    count = lambda value: number_ptbr(value, 0)
    def paragraph(text):
        story.append(Paragraph(escape(text), body))
    def link(title, url, detail):
        story.append(Paragraph(f'<link href={quoteattr(url)} color="#1769aa">{escape(title)}</link> · {escape(detail)}', body))
    story.append(CondPageBreak(140))
    story.append(Paragraph("V3.2.1 · Matriz de Potencial de Mitigação por Visibilidade", heading))
    paragraph(METHOD)
    paragraph(MECHANISM)
    annotated = classify(data, causes)
    totals = summary(annotated).set_index("classe")
    executive = [
        f"A PRF registrou {count(len(annotated))} ocorrências e {count(annotated.mortos.sum())} óbitos no recorte. "
        f"Em todas as fases, a classe A (Iluminação deficiente) reúne {count(totals.at['A', 'ocorrencias'])} "
        f"ocorrências e {count(totals.at['A', 'mortos'])} óbitos. "
        "Ocorrências por classe: " + ", ".join(f"{key} {count(value)}" for key, value in totals.ocorrencias.items()) + "."
    ]
    stats = totals.reset_index()[["classe", "ocorrencias", *OUTCOMES]]
    stats = stats.assign(**{key: stats[key].map(count) for key in stats.columns[1:]})
    stats.columns = ["Classe", "Ocorrências", "Óbitos", "Graves", "Leves", "Fatais", "Não fatais com feridos", "Sem vítimas"]
    story.append(report_table(stats, cell, [1.35, 2.0, 1.65, 1.6, 1.6, 1.7, 3.4, 2.0]))
    paragraph(f"Denominador observado: {count(len(annotated))} ocorrências únicas. "
              f"Gravidade indeterminada: {int(annotated.gravidade_indeterminada.sum())}. "
              "As fases oficiais não entram nas regras MPMV. Contagens sem denominador de tráfego descrevem frequência.")
    phases = annotated.groupby("fase_dia_oficial", observed=True).agg(
        Ocorrências=("classe", "size"), Óbitos=("mortos", "sum"),
        Graves=("feridos_graves", "sum"), Leves=("feridos_leves", "sum")).reset_index(names="Fase oficial")
    if not phases.empty:
        story.append(report_table(phases.astype(object).assign(**{key: phases[key].map(count) for key in phases.columns[1:]}),
                                  cell, [4, 3, 2.5, 2.5, 2.5]))
    scoped = segment_filter(annotated, segments)
    costs, assumptions = finance_inputs(finance)
    observed_years = settings.get("observed_years", years_in(data))
    selected, legacy, flows, mode = evaluate(scoped, scoped.index.to_frame(index=False), causes, settings,
                                               costs=costs, assumptions=assumptions, years=observed_years)
    universe = settings.get("universe", DEFAULT_UNIVERSE)
    universe_label = universe + (f" ({settings.get('custom', 'ABCD') or 'nenhuma classe'})" if universe == "Seleção personalizada" else "")
    active_phases = ("Plena Noite",) if universe.startswith(("Legado", "Noturno integral")) else settings.get("phases", ("Plena Noite",))
    phases_label = ", ".join(active_phases) or "nenhuma selecionada"
    story.append(Paragraph("Simulação socioeconômica V3.2.1", heading))
    segment_label = f"{count(len(segments))} segmentos selecionados" if segments is not None else "recorte carregado"
    selection = (f"Simulação: {universe_label}, {phases_label}, {segment_label}, {count(len(selected))} ocorrências e "
                 f"{count(selected.mortos.sum())} óbitos na base econômica. Valoração: {mode}.")
    paragraph(selection + " " + ECONOMIC_METHODS[mode])
    period = settings.get("period_years") or (sorted(data["ano"].dropna().unique()) if "ano" in data else ())
    paragraph(f"Período PRF: {', '.join(str(int(year)) for year in period) or 'indisponível'}. "
              f"Anualização em {observed_years} anos. Desfechos: " +
              ", ".join(OUTCOME_NAMES[key] for key in (OUTCOMES if mode.startswith("A") else CATEGORIES)) + ".")
    paragraph(f"Referência Legado V3.1 no mesmo conjunto de segmentos: {count(len(legacy))} ocorrências e "
              f"{count(legacy.mortos.sum())} óbitos. Benefício social estima custos evitados para a sociedade, sem receita financeira.")
    executive.append(selection)
    if flows:
        current = flows[-1]
        label = "Hipótese personalizada" if settings.get("rates") is not None else "Hipótese uniforme de 35%"
        executive.append(f"{label}: CAPEX R$ {fmt(costs['capex'])}, VPL social R$ {fmt(current['npv'])}, "
                         f"B/C {fmt(current['benefit_cost'])} e redução uniforme mínima de "
                         f"{fmt(current['break_even_effect'] * 100) + '%' if current['break_even_effect'] is not None else 'valor indeterminado'} "
                         "para equilíbrio. Os valores se referem à seleção econômica acima.")
        paragraph(f"CAPEX R$ {fmt(costs['capex'])}, OPEX anual R$ {fmt(costs['opex'])}, reposição por evento "
                  f"R$ {fmt(costs['replacement'])}, em {', '.join(map(str, assumptions.replacement_years())) or 'nenhum ano no horizonte'}. "
                  "Equilíbrio mínimo considera redução uniforme dos desfechos.")
        frame = pd.DataFrame([(r["name"], fmt(r["annual_benefit"]), fmt(r["discounted_benefit"]), fmt(r["npv"]),
                               fmt(r["benefit_cost"]), fmt(r["discounted_payback_years"]),
                               fmt(None if r["break_even_effect"] is None else 100*r["break_even_effect"])) for r in flows],
                             columns=["Cenário", "Benefício/ano", "VP benefício", "VPL social", "B/C", "Ano eq.", "Mín. eq. %"])
        story.append(report_table(frame, cell, [2.9, 2.7, 2.9, 2.9, 1.1, 1.5, 1.8]))
        paragraph(f"Na hipótese de 35%, benefício bruto acumulado R$ {fmt(flows[3]['cumulative_benefit'])}.")
        if settings.get("rates"):
            row = flows[-1]
            paragraph("Personalizado por desfecho: " + " | ".join(
                f"{OUTCOME_NAMES[k]} {settings['rates'].get(k, 0):.0%}, R$ {fmt(v)}/ano" for k, v in row["by_outcome"].items()))
        story.append(Paragraph("Memória de valoração do cenário", heading))
        vev_note = (" VEV: jan/2022, fator 7.706,59 ÷ 6.153,09 para a referência. A coluna 'Atual' registra o VEV "
                    "efetivo da simulação." if mode.startswith("A") else "")
        effective = assumptions or SocialAssumptions()
        paragraph(f"{label}. Ipea: valores de dez/2014, fator IPCA 7.706,59 ÷ 4.059,86 (out/2026).{vev_note} "
                  f"Benefício anual = valor atualizado × quantidade × redução ÷ anos observados. VP desconta "
                  f"o benefício bruto anual em {effective.horizon} anos, a {fmt(effective.discount * 100)}% a.a.")
        rates = settings.get("rates")
        if rates is None:
            rates = dict.fromkeys(OUTCOMES, REDUCTIONS[3][1])
        memory = [(label, f"{source} · {date}", fmt(original), fmt(updated), count(qty), f"{fmt(rate*100)}%",
                   fmt(annual), fmt(present)) for label, source, date, original, updated, qty, rate, annual, present
                  in valuation_memory(selected, mode, assumptions, observed_years, rates)]
        story.append(report_table(pd.DataFrame(memory, columns=["Componente / unidade", "Fonte / base", "Original (R$)",
            "Atual (R$)", "Qtd.", "Redução", "Anual (R$)", "VP (R$)"]), cell, [3.3, 2.15, 2.05, 2.05, .85, 1.3, 2.45, 2.65]))
    else:
        paragraph("Projeção monetária indisponível para os custos ou período selecionados.")
    if segments is not None and {"uf", "br", "km_inicio", "km_fim"}.issubset(segments) and not segments.empty:
        story.append(Paragraph("Segmentos incluídos na simulação", heading))
        labels = [(f"{row.uf} · BR-{int(row.br):03d} · km {number_ptbr(row.km_inicio, 1)} a {number_ptbr(row.km_fim, 1)}")
                  for row in segments.itertuples()]
        groups = [labels[i:i+3] for i in range(0, len(labels), 3)]
        story.append(report_table(pd.DataFrame(groups, columns=["Trecho", "Trecho", "Trecho"]).fillna(""), cell, [5.4, 5.4, 5.4]))
    if municipality:
        records = evidence_for(data, municipality=municipality)
        show_pilot = municipality == "Vila Velha" and not pilot_scope(data, 2000)[0].empty
        if records or show_pilot:
            title = "Evidências documentais do território e projeto-piloto Seringal" if show_pilot else "Evidências documentais do território"
            story.append(Paragraph(title, heading))
        if show_pilot:
            paragraph("Janela longitudinal por km PRF na BR-101, centro 311,95, limite superior exclusivo. "
                      "É triagem geográfica; a área iluminada e as pistas abrangidas ainda exigem projeto.")
            meters = settings.get("pilot_length", 200)
            sample, beginning, end = pilot_scope(annotated, meters)
            paragraph(f"Piloto de {meters} m entre km {number_ptbr(beginning, 3)} e {number_ptbr(end, 3)}: "
                      f"{len(sample)} ocorrências e {int(sample.mortos.sum())} óbitos observados.")
            intervention = settings.get("pilot_intervention", "Postes solares novos")
            chosen_costs = pilot_cost(meters, intervention, finance=finance, **settings.get("pilot_costs", {}))
            pilot_rates = settings.get("pilot_rates_by_action", {}).get(intervention, settings.get("rates"))
            eligible, _, pilot_flows, _ = evaluate(sample, sample.index.to_frame(index=False), causes, settings | {"rates": pilot_rates}, costs=chosen_costs,
                                                     assumptions=assumptions, years=observed_years)
            paragraph(f"Intervenção ativa: {intervention}. {len(eligible)} ocorrências na simulação da janela. "
                      + (f"CAPEX R$ {number_ptbr(chosen_costs['capex'], 2)}. VPL exploratório a 35% R$ "
                         f"{number_ptbr(pilot_flows[3]['npv'], 2)}." if pilot_flows else "A projeção aguarda custos da alternativa e período."))
            if pilot_flows and pilot_rates:
                paragraph("Hipótese personalizada desta intervenção: "
                          + " | ".join(f"{OUTCOME_NAMES[key]} {pilot_rates.get(key, 0):.0%}"
                                       for key in pilot_flows[-1]["by_outcome"])
                          + f". VPL R$ {number_ptbr(pilot_flows[-1]['npv'], 2)}.")
            variants = []
            pilot_summary = []
            for length, _, _, portion, selected_window, costs_local, scenarios_local in pilot_windows(
                    annotated, causes, settings, finance, assumptions, observed_years, meters):
                deaths, severe, light = (count(selected_window[key].sum()) for key in OUTCOMES[:3])
                npv = fmt(scenarios_local[3]["npv"]) if scenarios_local else "ND"
                variants.append((count(length), f"{count(len(portion))} / {count(portion.mortos.sum())}",
                                 count(len(selected_window)), f"{deaths} / {severe} / {light}",
                                 fmt(costs_local["fixed"]), fmt(costs_local["variable_total"]), fmt(costs_local["capex"]), npv))
                if length in PILOT_LENGTHS:
                    pilot_summary.append(f"{count(length)} m: {count(len(portion))} acidentes, {count(portion.mortos.sum())} óbitos, "
                                         f"CAPEX R$ {fmt(costs_local['capex'])}, VPL R$ {npv}")
            paragraph("Comparação com postes solares novos, sob hipótese uniforme de 35%. As vítimas selecionadas são as de cada janela.")
            story.append(report_table(pd.DataFrame(variants, columns=["Metros", "Acid. / óbitos observ.", "Acid. selecion.",
                "Óbitos / graves / leves selecion.", "Fixo (R$)", "Variável (R$)", "CAPEX (R$)", "VPL 35% (R$)"]),
                cell, [1.15, 2.15, 1.6, 2.55, 1.65, 2.4, 2.6, 2.75]))
            assessment = ("A janela de 200 m é candidata econômica e a de 500 m é alternativa para avaliar cobertura. "
                          "A escolha exige vistoria de travessias, inventário, medição de luminância ou iluminância, "
                          "uniformidade e ofuscamento. O km PRF indica posição longitudinal; a cobertura fotométrica depende do projeto.")
            paragraph(assessment)
            evidence_summary = []
            direct_ids = [item["id_prf"] for item in records if item["id_prf"]]
            if direct_ids:
                evidence_summary.append("Registros PRF com Iluminação deficiente: " + ", ".join(direct_ids) + ".")
            if any(item["kind"] == "Manifestação comunitária" for item in records):
                evidence_summary.append("Demanda comunitária documentada por iluminação, radar e passarela.")
            if any(item["kind"] == "Documento oficial parlamentar" for item in records):
                evidence_summary.append("A Indicação 2481/2025 refere-se ao km 313, em Viana.")
            executive.extend(["Seringal · BR-101, recorte de Vila Velha. " + " ".join(evidence_summary),
                              "Postes solares novos, VPL sob hipótese uniforme de 35%. " + " | ".join(pilot_summary) + ".", assessment])
            paragraph("Alternativas em triagem: " + ", ".join(INTERVENTIONS) + ". As alternativas fora do poste solar aguardam inventário e custos próprios.")
            if extension:
                cases = case_records(data, causes)
                for item in cases.itertuples():
                    paragraph(f"PRF {item.id} · {item.data} {item.horario} · BR-101 km {number_ptbr(item.km, 1)} · "
                              f"{item.pista}, {item.sentido} · {item.fase} · {number_ptbr(item.latitude, 6)} / {number_ptbr(item.longitude, 6)} · "
                              f"{item.mortos} óbito(s), {item.feridos_graves} grave(s), {item.feridos_leves} leve(s). {item.fatores}.")
        for item in records:
            link(item["title"], item["url"], f"{item['kind']}, {item['published']}. {item['reported_light']} "
                 f"{item['infrastructure']}. Medição: {item['measured_light']}. {item['differences']} {item['limitations']}")
        if not records:
            paragraph("Sem investigação documental complementar cadastrada neste recorte.")
    story.append(Paragraph("Fundamentação e limites de transferência", heading))
    paragraph(BENEFITS)
    for source in catalog()["references"]:
        link(BIBLIOGRAPHY[source["title"]], source["url"],
             f"Acesso em 30 nov. 2026. {source['scope']} {source['result']} {source['limit']}")
    story.append(Paragraph("Referências da base e da valoração", heading))
    for title, url in DATA_REFERENCES:
        link(title, url, "Acesso em 30 nov. 2026.")
    return executive
