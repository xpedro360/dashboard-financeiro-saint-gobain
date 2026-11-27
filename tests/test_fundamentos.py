from pathlib import Path
from streamlit.testing.v1 import AppTest
import pandas as pd
from utils.data_loader import DATA, load_metrics, load_notes
from utils.indicators import PROJETAVEIS, resolver


def test_reconciliacao():
    referencia = pd.read_excel(DATA / 'indicadores_2020_2025.xlsx', sheet_name='Indicadores Corrigidos', engine='openpyxl')
    assert len(referencia) == 54 and referencia['Indicador'].nunique() == 9
    assert not referencia.duplicated(['Ano', 'Indicador']).any()
    metricas = load_metrics().set_index('Ano')
    assert all(metricas.loc[r.Ano, r.Indicador] == r.Valor for r in referencia.itertuples())
    assert len(load_notes()['correcoes_aplicadas']) == 16
    assert resolver('sales') == resolver('Receita')
    assert len(PROJETAVEIS) == 5


def test_app_sobe(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'offline')
    app = AppTest.from_file(Path('app.py').resolve(), default_timeout=35).run()
    assert not app.exception and not app.error
    assert len(app.selectbox(key='indicador_predicao').options) == 5
