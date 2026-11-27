from pathlib import Path
import streamlit as st
from components.header import render_header
from components.hero import render_hero
from components.filters import render_filters
from components.kpi_cards import render_kpis
from components.charts import time_series,margins,liquidity,working_capital
from components.insights import render_insights
from components.data_table import render_table
from components.footer import render_footer
from components.chatbot import render_chatbot
from utils.data_loader import load_metrics,load_raw
from utils.calculations import apply_filters,calculate_metrics,generate_insights,validation_report
from utils.forecasting import prever_ridge
from utils.indicators import PROJETAVEIS

BASE=Path(__file__).resolve().parent
st.set_page_config(page_title="Balanço Financeiro",page_icon="◼",layout="wide",initial_sidebar_state="collapsed")
def load_css():
    css=BASE/"assets/css/style.css"
    if css.exists(): st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>",unsafe_allow_html=True)
load_css()
try: metrics=load_metrics(); raw=load_raw()
except Exception as exc: st.error(f"Não foi possível carregar os dados: {exc}"); st.stop()
render_header(BASE); render_hero(BASE,int(metrics.Ano.min()),int(metrics.Ano.max()))
selected=render_filters(metrics.Ano.tolist())
if not selected: st.info("Selecione ao menos um ano para visualizar o painel."); st.stop()
filtered=apply_filters(metrics,selected)
st.markdown('<section id="visao-geral"><span class="section-label">DESEMPENHO</span><h2 class="section-title">Indicadores principais</h2><p class="section-copy">Valores consolidados do último ano selecionado, com comparação contra o período imediatamente anterior disponível.</p></section>',unsafe_allow_html=True)
render_kpis(calculate_metrics(filtered))
st.markdown('<hr class="section-divider"><section id="evolucao"><span class="section-label">EVOLUÇÃO TEMPORAL</span><h2 class="section-title">Resultados e rentabilidade</h2></section>',unsafe_allow_html=True)
c1,c2=st.columns([1.45,1]); c1.plotly_chart(time_series(filtered),use_container_width=True,config={"displayModeBar":False}); c2.plotly_chart(margins(filtered),use_container_width=True,config={"displayModeBar":False})
c3,c4=st.columns(2); c3.plotly_chart(liquidity(filtered),use_container_width=True,config={"displayModeBar":False}); c4.plotly_chart(working_capital(filtered),use_container_width=True,config={"displayModeBar":False})
st.markdown('<hr class="section-divider"><span class="section-label">LEITURA AUTOMÁTICA</span><h2 class="section-title">O que os dados mostram</h2>',unsafe_allow_html=True); render_insights(generate_insights(filtered))
render_chatbot(metrics, raw, filtered, selected)
st.markdown('<hr class="section-divider"><section id="dados"><span class="section-label">BASE ANALÍTICA</span><h2 class="section-title">Dados filtrados</h2></section>',unsafe_allow_html=True); render_table(filtered)
# Secao de previsao: visivel antes da metodologia.
st.markdown('<hr class="section-divider"><section id="predicao"><span class="section-label">ANÁLISE PREDITIVA</span><h2 class="section-title">Projeções financeiras 2026–2027</h2><p class="section-copy">Projeções exploratórias com regressão Ridge, baseadas no histórico anual de 2020 a 2025.</p></section>', unsafe_allow_html=True)

indicadores = {i.rotulo: i.coluna for i in PROJETAVEIS if i.coluna in metrics.columns}
if not indicadores:
    st.warning("Não foi encontrado nenhum indicador financeiro esperado. Verifique as colunas de metrics.")
    st.caption("Colunas disponíveis: " + ", ".join(map(str, metrics.columns)))
else:
    indicador = indicadores[st.selectbox("Indicador para projeção", list(indicadores), key="indicador_predicao")]
    try:
        projecoes = prever_ridge(metrics, indicador)
        historico = metrics[["Ano", indicador]].dropna().sort_values("Ano")
        from plotly import graph_objects as go
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=historico["Ano"], y=historico[indicador], mode="lines+markers", name="Histórico (real)", line=dict(color="#334155", width=3)))
        fig.add_trace(go.Scatter(x=[historico["Ano"].iloc[-1], *projecoes["Ano"].tolist()], y=[historico[indicador].iloc[-1], *projecoes["Valor previsto"].tolist()], mode="lines+markers", name="Projeção Ridge", line=dict(color="#c2414b", width=3, dash="dash")))
        fig.update_layout(xaxis_title="Ano", yaxis_title="Milhões de euros", legend_title_text="Série", margin=dict(l=20, r=20, t=30, b=20), hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.dataframe(projecoes, use_container_width=True, hide_index=True)
        st.caption("Apenas seis observações anuais: projeções não validadas e sujeitas a elevada incerteza. A linha tracejada não representa valores realizados.")
    except (KeyError, ValueError, TypeError) as exc:
        st.warning(f"Não foi possível gerar a projeção: {exc}")

report=validation_report(metrics,raw)
st.markdown('<hr class="section-divider"><section id="metodologia"><span class="section-label">METODOLOGIA</span><h2 class="section-title">Qualidade e regras de cálculo</h2></section>',unsafe_allow_html=True)
with st.expander("Ver metodologia, validações e limitações",expanded=False):
    st.markdown(f"""**Cobertura:** {report['anos']}  
**Base consolidada:** {report['linhas_metricas']} linhas anuais  
**Base de rastreabilidade:** {report['linhas_raw']:,} registros extraídos  
**Duplicidades exatas:** {report['duplicados_metricas']} na base de métricas e {report['duplicados_raw']} na base detalhada.

**Fórmulas**
- Capital de giro líquido = Ativo circulante − Passivo circulante.
- Margem EBITDA = EBITDA ÷ Receita.
- Margem operacional = Resultado operacional ÷ Receita.
- Margem líquida = Lucro líquido ÷ Receita.
- Crescimento de receita = Receita atual ÷ Receita anterior − 1.
- Liquidez corrente = Ativo circulante ÷ Passivo circulante.

Os dados são anuais e expressos em milhões de euros. A base contém apenas seis períodos; portanto, o painel prioriza análise descritiva. Insights indicam associações observadas e não comprovam causalidade.""")
    if report['nulos_metricas']: st.info(f"Há {report['nulos_metricas']} célula(s) sem valor após o cálculo, principalmente crescimento do primeiro ano, que não possui período anterior.")
render_footer()
