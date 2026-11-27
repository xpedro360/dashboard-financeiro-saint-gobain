"""Consultas determinísticas. Figuras ficam fora da resposta enviada ao modelo."""
from dataclasses import dataclass, field
from math import isfinite
import logging
import pandas as pd
from utils.calculations import validation_report
from utils.forecasting import prever_ridge
from utils.formatting import format_currency, format_multiple, format_number, format_percentage, format_pp
from utils.indicators import INDICADORES, PROJETAVEIS, normalizar, resolver
from .guardrails import texto_dado

BASE = 'base de métricas'
RAW = 'registros extraídos (evidência)'
RIDGE = 'modelo Ridge'
RESSALVAS = ('Cabeçalho de coluna ausente: a posição não identifica o ano ou segmento.',
             'As unidades variam; não some nem compare registros brutos entre tabelas.',
             'Não é valor oficial: evidência a conferir no PDF, com possíveis duplicidades.')


@dataclass
class Contexto:
    metrics: pd.DataFrame
    raw: pd.DataFrame
    notes: dict
    anos_painel: list
    figuras: list = field(default_factory=list)


def _resp(dados, formatado=None, unidade=None, fonte=BASE, periodo=(), avisos=(), citacoes=()):
    return dict(ok=True, dados=dados, formatado=formatado, unidade=unidade, fonte=fonte,
                periodo=list(periodo), avisos=list(avisos), citacoes=list(citacoes))


def _erro(erro, sugestao='Consulte os indicadores e anos disponíveis no painel.'):
    return dict(ok=False, erro=erro, sugestao=sugestao)


def _base(ctx):
    return sorted(int(a) for a in ctx.metrics['Ano'].unique())


def _anos(ctx, anos):
    anos = ctx.anos_painel if anos is None else anos
    if not isinstance(anos, (list, tuple)) or not anos or len(anos) > 30:
        raise ValueError('Informe uma lista de anos não vazia.')
    if any(type(a) is not int or a not in _base(ctx) for a in anos):
        raise ValueError('Há anos fora da base histórica.')
    return sorted(set(anos))


def _aviso(ctx, anos):
    return [f'{a} está fora do filtro do painel.' for a in anos if a not in ctx.anos_painel]


def _ind(ctx, indicador):
    item = resolver(indicador)
    if not item or item.coluna not in ctx.metrics:
        raise ValueError('Indicador indisponível ou ambíguo. Para capital de giro, indique líquido ou operacional reportado.')
    return item


def _valor(v):
    return float(v) if pd.notna(v) and isfinite(float(v)) else None


def _fmt(i, v):
    if v is None:
        return 'n/d'
    return {'moeda': format_currency, 'percentual': lambda x: format_percentage(x, 2), 'multiplo': format_multiple}[i.tipo](v)


def _serie(ctx, i):
    if i.id == 'crescimento_receita':
        vendas = ctx.metrics.set_index('Ano')['Sales']
        return {int(a): _rel(v, vendas.get(a - 1)) for a, v in vendas.items()}
    return {int(a): _valor(v) for a, v in ctx.metrics.set_index('Ano')[i.coluna].items()}


def _rel(atual, anterior):
    if pd.isna(atual) or pd.isna(anterior) or anterior == 0:
        return None
    return float((atual / anterior - 1) * 100)


def _delta_fmt(funcao, valor):
    if valor is None:
        return 'n/d'
    return ('+' if valor > 0 else '−' if valor < 0 else '') + funcao(abs(valor))


def _linha(i, ano, valor):
    return dict(ano=ano, valor=valor, texto=_fmt(i, valor))


def listar_indicadores(ctx):
    return _resp([dict(id=i.id, rotulo=i.rotulo, unidade=i.unidade, formula=i.formula,
                       anos=[a for a, v in _serie(ctx, i).items() if v is not None])
                  for i in INDICADORES if i.coluna in ctx.metrics], periodo=_base(ctx))


