import streamlit as st
from pathlib import Path
from utils.image_utils import image_data_uri
def render_hero(base,start,end):
    img=image_data_uri(Path(base)/"assets/images/hero.jpg")
    visual=f'<img src="{img}" alt="Ambiente editorial com cadeira e xícara" class="hero-img">' if img else '<div class="hero-fallback"><strong>{end}</strong><span>visão financeira</span></div>'
    st.markdown(f"""<section id="inicio" class="hero-section"><div class="hero-content"><span class="section-label">VISÃO EXECUTIVA</span><h1>Desempenho financeiro,<br>com clareza.</h1><p>Leitura integrada de receita, rentabilidade, liquidez e capital de giro para apoiar análises objetivas.</p><div class="hero-meta"><span>Período <b>{start}–{end}</b></span><span>Unidade <b>€ milhões</b></span><span>Atualização <b>base anual</b></span></div><div class="hero-actions"><a href="#visao-geral" class="button-primary">Acessar análise</a><a href="#metodologia" class="button-secondary">Ver metodologia</a></div></div><div class="hero-visual">{visual}</div></section>""",unsafe_allow_html=True)
