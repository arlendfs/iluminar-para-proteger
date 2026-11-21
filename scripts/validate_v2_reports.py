"""Generate the three V2 PDFs from the normal Streamlit entry points."""
from io import BytesIO
from pathlib import Path
import sys

from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    output = ROOT / "output" / "pdf"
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

    def save(button, state, index, filename, expected):
        app.button(key=button).click().run()
        assert not app.exception, [item.message for item in app.exception]
        raw = app.session_state[state][index]
        document = PdfReader(BytesIO(raw))
        content = " ".join(" ".join(page.extract_text().split()) for page in document.pages)
        for token in expected:
            assert token in content, (filename, token)
        (output / filename).write_bytes(raw)
        print(filename, len(document.pages), flush=True)

    common = ["Cenário C (Comercial)", "4.500 Wh", "500 Wp", "5.680.000", "35", "80 W"]
    territory = [*common, "290 postes", "11.525.760,00", "191", "Conservador", "Intermediário"]
    save("territory_pdf", "territory_generated", 1, "relatorio_territorial_vila_velha_v2_final.pdf", territory)
    save("territory_extension_pdf", "territory_extension_generated", 2,
         "relatorio_extensionista_vila_velha_v2_final.pdf", territory + ["Campos para preenchimento posterior"])
    app.radio(key="active_dashboard_module").set_value("Relatório PDF").run()
    save("generate_lazy_pdf", "generated_pdf", 0, "relatorio_cientifico_nacional_v2_final.pdf", common)


if __name__ == "__main__":
    main()
