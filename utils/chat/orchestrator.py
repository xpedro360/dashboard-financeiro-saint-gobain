"""Controla chamadas, tentativas, limites e recuperação offline."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from html import escape
import json
import logging
import re
import time
from .guardrails import numeros_sem_fonte, validar_entrada
from .knowledge import cartao
from .llm import OfflineProvider
from .prompts import SISTEMA
from .tools import ESQUEMAS, executar
from utils.indicators import resolver


@dataclass
class Resposta:
    texto: str
    trilha: list = field(default_factory=list)
    modo: str = 'offline'
    uso: list = field(default_factory=list)
    latencia: float = 0
    partes: list = field(default_factory=list)


def _seguro(texto):
    texto = re.sub(r'!?\[([^\]]*)\]\([^\n)]*\)', r'\1', texto)
    texto = re.sub(r'(?:https?://|www\.)\S+', '[link removido]', texto, flags=re.I)
    return escape(texto, quote=False)


def _serializar(nome, r):
    if nome == 'gerar_grafico' and r['ok']:
        return r['dados']
    return '<DADOS>\n' + json.dumps(r, ensure_ascii=False, allow_nan=False, default=str) + '\n</DADOS>'


def _eventos(provedor, sistema, mensagens, ferramentas, config, pausa):
    for tentativa in range(3):
        try:
            return list(provedor.complete(sistema, mensagens, ferramentas, True, config.tokens, config.timeout))
        except Exception as erro:
            status = getattr(erro, 'status_code', None)
            temporario = status == 429 or (isinstance(status, int) and 500 <= status <= 599) or isinstance(erro, TimeoutError) or 'timeout' in type(erro).__name__.lower()
            if not temporario or tentativa == 2:
                raise
            pausa(0.5 * (2 ** tentativa))


def responder(ctx, pergunta, config, memoria=None, historico=(), provedor=None, on_evento=None, pausa=time.sleep):
    comeco = time.monotonic()
    memoria = {} if memoria is None else memoria
    evento = on_evento or (lambda *_: None)
    recusa = validar_entrada(pergunta, config.caracteres)
    if recusa:
        return Resposta(recusa)
    def offline(prefixo=''):
        texto, trilha = OfflineProvider().responder(ctx, pergunta, memoria, evento)
        return Resposta(_seguro(prefixo + texto), trilha, latencia=time.monotonic()-comeco)
    if config.provedor == 'offline' and provedor is None:
        return offline()
    figura_inicio = len(ctx.figuras)
    trilha, uso = [], []
    try:
        if provedor is None:
            from .llm import criar_provedor
            provedor = criar_provedor(config)
        sessao = dict(anos=ctx.anos_painel, ano_mais_recente=int(ctx.metrics['Ano'].max()), modo=config.provedor)
        sistema = SISTEMA.substitute(sessao=str(sessao), cartao=cartao(ctx))
        mensagens = [dict(role=m['role'], content=m['content'][:4000]) for m in list(historico)[-2*config.historico:] if m['role'] in ('user','assistant')]
        mensagens.append(dict(role='user', content=pergunta))
        for _ in range(config.iteracoes):
            eventos = _eventos(provedor, sistema, mensagens, ESQUEMAS, config, pausa)
            chamadas = [e for e in eventos if e['tipo'] == 'tool_call']
            partes = [e['texto'] for e in eventos if e['tipo'] == 'text_delta']
            uso.extend(e['uso'] for e in eventos if e['tipo'] == 'fim' and e.get('uso'))
            texto = ''.join(partes)
            if chamadas:
                if len(chamadas) > 8:
                    raise ValueError('Muitas chamadas em uma rodada')
                blocos = next((e.get('blocos') for e in eventos if e['tipo'] == 'fim'), None)
                mensagens.append(dict(role='assistant', content=texto, calls=chamadas, blocos=blocos))
                for c in chamadas:
                    evento(c['nome'], c['args'])
                def consultar(c):
                    return executar(ctx, c['nome'], c['args'])
                if len(chamadas) > 1 and all(c['nome'] != 'gerar_grafico' for c in chamadas):
                    with ThreadPoolExecutor(max_workers=4) as pool:
                        resultados = list(pool.map(consultar, chamadas))
                else:
                    resultados = [consultar(c) for c in chamadas]
                for c, r in zip(chamadas, resultados):
                    trilha.append(dict(nome=c['nome'], argumentos=c['args'], resultado=r))
                    mensagens.append(dict(role='tool', id=c['id'], content=_serializar(c['nome'],r)))
                continue
            if not texto.strip():
                break
            sem_fonte = numeros_sem_fonte(texto, [t['resultado'] for t in trilha])
            if sem_fonte:
                correcao = 'Retire ou corrija estes números não confirmados: ' + ', '.join(sem_fonte[:20]) + '. Use somente resultados já consultados.'
                eventos = _eventos(provedor, sistema + '\n' + correcao, mensagens, [], config, pausa)
                alternativas = [e['texto'] for e in eventos if e['tipo'] == 'text_delta']
                uso.extend(e['uso'] for e in eventos if e['tipo'] == 'fim' and e.get('uso'))
                partes = alternativas or partes
                texto = ''.join(partes)
                if numeros_sem_fonte(texto, [t['resultado'] for t in trilha]):
                    aviso = '\n\n⚠ Alguns valores não puderam ser verificados nas ferramentas.'
                    texto += aviso
                    partes = [texto]
            for item in reversed(trilha):
                i = resolver(item['argumentos'].get('indicador')) if isinstance(item['argumentos'], dict) else None
                if i and item['resultado']['ok']:
                    memoria.update(indicador=i.id, anos=item['resultado']['periodo'])
                    break
            seguro = _seguro(texto)
            partes = [seguro] if seguro != texto else partes
            return Resposta(seguro, trilha, config.provedor, uso, time.monotonic()-comeco, partes)
        fallback = offline('A consulta online atingiu o limite. Resposta offline quando disponível.\n\n')
        fallback.trilha = trilha + fallback.trilha
        return fallback
    except Exception as erro:
        logging.getLogger(__name__).warning('Provedor indisponível (%s)', type(erro).__name__)
        del ctx.figuras[figura_inicio:]
        return offline('O provedor de IA está indisponível. Consultei o painel no modo offline.\n\n')
