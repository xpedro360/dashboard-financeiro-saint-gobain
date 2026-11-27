import streamlit as st
def render_insights(items):
    html=''.join(f'<article class="insight-card"><span>INSIGHT {i:02d}</span><p>{text}</p></article>' for i,text in enumerate(items,1))
    st.markdown('<div class="insight-grid">'+html+'</div>',unsafe_allow_html=True)
