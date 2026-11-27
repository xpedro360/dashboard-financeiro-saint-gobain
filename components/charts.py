from __future__ import annotations
import plotly.graph_objects as go
import plotly.express as px
COLORS=["#B58652","#69806A","#82603D","#D9C7B2","#A86358"]
def base_layout(fig,title):
    fig.update_layout(title=dict(text=title,x=0,xanchor="left",font=dict(size=18,color="#292929")),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font=dict(family="Inter, sans-serif",color="#74716D"),margin=dict(l=24,r=20,t=58,b=28),hoverlabel=dict(bgcolor="#292929",font_color="white"),legend=dict(orientation="h",y=1.08,x=1,xanchor="right"))
    fig.update_xaxes(showgrid=False,linecolor="#DDD9D3"); fig.update_yaxes(gridcolor="#EFEEEA",zeroline=False)
    return fig
def time_series(df):
    fig=go.Figure();
    for i,c in enumerate(["Sales","EBITDA","NET INCOME"]): fig.add_trace(go.Scatter(x=df["Ano"],y=df[c],name={"Sales":"Receita","EBITDA":"EBITDA","NET INCOME":"Lucro líquido"}[c],mode="lines+markers",line=dict(color=COLORS[i],width=3)))
    fig.update_yaxes(tickprefix="€ ",ticksuffix=" mi"); return base_layout(fig,"Evolução dos resultados")
def margins(df):
    long=df.melt(id_vars="Ano",value_vars=["Margem EBITDA (%)","Margem Operacional (%)","Margem Líquida (%)"],var_name="Indicador",value_name="Valor")
    fig=px.bar(long,x="Ano",y="Valor",color="Indicador",barmode="group",color_discrete_sequence=COLORS); fig.update_yaxes(ticksuffix="%")
    return base_layout(fig,"Margens por período")
def liquidity(df):
    fig=go.Figure(go.Bar(x=df["Ano"],y=df["Liquidez Corrente (x)"],marker_color="#69806A",text=df["Liquidez Corrente (x)"].round(2),textposition="outside")); fig.add_hline(y=1,line_dash="dot",line_color="#A86358",annotation_text="Referência 1,0x"); return base_layout(fig,"Liquidez corrente")
def working_capital(df):
    fig=go.Figure(); fig.add_trace(go.Bar(x=df["Ano"],y=df["Net Working Capital"],name="Capital de giro líquido",marker_color="#B58652"));
    if "Operational Working Capital Reported" in df: fig.add_trace(go.Bar(x=df["Ano"],y=df["Operational Working Capital Reported"],name="Capital operacional reportado",marker_color="#D9C7B2"))
    return base_layout(fig,"Capital de giro: calculado x reportado")
