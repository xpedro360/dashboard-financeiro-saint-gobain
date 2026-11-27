import streamlit as st
from utils.formatting import format_currency,format_percentage,format_multiple
def render_kpis(metrics):
    cards=[]
    for label,x in metrics.items():
        value=format_currency(x["value"]) if x["kind"]=="currency" else format_percentage(x["value"]) if x["kind"]=="percent" else format_multiple(x["value"])
        delta="Sem comparação" if x["delta"] is None else f"{'▲' if x['delta']>=0 else '▼'} {abs(x['delta']):.1f}% vs. ano anterior"
        cls="positive" if x["delta"] is not None and x["delta"]>=0 else "negative"
        cards.append(f'<article class="kpi-card"><span class="kpi-label">{label}</span><strong class="kpi-value">{value}</strong><span class="kpi-delta {cls}">{delta}</span><small>Referência: {x["year"]}</small></article>')
    st.markdown('<div class="kpi-grid">'+''.join(cards)+'</div>',unsafe_allow_html=True)