def consultar_indicador(ctx, indicador, anos=None):
    i, anos = _ind(ctx, indicador), _anos(ctx, anos)
    serie = _serie(ctx, i)
    linhas = [_linha(i, a, serie.get(a)) for a in anos]
    avisos = _aviso(ctx, anos)
    if i.id == 'crescimento_receita':
        avisos += [f'{a}: crescimento indisponível (sem {a-1} utilizável na base).' for a in anos if serie.get(a) is None]
    return _resp(dict(indicador=i.rotulo, linhas=linhas), [_['texto'] for _ in linhas], i.unidade, periodo=anos, avisos=avisos)


def comparar_periodos(ctx, indicador, ano_base, ano_comparado):
    i = _ind(ctx, indicador)
    anos = _anos(ctx, [ano_base, ano_comparado])
    serie = _serie(ctx, i)
    a, b = serie[ano_base], serie[ano_comparado]
    if a is None or b is None:
        return _erro('Não há valor disponível para comparar os dois anos.')
    delta = b - a
    relativa = _rel(b, a)
    pp = delta if i.tipo == 'percentual' else delta * 100 if i.tipo == 'multiplo' else None
    dados = dict(indicador=i.rotulo, base=_linha(i, ano_base, a), comparado=_linha(i, ano_comparado, b),
                 diferenca=delta, variacao_relativa_pct=relativa, pontos_percentuais=pp,
                 direcao='alta' if delta > 0 else 'queda' if delta < 0 else 'estável')
    textos = dict(diferenca=_delta_fmt(lambda v: _fmt(i, v), delta), relativa=_delta_fmt(lambda v: format_percentage(v, 2), relativa), pp=_delta_fmt(format_pp, pp))
    avisos = _aviso(ctx, anos)
    if i.tipo == 'multiplo':
        avisos.append('Pontos percentuais da liquidez usam o múltiplo expresso em porcentagem.')
    return _resp(dados, textos, i.unidade, periodo=[ano_base, ano_comparado], avisos=avisos)


def estatisticas_indicador(ctx, indicador, anos=None):
    i, anos = _ind(ctx, indicador), _anos(ctx, anos)
    serie = _serie(ctx, i)
    pares = [(a, serie[a]) for a in anos if serie[a] is not None]
    if not pares:
        return _erro('Não há valores disponíveis nesse período.')
    maximo, minimo = max(pares, key=lambda p: p[1]), min(pares, key=lambda p: p[1])
    primeiro, ultimo = pares[0], pares[-1]
    cagr = ((ultimo[1] / primeiro[1]) ** (1 / (ultimo[0] - primeiro[0])) - 1) * 100 if len(pares) > 1 and all(v > 0 for _, v in pares) else None
    media = sum(v for _, v in pares) / len(pares)
    variacoes = [(a, _rel(v, serie.get(a - 1))) for a, v in pares if a - 1 in anos]
    altas = [(a, v) for a, v in variacoes if v is not None and v > 0]
    quedas = [(a, v) for a, v in variacoes if v is not None and v < 0]
    alta = max(altas, key=lambda p: p[1], default=None)
    queda = min(quedas, key=lambda p: p[1], default=None)
    def anual(par):
        return None if par is None else dict(ano=par[0], ano_base=par[0]-1, valor=par[1], texto=_delta_fmt(lambda x: format_percentage(x, 2), par[1]))
    d = dict(indicador=i.rotulo, maximo=_linha(i, *maximo), minimo=_linha(i, *minimo), media=media,
             cagr_pct=cagr, maior_alta=anual(alta), maior_queda=anual(queda))
    return _resp(d, dict(media=_fmt(i, media), cagr=format_percentage(cagr, 2)), i.unidade, periodo=anos, avisos=_aviso(ctx, anos))


