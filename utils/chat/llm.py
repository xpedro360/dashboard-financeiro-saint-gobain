"""Protocolo de eventos e roteamento determinístico offline."""
import re
from typing import Protocol
from utils.indicators import normalizar, resolver
from .prompts import EXEMPLOS
from .tools import executar
from utils.formatting import format_number


class LLMProvider(Protocol):
    def complete(self, system, messages, tools, stream, max_tokens, timeout):
        """Emite eventos de texto, chamadas de ferramentas e uso."""


def _linha(d):
    return f"{d['ano']}: {d['texto']}"


def _formatar(nome, r, q, anos):
    if not r['ok']:
        return f"{r['erro']} {r['sugestao']}"
    d, f = r['dados'], r['formatado']
    if nome == 'consultar_indicador':
        texto = f"**{d['indicador']}** | " + '; '.join(map(_linha, d['linhas'])) + '.'
    elif nome == 'comparar_periodos':
        medida = f"{f['pp']} (pontos percentuais); {f['relativa']} (variação relativa)" if f['pp'] != 'n/d' else f"{f['diferenca']} ({f['relativa']}, variação relativa)"
        texto = f"**{d['indicador']}: {d['direcao']}** de {_linha(d['base'])} para {_linha(d['comparado'])}. Variação: {medida}."
    elif nome == 'estatisticas_indicador':
        if re.search('maior alta|maior queda', q):
            k = 'maior_alta' if 'maior alta' in q else 'maior_queda'
            v = d[k]
            texto = f"**{d['indicador']}**: {v['texto']} de {v['ano_base']} para {v['ano']}." if v else 'Não há par de anos consecutivos com variação nessa direção no período.'
        elif 'media' in q or 'cagr' in q:
            texto = f"**{d['indicador']}**: média de {f['media']}; taxa composta anual (CAGR): {f['cagr']}."
        else:
            k = 'minimo' if re.search('minim|menor|pior', q) else 'maximo'
            texto = f"**{d['indicador']}** ({'mínimo' if k == 'minimo' else 'máximo'}): {_linha(d[k])}."
        texto += ' Período: ' + ', '.join(map(str, r['periodo'])) + '.'
    elif nome == 'projetar_indicador':
        linhas = [l for l in d['linhas'] if not anos or l['ano'] in anos]
        texto = f"**{d['indicador']} | Projeção exploratória**: " + '; '.join(f"{_linha(l)} ({l['variacao_texto']} vs. {d['ultimo_real']['ano']})" for l in linhas) + '.' if linhas else 'O modelo do painel não oferece projeção para o ano solicitado.'
    elif nome == 'buscar_registros_brutos':
        texto = f"Encontrei **{format_number(d['total_encontrado'])} registros** como evidência, não como valor oficial."
        texto += ''.join(f"\n\n- {row['citacao']}: {row['valor_formatado']} ({row['unidade_original']})." for row in d['linhas'][:5])
    elif nome == 'notas_e_correcoes':
        texto = f"**Notas e correções.** Há {d['correcoes_extracao']} correções na aba de extração."
        texto += ''.join(f"\n\n- {r['texto']} ({r['aba']})." for r in d['linhas'][:5])
    elif nome == 'qualidade_dos_dados':
        texto = f"A base consolidada cobre **{d['anos']}** e há {format_number(d['linhas_raw'])} registros extraídos. Tabela não informada: {f['tabela_nao_informada']}."
    elif nome == 'listar_indicadores':
        texto = '**Indicadores disponíveis:** ' + ', '.join(x['rotulo'] for x in d) + '.'
    else:
        texto = d + ' Período: ' + ', '.join(map(str, r['periodo'])) + '.'
    return texto + ('\n\n' + ' '.join(r['avisos']) if r['avisos'] else '')


