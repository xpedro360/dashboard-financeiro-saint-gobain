"""Interface Streamlit do Assistente Financeiro, isolada por sessão."""
from html import escape
from inspect import signature
from pathlib import Path
from time import monotonic
from uuid import uuid4
import logging
import pandas as pd
import streamlit as st
from utils.data_loader import load_notes
from utils.chat.config import configurar
from utils.chat.guardrails import limitar_taxa, validar_entrada
from utils.chat.orchestrator import Resposta, responder
from utils.chat.tools import Contexto, REGISTRO
from utils.indicators import resolver

SEC = ('<hr class="section-divider"><section id="assistente">'
       '<span class="section-label">ASSISTENTE FINANCEIRO</span>'
       '<h2 class="section-title">Converse com os dados</h2>'
       '<p class="section-copy">Consulte indicadores, compare períodos e confira de onde vêm os valores.</p></section>')
LOGO = Path(__file__).resolve().parents[1] / 'assets/images/logo.jpg'
ROTULOS = dict(listar_indicadores='Listando indicadores', consultar_indicador='Consultando',
   comparar_periodos='Comparando', estatisticas_indicador='Calculando estatísticas', projetar_indicador='Calculando projeção',
   buscar_registros_brutos='Buscando evidências', notas_e_correcoes='Consultando notas',
   qualidade_dos_dados='Analisando qualidade', gerar_grafico='Gerando gráfico')


def _progresso(nome, args):
    base = ROTULOS.get(nome, 'Consultando o painel')
    i = resolver(args.get('indicador')) if isinstance(args, dict) else None
    anos = args.get('anos', []) if isinstance(args, dict) else []
    if not anos and isinstance(args, dict):
        anos = [args.get(k) for k in ('ano_base','ano_comparado','ano_documento')]
    anos = [str(a) for a in anos[:6] if type(a) is int and 1900 <= a <= 2100] if isinstance(anos, list) else []
    return ' '.join([base] + ([i.rotulo] if i else []) + ([' / '.join(anos)] if anos else [])) + '…'


def render_mensagem(m, debug, partes=()):
    avatar = str(LOGO) if LOGO.is_file() else '◼'
    with st.chat_message(m['role'], avatar=avatar if m['role']=='assistant' else None):
        if partes and hasattr(st, 'write_stream'):
            st.write_stream(iter(partes))
        else:
            st.markdown(m['content'])
        for fig in m.get('figuras', []):
            st.plotly_chart(fig['figura'], key=f"chat_fig_{m['id']}_{fig['indice']}", config={'displayModeBar':False})
        trilha = m.get('trilha', [])
        if trilha:
            with st.expander('Fontes e cálculos'):
                for item in trilha:
                    nome, dados = item['nome'], item['resultado']
                    st.text(f"{nome if nome in REGISTRO else 'Ferramenta não reconhecida'} | {dados.get('fonte', 'Consulta sem resultado')}")
                    st.json(item['argumentos'], expanded=False)
                    if not dados['ok']:
                        st.text(dados['erro'])
                        continue
                    if dados['periodo']:
                        st.caption('Período: ' + ', '.join(map(str, dados['periodo'])))
                    for aviso in dados['avisos']:
                        st.text(aviso)
                    for citacao in dados['citacoes'][:30]:
                        st.text(citacao)
                    d = dados['dados']
                    if isinstance(d, dict) and d.get('linhas'):
                        st.dataframe(pd.DataFrame(d['linhas'][:8]), hide_index=True)
                    elif nome in ('comparar_periodos','estatisticas_indicador','qualidade_dos_dados'):
                        st.json(d, expanded=False)
        if debug and m['role']=='assistant':
            with st.expander('Detalhes técnicos'):
                st.json(m.get('tecnico', {}), expanded=False)


def _reiniciar():
    for k in ('chat_messages','chat_pending','chat_memoria','chat_session_id'):
        st.session_state.pop(k, None)


def _pendente(texto=None):
    texto = st.session_state.get('chat_input', '') if texto is None else texto
    if texto and texto.strip():
        st.session_state['chat_pending'] = texto


