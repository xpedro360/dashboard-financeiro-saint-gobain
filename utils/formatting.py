from __future__ import annotations

def format_number(value, decimals=0):
    if value is None: return "—"
    text=f"{float(value):,.{decimals}f}"
    return text.replace(",","X").replace(".",",").replace("X",".")

def format_currency(value, decimals=0, symbol="€"): return f"{symbol} {format_number(value, decimals)} mi"
def format_percentage(value, decimals=1): return f"{format_number(value, decimals)}%" if value is not None else "—"
def format_multiple(value, decimals=2): return f"{format_number(value, decimals)}x" if value is not None else "—"

def format_pp(value, decimals=2):
    if value is None:
        return "—"
    return f"{format_number(value, decimals)} p.p."