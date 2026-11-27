from __future__ import annotations
from pathlib import Path
import pandas as pd
import streamlit as st
from utils.data_cleaning import clean_metrics, clean_raw
BASE=Path(__file__).resolve().parents[1]
DATA=BASE/"data"
@st.cache_data(show_spinner=False)
def load_metrics(path=None):
    path=Path(path) if path else DATA/"metricas_e_margens_2020_2025.xlsx"
    if not path.exists(): raise FileNotFoundError(f"Base não encontrada: {path.name}")
    return clean_metrics(pd.read_excel(path,sheet_name="Métricas e Margens",engine="openpyxl"))
@st.cache_data(show_spinner=False)
def load_raw(path=None):
    path=Path(path) if path else DATA/"Dados_padronizados_corrigidos.xlsx"
    if not path.exists(): return pd.DataFrame()
    return clean_raw(pd.read_excel(path,sheet_name="dados padronizados",engine="openpyxl"))

@st.cache_data(show_spinner=False)
def load_notes():
    """Carrega as abas de notas disponíveis sem bloquear o painel."""
    abas = {
        'Notas e Fórmulas': 'metricas_e_margens_2020_2025.xlsx',
        'Notas': 'indicadores_2020_2025.xlsx',
        'correcoes_aplicadas': 'Dados_padronizados_corrigidos.xlsx',
    }
    notas = {}
    for aba, arquivo in abas.items():
        try:
            notas[aba] = pd.read_excel(DATA / arquivo, sheet_name=aba, engine='openpyxl')
        except (FileNotFoundError, ValueError):
            continue
    return notas