def projetar_indicador(ctx, indicador):
    i = _ind(ctx, indicador)
    if i not in PROJETAVEIS:
        return _erro('O painel não oferece projeção para esse indicador.')
    pares = [(a, v) for a, v in sorted(_serie(ctx, i).items()) if v is not None]
    previsao = prever_ridge(ctx.metrics, i.coluna)
    linhas = [_linha(i, int(a), float(v)) for a, v in zip(previsao['Ano'], previsao['Valor previsto'])]
    ultimo, recente = pares[-1], pares[max(0, len(pares)-4)]
    for linha in linhas:
        linha['variacao_pct'] = _rel(linha['valor'], ultimo[1])
        linha['variacao_texto'] = _delta_fmt(lambda x: format_percentage(x, 2), linha['variacao_pct'])
    var = _rel(ultimo[1], recente[1])
    avisos = [f'Projeção exploratória (regressão Ridge sobre {len(pares)} observações anuais, não validada).', 'Sem intervalo de confiança; usa o histórico completo, independentemente do filtro.']
    if (ultimo[1] - recente[1]) * (linhas[0]['valor'] - ultimo[1]) < 0:
        avisos.append(f'A projeção diverge da tendência recente observada entre {recente[0]} e {ultimo[0]}.')
    return _resp(dict(indicador=i.rotulo, linhas=linhas, modelo='Ridge, α=1,0', n_observacoes=len(pares), ultimo_real=_linha(i, *ultimo), variacao_recente_pct=var, periodo_recente=[recente[0], ultimo[0]]), [r['texto'] for r in linhas], i.unidade, RIDGE, [a for a, _ in pares], avisos)


def buscar_registros_brutos(ctx, termo, ano_documento=None, tabela=None, somente_revisao_manual=False, limite=15):
    if not isinstance(termo, str) or not termo.strip() or len(termo) > 120 or type(limite) is not int or limite < 1:
        return _erro('Informe um termo de busca e um limite positivo.')
    if ano_documento is not None:
        _anos(ctx, [ano_documento])
    df = ctx.raw
    if df.empty or 'campo_original' not in df:
        return _erro('A base de registros extraídos não está disponível.')
    i = resolver(termo)
    termos = i.termos if i and i.termos else (termo,)
    campos = df['campo_original'].fillna('').map(normalizar)
    mascara = campos.map(lambda c: any(normalizar(t.strip()) in c for t in termos))
    mascara &= df['ano_documento'].isin([ano_documento] if ano_documento is not None else _anos(ctx, None))
    if tabela is not None:
        mascara &= df['tabela_origem'].fillna('').map(normalizar).eq(normalizar(tabela.strip()))
    if somente_revisao_manual:
        mascara &= df['status_validacao'].eq('revisao_manual')
    df = df.loc[mascara].sort_values([c for c in ('ano_documento', 'pagina_origem', 'ordem_linha_pagina', 'posicao_coluna') if c in df], kind='stable')
    linhas = []
    def campo(row, chave):
        v = row.get(chave)
        return texto_dado(v) if pd.notna(v) else 'não informado'
    def indice(row, chave):
        v = row.get(chave)
        return str(int(v)) if pd.notna(v) and str(v).replace('.0', '').isdigit() else campo(row, chave)
    for row in df.head(min(limite, 30)).to_dict('records'):
        citacao = f"{campo(row,'arquivo_origem')}, p. {indice(row,'pagina_origem')}, {campo(row,'tabela_origem')}, coluna {indice(row,'posicao_coluna')}"
        item = {k: campo(row, k) for k in ('campo_original', 'valor_original', 'unidade_original', 'status_validacao', 'confianca_extracao')}
        valor = _valor(row.get('valor_numerico'))
        item.update(citacao=citacao, valor_numerico=valor, valor_formatado=(format_number(valor, 0 if valor.is_integer() else 2) if valor is not None and item['unidade_original'] == 'eur milhoes' else item['valor_original']))
        linhas.append(item)
    contagem = {str(int(a)): int(n) for a, n in df['ano_documento'].value_counts().sort_index().items()}
    return _resp(dict(total_encontrado=len(df), contagem_por_ano=contagem, linhas=linhas), fonte=RAW,
                 periodo=[int(a) for a in contagem], avisos=[*RESSALVAS, *_aviso(ctx, [ano_documento] if ano_documento else [])],
                 citacoes=[r['citacao'] for r in linhas])


