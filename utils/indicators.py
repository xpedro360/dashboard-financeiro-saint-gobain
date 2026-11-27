"""Registro de indicadores oficiais e termos de rastreabilidade."""
from dataclasses import dataclass
import re
import unicodedata


def normalizar(valor):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(valor).casefold()) if not unicodedata.combining(c))


@dataclass(frozen=True)
class Indicador:
    id: str
    rotulo: str
    coluna: str
    tipo: str = 'moeda'
    formula: str = 'Valor consolidado na base de métricas'
    aliases: tuple = ()
    termos: tuple = ()

    @property
    def unidade(self):
        return {'moeda': 'EUR milhões', 'percentual': '%', 'multiplo': 'x'}[self.tipo]


INDICADORES = (
    Indicador('receita', 'Receita', 'Sales', aliases=('vendas', 'faturamento'), termos=('sales',)),
    Indicador('ebitda', 'EBITDA', 'EBITDA', termos=('ebitda',)),
    Indicador('lucro_liquido', 'Lucro líquido', 'NET INCOME', termos=('net income',)),
    Indicador('resultado_operacional', 'Resultado operacional', 'Operating Income', termos=('operating income',)),
    Indicador('capital_giro_liquido', 'Capital de giro líquido', 'Net Working Capital', formula='Ativo circulante menos passivo circulante'),
    Indicador('capital_giro_operacional', 'Capital de giro operacional reportado', 'Operational Working Capital Reported', aliases=('capital de giro operacional',), termos=('operating working capital', 'operational working capital')),
    Indicador('ativo_circulante', 'Ativo circulante', 'CURRENT ASSETS', termos=('current assets',)),
    Indicador('passivo_circulante', 'Passivo circulante', 'Current Liabilities', termos=('current liabilities',)),
    Indicador('caixa', 'Caixa e equivalentes', 'Cash and cash equivalents', aliases=('caixa',), termos=('cash and cash equivalents',)),
    Indicador('margem_ebitda', 'Margem EBITDA', 'Margem EBITDA (%)', 'percentual', 'EBITDA dividido pela receita'),
    Indicador('margem_operacional', 'Margem operacional', 'Margem Operacional (%)', 'percentual', 'Resultado operacional dividido pela receita'),
    Indicador('margem_liquida', 'Margem líquida', 'Margem Líquida (%)', 'percentual', 'Lucro líquido dividido pela receita'),
    Indicador('crescimento_receita', 'Crescimento anual da receita', 'Crescimento Receita YoY (%)', 'percentual', 'Receita do ano dividida pela do ano anterior menos um', ('crescimento da receita', 'crescimento receita')),
    Indicador('liquidez', 'Liquidez corrente', 'Liquidez Corrente (x)', 'multiplo', 'Ativo circulante dividido pelo passivo circulante', ('liquidez', 'current ratio')),
)
PROJETAVEIS = INDICADORES[:5]


def resolver(texto, parcial=False):
    if not isinstance(texto, str):
        return None
    texto = normalizar(texto.strip())
    candidatos = [(normalizar(a), i) for i in INDICADORES for a in (i.id, i.rotulo, i.coluna, *i.aliases)]
    for alias, indicador in sorted(candidatos, key=lambda a: -len(a[0])):
        if texto == alias or (parcial and re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', texto)):
            return indicador
    return None
