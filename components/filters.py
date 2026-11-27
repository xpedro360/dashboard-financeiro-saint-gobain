import streamlit as st
def render_filters(years):
    with st.container(border=False):
        st.markdown('<div class="section-label">FILTROS GLOBAIS</div>',unsafe_allow_html=True)
        c1,c2,c3=st.columns([4,1,1])
        with c1: selected=st.multiselect("Período analisado",years,default=years,key="years")
        with c2: st.metric("Registros",len(selected))
        with c3:
            st.write("")
            if st.button("Limpar filtros",use_container_width=True): st.session_state["years"]=years; st.rerun()
    return selected