def notas_e_correcoes(ctx, topico=None):
    linhas = []
    termos = normalizar(topico or '').split()
    for aba, df in ctx.notes.items():
        for valores in df.itertuples(index=False, name=None):
            texto = ' | '.join(texto_dado(x) for x in valores if pd.notna(x))
            if texto and all(t in normalizar(f'{aba} {texto}') for t in termos):
                linhas.append(dict(aba=aba, texto=texto[:480]))
    return _resp(dict(linhas=linhas[:30], total=len(linhas), correcoes_extracao=len(ctx.notes.get('correcoes_aplicadas', []))),
                 citacoes=list(dict.fromkeys(r['aba'] for r in linhas[:30])),
                 avisos=[] if linhas else ['Nenhuma nota disponível para esse tópico.'])


def qualidade_dos_dados(ctx):
    dados = validation_report(ctx.metrics, ctx.raw)
    for campo in ('status_validacao', 'confianca_extracao', 'unidade_original'):
        dados[campo] = {texto_dado(k): int(v) for k, v in ctx.raw[campo].value_counts(dropna=True).head(10).items()} if campo in ctx.raw else {}
    dados['tabela_nao_informada_pct'] = (float(ctx.raw['tabela_origem'].fillna('nao_informado').map(normalizar).eq('nao_informado').mean() * 100)
                                          if len(ctx.raw) and 'tabela_origem' in ctx.raw else None)
    return _resp(dados, dict(tabela_nao_informada=format_percentage(dados['tabela_nao_informada_pct'], 2)), periodo=_base(ctx), avisos=RESSALVAS)


def gerar_grafico(ctx, tipo, indicadores, anos=None):
    from components import charts
    from plotly import graph_objects as go
    itens = [_ind(ctx, i) for i in indicadores]
    anos = _anos(ctx, anos)
    grafico = go.Figure()
    dados = ctx.metrics.loc[ctx.metrics['Ano'].isin(anos)].sort_values('Ano')
    avisos = _aviso(ctx, anos)
    if tipo == 'projecao':
        if len(itens) != 1:
            return _erro('Escolha um indicador para a projeção.')
        i = itens[0]
        p = projetar_indicador(ctx, i.id)
        if not p['ok']:
            return p
        h = sorted((a, v) for a, v in _serie(ctx, i).items() if v is not None)
        grafico.add_scatter(x=[a for a,v in h], y=[v for a,v in h], name='Histórico real', mode='lines+markers')
        pares = [h[-1]] + [(r['ano'], r['valor']) for r in p['dados']['linhas']]
        grafico.add_scatter(x=[a for a,v in pares], y=[v for a,v in pares], name='Projeção exploratória', mode='lines+markers', line=dict(dash='dash'))
        anos, avisos = p['periodo'], p['avisos']
    elif tipo in ('margens', 'liquidez', 'capital_de_giro'):
        grafico = {'margens': charts.margins, 'liquidez': charts.liquidity, 'capital_de_giro': charts.working_capital}[tipo](dados)
    elif tipo in ('linha', 'barra'):
        if not itens or len({i.unidade for i in itens}) != 1:
            return _erro('Escolha indicadores com a mesma unidade para o gráfico.')
        for i in itens:
            valores = _serie(ctx, i)
            params = dict(x=anos, y=[valores[a] for a in anos], name=i.rotulo)
            grafico.add_bar(**params) if tipo == 'barra' else grafico.add_scatter(**params, mode='lines+markers')
    else:
        return _erro('Tipo de gráfico não disponível.')
    titulo = {'margens': 'Margens', 'liquidez': 'Liquidez', 'capital_de_giro': 'Capital de giro'}.get(tipo) or ', '.join(i.rotulo for i in itens)
    if tipo in ('linha', 'barra', 'projecao'):
        grafico.update_yaxes(title=itens[0].unidade)
        grafico = charts.base_layout(grafico, titulo) or grafico
    descricao = f'Gráfico gerado: {titulo}.'
    ctx.figuras.append(grafico)
    return _resp(descricao, fonte=RIDGE if tipo == 'projecao' else BASE, periodo=anos, avisos=avisos)