class OfflineProvider:
    """Traduz perguntas reconhecidas em chamadas às mesmas ferramentas online."""
    def responder(self, ctx, pergunta, memoria, on_evento):
        q = normalizar(pergunta)
        anos = list(dict.fromkeys(int(x) for x in re.findall(r'\b(?:19|20|21)\d{2}\b', q)))
        if len(anos) == 2 and re.search(r'\b(?:19|20|21)\d{2}\s*(?:a|ate|[-–])\s*(?:19|20|21)\d{2}\b', q) and not re.search('compar|variou|caiu|cresceu', q) and 0 < anos[1]-anos[0] < 30:
            anos = list(range(anos[0], anos[1]+1))
        i = resolver(q, parcial=True)
        continuacao = bool(re.match(r'^(e |agora |e\?|em |quanto|compare)', q))
        i = i or (resolver(memoria.get('indicador')) if continuacao and 'capital de giro' not in q else None)
        anos_ref = anos or (memoria.get('anos') if continuacao and not re.search('compar|proje|previ', q) else None)
        recorte = sorted(ctx.anos_painel)
        ultima = max(recorte)
        if 'ultimo ano' in q or 'mais recente' in q:
            anos_ref = anos or [ultima]
        chamadas = []
        def incluir(nome, **args):
            chamadas.append((nome, {k:v for k,v in args.items() if v is not None}))
        id_ = i.id if i else None
        futuro = re.search('proje|previs|ridge|estimat', q)
        grafico = re.search('grafico|visualiz', q)
        if re.search('qualidade|confianca|duplicidade|validacao dos dados', q):
            incluir('qualidade_dos_dados')
        elif re.search('porque|por que|corrig|correc|notas?|formula|metodologia', q):
            topico = ' '.join([i.rotulo, *map(str, anos)]) if i else None
            incluir('notas_e_correcoes', topico=topico)
        elif re.search('registros|evidencia|\bpdf\b', q):
            aspas = re.search(r"['\"‘“]([^'\"’”]+)['\"’”]", pergunta)
            termo = aspas[1] if aspas else (id_ or ('goodwill' if 'goodwill' in q else None))
            if not termo:
                busca = re.search(r'(?:busque|procure|mostre)\s+(.+?)\s+(?:nos registros|no pdf)', q)
                termo = busca[1] if busca else None
            if termo:
                incluir('buscar_registros_brutos', termo=termo, ano_documento=anos[0] if anos else None, somente_revisao_manual='revisao manual' in q)
        elif grafico:
            tipo = ('projecao' if futuro else 'margens' if 'margens' in q else 'liquidez' if id_ == 'liquidez' else
                    'capital_de_giro' if 'capital de giro' in q and not i else 'barra' if 'barra' in q else 'linha')
            incluir('gerar_grafico', tipo=tipo, indicadores=[id_] if i else [] if tipo in ('margens','capital_de_giro') else ['receita'], anos=None if futuro else anos_ref)
            if futuro:
                incluir('projetar_indicador', indicador=id_ or 'receita')
        elif futuro and i:
            incluir('projetar_indicador', indicador=id_)
        elif 'capital de giro' in q and not i:
            alvo = anos_ref or [ultima]
            incluir('consultar_indicador', indicador='capital_giro_liquido', anos=alvo)
            incluir('consultar_indicador', indicador='capital_giro_operacional', anos=alvo)
            if len(alvo) == 1 and alvo[0]-1 in set(ctx.metrics['Ano']):
                incluir('comparar_periodos', indicador='capital_giro_liquido', ano_base=alvo[0]-1, ano_comparado=alvo[0])
        elif re.search('maxim|minim|melhor|pior|maior|menor|media|cagr', q) and i:
            incluir('estatisticas_indicador', indicador=id_, anos=anos_ref)
        elif re.search('compar|variou|cresceu|caiu|variacao', q):
            periodo = anos[:2] if len(anos) >= 2 else [anos[0]-1, anos[0]] if anos else recorte[-2:]
            if len(periodo) < 2:
                return 'Selecione ou informe dois anos para comparar.', []
            id_ = id_ or 'receita'
            incluir('comparar_periodos', indicador=id_, ano_base=periodo[0], ano_comparado=periodo[1])
        elif i:
            incluir('consultar_indicador', indicador=id_, anos=anos_ref)
        elif 'indicadores' in q:
            incluir('listar_indicadores')
        trilha, textos = [], []
        for nome, args in chamadas:
            on_evento(nome, args)
            resultado = executar(ctx, nome, args)
            trilha.append(dict(nome=nome, argumentos=args, resultado=resultado))
            textos.append(_formatar(nome, resultado, q, [a for a in anos if futuro and a > max(ctx.metrics['Ano'])]))
        if any(t['resultado']['ok'] for t in trilha):
            if id_:
                memoria['indicador'] = id_
            if anos_ref and all(a in set(ctx.metrics['Ano']) for a in anos_ref):
                memoria['anos'] = anos_ref
            elif i and not continuacao:
                memoria.pop('anos', None)
        return '\n\n'.join(textos) or EXEMPLOS, trilha


def _args_json(texto):
    import json
    try:
        args = json.loads(texto or '{}')
        return args if isinstance(args, dict) else {'__invalido': True}
    except (ValueError, TypeError):
        return {'__invalido': True}


def _evento_chamada(id_, nome, args):
    return dict(tipo='tool_call', id=id_, nome=nome, args=args)


def _mensagens_openai(system, messages):
    import json
    saida = [dict(role='system', content=system)]
    for m in messages:
        item = dict(role=m['role'], content=m['content'])
        if m['role'] == 'tool':
            item['tool_call_id'] = m['id']
        if 'calls' in m:
            item['tool_calls'] = [dict(id=c['id'], type='function', function=dict(name=c['nome'], arguments=json.dumps(c['args'], ensure_ascii=False))) for c in m['calls']]
        saida.append(item)
    return saida


