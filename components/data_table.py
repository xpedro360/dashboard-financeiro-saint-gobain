import io
import pandas as pd
import streamlit as st
def render_table(df):
    query=st.text_input("Pesquisar indicador",placeholder="Ex.: EBITDA, receita, margem...")
    display=df.copy()
    if query:
        cols=[c for c in display.columns if query.casefold() in c.casefold()]
        display=display[["Ano"]+cols] if cols else display.iloc[:,0:0]
    if display.empty: st.info("Nenhuma coluna corresponde à pesquisa.")
    else: st.dataframe(display,hide_index=True,use_container_width=True,height=280)
    csv=display.to_csv(index=False).encode("utf-8-sig")
    out=io.BytesIO(); display.to_excel(out,index=False,engine="openpyxl")
    c1,c2=st.columns(2); c1.download_button("Baixar CSV",csv,"dados_filtrados.csv","text/csv",use_container_width=True); c2.download_button("Baixar Excel",out.getvalue(),"dados_filtrados.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