_S = {'type':'string', 'maxLength':120, 'minLength':1}
_A = {'type':'integer'}
_ANOS = {'type':'array', 'items':_A, 'minItems':1, 'maxItems':30}
_I = {'indicador':_S}
_DEFS = [
    (listar_indicadores, 'Liste o catálogo; não use para consultar valores.', {}, []),
    (consultar_indicador, 'Consulte valores oficiais por ano; não use para buscar evidência em PDF.', dict(_I, anos=_ANOS), ['indicador']),
    (comparar_periodos, 'Compare dois anos explícitos; não confunda percentuais com pontos percentuais.', dict(_I, ano_base=_A, ano_comparado=_A), ['indicador','ano_base','ano_comparado']),
    (estatisticas_indicador, 'Calcule extremos, média e variações; não use para estimar o futuro.', dict(_I, anos=_ANOS), ['indicador']),
    (projetar_indicador, 'Projete pelo painel com o histórico completo; não trate as saídas como valores reais.', _I, ['indicador']),
    (buscar_registros_brutos, 'Busque evidências de PDF por termo; não use como fonte oficial nem agregue valores.', dict(termo=_S, ano_documento=_A, tabela=_S, somente_revisao_manual={'type':'boolean'}, limite=dict(_A, minimum=1)), ['termo']),
    (notas_e_correcoes, 'Consulte fórmulas e correções documentadas; não use para consultar séries.', {'topico':_S}, []),
    (qualidade_dos_dados, 'Consulte validações e limitações; não use como medida financeira.', {}, []),
    (gerar_grafico, 'Gere um gráfico no painel; não use para afirmar valores que não retornaram em outra ferramenta.', dict(tipo={'type':'string','enum':['linha','barra','margens','liquidez','capital_de_giro','projecao']}, indicadores={'type':'array','items':_S,'maxItems':5}, anos=_ANOS), ['tipo','indicadores']),
]
ESQUEMAS = [dict(name=f.__name__, description=d, parameters=dict(type='object', properties=p, required=r, additionalProperties=False)) for f,d,p,r in _DEFS]
REGISTRO = {f.__name__: (f, p, r) for f,_,p,r in _DEFS}


def _validar(v, s):
    tipo = s['type']
    if tipo == 'array':
        return type(v) is list and s.get('minItems',0) <= len(v) <= s['maxItems'] and all(_validar(item,s['items']) for item in v)
    if tipo == 'string':
        return type(v) is str and s.get('minLength',1) <= len(v.strip()) <= s.get('maxLength',120) and ('enum' not in s or v in s['enum'])
    if tipo == 'integer':
        return type(v) is int and s.get('minimum',-10**9) <= v <= 10**9
    return type(v) is bool


def executar(ctx, nome, args):
    if nome not in REGISTRO or not isinstance(args, dict):
        return _erro('Ferramenta ou argumentos inválidos.')
    f, propriedades, obrigatorios = REGISTRO[nome]
    args = {k:v for k,v in args.items() if not (k in propriedades and k not in obrigatorios and v is None)}
    if any(k not in args for k in obrigatorios) or any(k not in propriedades or not _validar(v, propriedades[k]) for k,v in args.items()):
        return _erro('Argumentos incompatíveis com a ferramenta.')
    try:
        return f(ctx, **args)
    except ValueError as erro:
        if str(erro) in ('Há anos fora da base histórica.', 'Informe uma lista de anos não vazia.', 'Indicador indisponível ou ambíguo. Para capital de giro, indique líquido ou operacional reportado.'):
            return _erro(str(erro))
        return _erro('Não foi possível calcular com os dados disponíveis.')
    except Exception as erro:
        logging.getLogger(__name__).warning('Falha de ferramenta: %s (%s)', nome, type(erro).__name__)
        return _erro('Não foi possível concluir essa consulta.')