class OpenAIProvider:
    """Adapta Chat Completions, inclusive endpoints compatíveis."""
    def __init__(self, config):
        self.config = config

    def complete(self, system, messages, tools, stream, max_tokens, timeout):
        from openai import OpenAI
        cfg = self.config
        opcoes = dict(api_key=cfg.chave, max_retries=0)
        if cfg.base_url:
            opcoes['base_url'] = cfg.base_url
        args = dict(model=cfg.modelo, messages=_mensagens_openai(system, messages), stream=stream, timeout=timeout)
        args['max_tokens' if cfg.base_url else 'max_completion_tokens'] = max_tokens
        if tools:
            args['tools'] = [dict(type='function', function=t) for t in tools]
        if cfg.temperatura is not None:
            args['temperature'] = cfg.temperatura
        if stream and not cfg.base_url:
            args['stream_options'] = {'include_usage':True}
        with OpenAI(**opcoes) as client:
            resultado = client.chat.completions.create(**args)
            uso = None
            if not stream:
                m = resultado.choices[0].message
                if m.content:
                    yield dict(tipo='text_delta', texto=m.content)
                for c in m.tool_calls or []:
                    if c.type == 'function':
                        yield _evento_chamada(c.id,c.function.name,_args_json(c.function.arguments))
                uso = resultado.usage
            else:
                chamadas = {}
                with resultado as fluxo:
                    for parte in fluxo:
                        uso = getattr(parte,'usage',None) or uso
                        for escolha in parte.choices:
                            delta = escolha.delta
                            if delta.content:
                                yield dict(tipo='text_delta', texto=delta.content)
                            for c in delta.tool_calls or []:
                                registro = chamadas.setdefault(c.index, ['', '', ''])
                                if c.id:
                                    registro[0] = c.id
                                if c.function:
                                    registro[1] += c.function.name or ''
                                    registro[2] += c.function.arguments or ''
                for id_, nome, arg in (chamadas[i] for i in sorted(chamadas)):
                    yield _evento_chamada(id_, nome, _args_json(arg))
            yield dict(tipo='fim', uso=uso.model_dump() if uso is not None else None)


def _mensagens_anthropic(messages):
    saida = []
    for m in messages:
        if m['role'] == 'tool':
            bloco = dict(type='tool_result', tool_use_id=m['id'], content=m['content'])
            if saida and saida[-1]['role'] == 'user' and isinstance(saida[-1]['content'],list):
                saida[-1]['content'].append(bloco)
            else:
                saida.append(dict(role='user', content=[bloco]))
        elif 'calls' in m:
            blocos = m.get('blocos')
            if blocos is None:
                blocos = [dict(type='text',text=m['content'])] if m['content'] else []
                blocos += [dict(type='tool_use',id=c['id'],name=c['nome'],input=c['args']) for c in m['calls']]
            saida.append(dict(role='assistant', content=blocos))
        else:
            saida.append(dict(role=m['role'], content=m['content']))
    return saida


class AnthropicProvider:
    """Adapta Messages preservando blocos assinados no mesmo turno."""
    def __init__(self, config):
        self.config = config

    def complete(self, system, messages, tools, stream, max_tokens, timeout):
        from anthropic import Anthropic
        from inspect import signature
        cfg = self.config
        args = dict(model=cfg.modelo, system=system, messages=_mensagens_anthropic(messages), max_tokens=max_tokens, timeout=timeout)
        if tools:
            args['tools'] = [dict(name=t['name'],description=t['description'],input_schema=t['parameters']) for t in tools]
        with Anthropic(api_key=cfg.chave, max_retries=0) as client:
            metodo = client.messages.stream if stream else client.messages.create
            if cfg.temperatura is not None:
                if 'temperature' in signature(metodo).parameters:
                    args['temperature'] = cfg.temperatura
                else:
                    args['extra_body'] = {'temperature':cfg.temperatura}
            if stream:
                with metodo(**args) as fluxo:
                    for trecho in fluxo.text_stream:
                        yield dict(tipo='text_delta', texto=trecho)
                    msg = fluxo.get_final_message()
            else:
                msg = metodo(**args)
                for bloco in msg.content:
                    if bloco.type == 'text':
                        yield dict(tipo='text_delta', texto=bloco.text)
            for bloco in msg.content:
                if bloco.type == 'tool_use':
                    yield _evento_chamada(bloco.id, bloco.name, bloco.input)
            yield dict(tipo='fim', uso=msg.usage.model_dump(), blocos=[b.model_dump(exclude_none=True) for b in msg.content])


def criar_provedor(config):
    return {'openai': OpenAIProvider, 'anthropic': AnthropicProvider}[config.provedor](config)
