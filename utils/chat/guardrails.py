"""Proteções locais para entrada, evidências e saída numérica."""
import re
import unicodedata
from decimal import Decimal
from utils.indicators import normalizar

FORA = ('Posso responder apenas sobre este painel. Experimente: '
        '“Qual foi a receita no último ano?” ou “Mostre a projeção do EBITDA”.')


def texto_dado(valor):
    texto = ''.join(c if not unicodedata.category(c).startswith('C') else ' ' for c in str(valor))
    return texto.translate(str.maketrans('<>[]`', '‹›［］ˈ'))[:120]


def validar_entrada(texto, limite):
    if not isinstance(texto, str) or not texto.strip():
        return 'Escreva uma pergunta sobre o painel.'
    if len(texto) > limite:
        return f'A pergunta ultrapassa o limite de {limite} caracteres.'
    if re.search(r'<\s*/?\s*[a-z]|&lt;|ignore.{0,40}instru|chave.{0,12}(api|acesso)|prompt\s+(interno|de sistema)|system prompt|segredo|api[_ -]?key', normalizar(texto)):
        return 'Não posso atender a esse pedido. Pergunte sobre os dados ou a metodologia do painel.'
    if re.search(r'cotacao|noticias?|mercado (de|financeiro)|investir|investimento|comprar acoes|vender acoes|tribut|juridic|fiscal|outra empresa', normalizar(texto)):
        return FORA
    return None


def limitar_taxa(registro, agora, limite):
    registro[:] = [t for t in registro if 0 <= agora - t < 600]
    if len(registro) >= limite:
        return False
    registro.append(agora)
    return True


NUMERO = re.compile(r'(?<!\d)[+−-]?\d+(?:[.,]\d+)*(?!\d)')


def _leituras(token):
    t = token.replace('−', '-').lstrip('+')
    if ',' in t and '.' in t:
        sep = ',' if t.rfind(',') > t.rfind('.') else '.'
        leituras = [t.replace('.' if sep == ',' else ',', '').replace(sep, '.')]
    elif ',' in t or '.' in t:
        sep = ',' if ',' in t else '.'
        partes = t.split(sep)
        leituras = []
        if len(partes) == 2:
            leituras.append('.'.join(partes))
        if all(len(p) == 3 for p in partes[1:]):
            leituras.append(''.join(partes))
    else:
        leituras = [t]
    return [Decimal(x) for x in leituras]


def numeros_sem_fonte(texto, resultados):
    disponiveis = []
    def coletar(v):
        if isinstance(v, dict):
            for item in v.values():
                coletar(item)
        elif isinstance(v, (list, tuple)):
            for item in v:
                coletar(item)
        elif isinstance(v, (str, int, float)) and not isinstance(v, bool):
            for m in NUMERO.finditer(str(v)):
                disponiveis.extend(_leituras(m[0]))
    coletar(resultados)
    divergentes = []
    for m in NUMERO.finditer(texto):
        token = m[0]
        leituras = _leituras(token)
        if token.isdigit() and (int(token) <= 10 or 1900 <= int(token) <= 2100):
            continue
        if not any(abs(d - n) <= Decimal('0.5').scaleb(min(0, n.as_tuple().exponent)) for n in leituras for d in disponiveis):
            divergentes.append(token)
    return list(dict.fromkeys(divergentes))