def render_chatbot(metrics, raw, filtered, selected):
    """Adiciona o chat entre leitura automática e dados, sem alterar os filtros."""
    st.markdown(SEC, unsafe_allow_html=True)

    @getattr(st, 'fragment', lambda f: f)
    def render_chat():
        cfg = configurar()
        estado = st.session_state
        for k, padrao in [('chat_messages', []), ('chat_rate_log', []), ('chat_memoria', {})]:
            estado.setdefault(k, padrao)
        if 'chat_session_id' not in estado:
            estado['chat_session_id'] = uuid4().hex
        anos = sorted(int(a) for a in selected)
        modo = 'Offline' if cfg.provedor == 'offline' else f'IA: {cfg.provedor}'
        st.caption(f"{modo} | Período do painel: {', '.join(map(str, anos))}")
        st.caption('No modo online, perguntas e dados consultados são enviados ao provedor de IA configurado.')
        st.button('Nova conversa', key='chat_nova', on_click=_reiniciar)
        bloqueado = bool(estado.get('chat_pending'))
        sugestoes = [f'Qual foi a receita em {anos[-1]}?',
                    f'Compare o EBITDA de {anos[0]} e {anos[-1]}' if len(anos)>1 else f'Qual foi o EBITDA em {anos[-1]}?',
                    'Como está o capital de giro?', 'Mostre um gráfico de liquidez', 'Qual a projeção de receita para 2026?']
        for n,(col,pergunta) in enumerate(zip(st.columns(5), sugestoes)):
            col.button(pergunta, key=f'chat_sug_{n}', on_click=_pendente, args=(pergunta,), disabled=bloqueado)
        opcoes = signature(st.container).parameters
        janela = st.container(**({'height':520, 'border':True} if {'height','border'} <= set(opcoes) else {}))
        for m in estado['chat_messages']:
            with janela:
                render_mensagem(m, cfg.debug)
        if not estado['chat_messages'] and not bloqueado:
            janela.info('Escolha uma sugestão ou escreva uma pergunta sobre o painel.')
        with st.container():
            st.chat_input('Pergunte sobre o balanço financeiro', key='chat_input', max_chars=cfg.caracteres, on_submit=_pendente, disabled=bloqueado)
            st.caption(f'Limite: {cfg.caracteres} caracteres por pergunta.')
        if bloqueado:
            pergunta = estado.pop('chat_pending')
            mensagens = estado['chat_messages']
            historico = [{k:m[k] for k in ('role','content')} for m in mensagens if m.get('historico', False)]
            permitido = limitar_taxa(estado['chat_rate_log'], monotonic(), cfg.taxa)
            erro = validar_entrada(pergunta, cfg.caracteres)
            usuario = dict(role='user', content=escape(pergunta,quote=False) if permitido and not erro else 'Pergunta não enviada.', id=uuid4().hex, historico=permitido and not erro)
            mensagens.append(usuario)
            with janela:
                render_mensagem(usuario, cfg.debug)
                ctx = Contexto(metrics, raw, {}, anos)
                if permitido and not erro:
                    status = st.status('Consultando o painel…', expanded=False) if hasattr(st,'status') else None
                    def progresso(nome, args):
                        if status:
                            status.update(label=_progresso(nome, args))
                    try:
                        ctx.notes = load_notes()
                        r = responder(ctx, pergunta, cfg, estado['chat_memoria'], historico, on_evento=progresso)
                    except Exception as exc:
                        logging.getLogger(__name__).warning('Falha no assistente (%s)',type(exc).__name__)
                        r = Resposta('Não consegui consultar o painel agora. Tente novamente.')
                    if status:
                        status.update(label='Consulta concluída', state='complete')
                else:
                    r = Resposta(erro if permitido else 'Limite de perguntas atingido. Aguarde alguns minutos e tente novamente.')
                m = dict(role='assistant', content=r.texto, id=uuid4().hex, historico=permitido and not erro,
                         trilha=r.trilha, figuras=[dict(indice=i,figura=f) for i,f in enumerate(ctx.figuras)],
                         tecnico=dict(modo=r.modo, modelo=cfg.modelo if r.modo!='offline' else '', latencia_s=round(r.latencia,3), tokens=r.uso))
                mensagens.append(m)
                render_mensagem(m, cfg.debug, r.partes)
            estado['chat_messages'] = mensagens[-60:]
            st.rerun()

    render_chat()
