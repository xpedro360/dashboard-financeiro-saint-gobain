import streamlit as st
from pathlib import Path
from utils.image_utils import image_data_uri
def render_header(base):
    logo=image_data_uri(Path(base)/"assets/images/logo.jpg")
    logo_html=f'<img src="{logo}" alt="Logotipo fornecido para o projeto">' if logo else '<span class="brand-mark">BF</span>'
    st.markdown(f"""<header class="dashboard-header"><a class="brand" href="#inicio">{logo_html}<span>Balanço financeiro</span></a><nav aria-label="Navegação principal"><a href="#visao-geral">Visão geral</a><a href="#evolucao">Evolução</a><a href="#dados">Dados</a><a href="#metodologia">Metodologia</a></nav><span class="update">Dados até 2025</span></header>""",unsafe_allow_html=True)
