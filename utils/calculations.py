from __future__ import annotations
import pandas as pd

def apply_filters(df, years): return df[df["Ano"].isin(years)].copy()
def delta_pct(cur,prev): return None if prev in (None,0) or pd.isna(prev) else (cur/prev-1)*100
def calculate_metrics(df):
    if df.empty: return {}
    cur=df.sort_values("Ano").iloc[-1]; prev=df.sort_values("Ano").iloc[-2] if len(df)>1 else None
    keys=[("Receita","Sales","currency"),("EBITDA","EBITDA","currency"),("Lucro líquido","NET INCOME","currency"),("Margem EBITDA","Margem EBITDA (%)","percent"),("Capital de giro líquido","Net Working Capital","currency"),("Liquidez corrente","Liquidez Corrente (x)","multiple") ]
    return {label:{"value":float(cur[col]),"delta":delta_pct(float(cur[col]),float(prev[col])) if prev is not None else None,"kind":kind,"year":int(cur["Ano"])} for label,col,kind in keys}
def generate_insights(df):
    if len(df)<2: return ["Selecione pelo menos dois anos para calcular comparações."]
    d=df.sort_values("Ano"); a,b=d.iloc[-2],d.iloc[-1]
    rev=(b["Sales"]/a["Sales"]-1)*100; ebit=(b["EBITDA"]/a["EBITDA"]-1)*100
    peak=d.loc[d["Sales"].idxmax()]; margin=d.loc[d["Margem Líquida (%)"].idxmax()]
    direction="cresceu" if rev>=0 else "recuou"
    return [f"A receita {direction} {abs(rev):.1f}% em {int(b['Ano'])}, comparada a {int(a['Ano'])}.",f"O EBITDA variou {ebit:+.1f}% no último intervalo selecionado.",f"O maior nível de receita ocorreu em {int(peak['Ano'])}, com € {peak['Sales']:,.0f} milhões.",f"A melhor margem líquida do recorte foi {margin['Margem Líquida (%)']:.1f}% em {int(margin['Ano'])}. As associações observadas não confirmam causalidade."]
def validation_report(metrics,raw):
    return {"anos":f"{metrics['Ano'].min()}–{metrics['Ano'].max()}","linhas_metricas":len(metrics),"linhas_raw":len(raw),"nulos_metricas":int(metrics.isna().sum().sum()),"duplicados_metricas":int(metrics.duplicated().sum()),"duplicados_raw":int(raw.duplicated().sum()) if not raw.empty else 0}
