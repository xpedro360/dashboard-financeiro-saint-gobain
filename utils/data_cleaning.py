from __future__ import annotations
import pandas as pd

def clean_metrics(df):
    out=df.copy()
    out.columns=[str(c).strip() for c in out.columns]
    out["Ano"]=pd.to_numeric(out["Ano"],errors="coerce")
    out=out.dropna(subset=["Ano"]).copy(); out["Ano"]=out["Ano"].astype(int)
    for c in out.columns:
        if c!="Ano": out[c]=pd.to_numeric(out[c],errors="coerce")
    out=out.sort_values("Ano").drop_duplicates(subset=["Ano"],keep="last")
    required=["CURRENT ASSETS","Current Liabilities","EBITDA","NET INCOME","Operating Income","Sales"]
    missing=[c for c in required if c not in out.columns]
    if missing: raise ValueError("Colunas obrigatórias ausentes: "+", ".join(missing))
    out["Net Working Capital"]=out["CURRENT ASSETS"]-out["Current Liabilities"]
    out["Margem EBITDA (%)"]=out["EBITDA"].div(out["Sales"]).mul(100)
    out["Margem Operacional (%)"]=out["Operating Income"].div(out["Sales"]).mul(100)
    out["Margem Líquida (%)"]=out["NET INCOME"].div(out["Sales"]).mul(100)
    out["Crescimento Receita YoY (%)"]=out["Sales"].pct_change(fill_method=None).mul(100)
    out["Liquidez Corrente (x)"]=out["CURRENT ASSETS"].div(out["Current Liabilities"])
    return out.replace([float("inf"),float("-inf")],pd.NA)

def clean_raw(df):
    out=df.copy(); out.columns=[str(c).strip().lower().replace(" ","_") for c in out.columns]
    for c in ["ano_documento","pagina_origem","valor_numerico"]:
        if c in out: out[c]=pd.to_numeric(out[c],errors="coerce")
    for c in out.select_dtypes(include="object"): out[c]=out[c].astype("string").str.strip()
    return out.drop_duplicates()
