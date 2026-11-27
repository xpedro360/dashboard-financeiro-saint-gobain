from contextlib import nullcontext
from types import SimpleNamespace as N
import sys
import streamlit as st
from utils.chat.config import Config, configurar
from utils.chat.llm import AnthropicProvider, OpenAIProvider, _args_json, criar_provedor
from utils.chat.tools import ESQUEMAS


class D(N):
    def model_dump(self, **kwargs):
        return vars(self)


class Fluxo(list):
    def __enter__(self): return self
    def __exit__(self, *_): return False


def test_openai_stream(monkeypatch):
    argumentos = []
    def criar(**kw):
        argumentos.append(kw)
        u = D(total_tokens=12)
        def delta(conteudo=None, calls=None):
            return N(choices=[N(delta=N(content=conteudo, tool_calls=calls))], usage=None)
        partes = Fluxo([delta('texto'), delta(calls=[N(index=0,id='abc',function=N(name='listar_indicadores',arguments='{'))]),
            delta(calls=[N(index=0,id=None,function=N(name=None,arguments='}'))]), N(choices=[],usage=u)])
        if not kw['stream']:
            return N(choices=[N(message=N(content='fim',tool_calls=[]))], usage=u)
        return partes
    def cliente(**kw):
        assert kw['max_retries'] == 0
        return nullcontext(N(chat=N(completions=N(create=criar))))
    monkeypatch.setitem(sys.modules,'openai',N(OpenAI=cliente))
    prov = criar_provedor(Config('openai','teste','ficticia'))
    eventos = list(prov.complete('s',[dict(role='user',content='Oi')],ESQUEMAS,True,50,10))
    assert eventos[1]['args'] == {} and eventos[2]['uso']['total_tokens'] == 12
    assert argumentos[0]['max_completion_tokens']==50 and 'temperature' not in argumentos[0]
    m = [dict(role='assistant',content='',calls=[eventos[1]]),dict(role='tool',id='abc',content='dado')]
    prov = OpenAIProvider(Config('openai','teste','ficticia','https://example.invalid',0.2))
    assert list(prov.complete('s',m,[],False,50,10))[0]['texto']=='fim'
    assert argumentos[1]['messages'][-1]['tool_call_id'] == 'abc'
    assert argumentos[1]['max_tokens']==50 and argumentos[1]['temperature']==0.2
    assert _args_json('[]') == _args_json('{') == {'__invalido':True}


def test_anthropic_stream(monkeypatch):
    argumentos = []
    msg = N(content=[D(type='text',text='Olá'),D(type='tool_use',id='abc',name='listar_indicadores',input={})],usage=D(input_tokens=12))
    def stream(**kw):
        argumentos.append(kw)
        return nullcontext(N(text_stream=['O','lá'],get_final_message=lambda:msg))
    def create(**kw):
        argumentos.append(kw)
        return msg
    monkeypatch.setitem(sys.modules,'anthropic',N(Anthropic=lambda **_: nullcontext(N(messages=N(stream=stream,create=create)))))
    prov = criar_provedor(Config('anthropic','teste','ficticia',temperatura=0.1))
    l = list(prov.complete('s',[dict(role='user',content='Oi')],ESQUEMAS,True,50,10))
    assert l[2]['id']=='abc' and ''.join(e['texto'] for e in l[:2])=='Olá'
    m = [dict(role='assistant',content='Olá',calls=[l[2]]),dict(role='tool',id='abc',content='dado'),dict(role='tool',id='def',content='dado 2')]
    assert list(prov.complete('s',m,[],False,50,10))[-1]['uso']['input_tokens']==12
    assert len(argumentos[1]['messages'][-1]['content']) == 2
    assert argumentos[0]['extra_body']['temperature'] == 0.1
    m[0]['blocos'] = l[-1]['blocos']
    list(prov.complete('s',m,[],False,50,10))
    assert argumentos[-1]['messages'][0]['content'] == l[-1]['blocos']


def test_config(monkeypatch):
    class Ausente:
        def get(self, nome): raise FileNotFoundError
    monkeypatch.setattr(st,'secrets',Ausente())
    monkeypatch.setenv('LLM_PROVIDER','auto')
    monkeypatch.setenv('OPENAI_API_KEY','ficticia')
    monkeypatch.delenv('ANTHROPIC_API_KEY',raising=False)
    monkeypatch.setenv('LLM_MODEL','modelo-teste')
    monkeypatch.setenv('CHAT_RATE_LIMIT','500')
    monkeypatch.setenv('CHAT_TIMEOUT_S','ruim')
    monkeypatch.setenv('CHAT_TEMPERATURE','nan')
    cfg = configurar()
    assert cfg.provedor=='openai' and cfg.taxa==100 and cfg.timeout==45 and cfg.temperatura is None
    assert 'ficticia' not in repr(cfg)
    monkeypatch.setattr(st,'secrets',dict(LLM_PROVIDER='offline',CHAT_DEBUG=True))
    assert configurar().provedor=='offline' and configurar().debug


def test_online_no_app_com_provedor_simulado(monkeypatch):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    from test_chat import FakeProvider, call, texto
    import utils.chat.llm as llm
    monkeypatch.setenv('LLM_PROVIDER','openai')
    monkeypatch.setenv('LLM_MODEL','modelo-teste')
    monkeypatch.setenv('OPENAI_API_KEY','credencial-ficticia')
    monkeypatch.setattr(llm,'criar_provedor',lambda cfg:FakeProvider([call()],[texto('Receita em 2025: € '),texto('46.483 mi.')]))
    app = AppTest.from_file(Path('app.py').resolve(), default_timeout=50).run()
    assert not app.exception
    app.chat_input(key='chat_input').set_value('Qual foi a receita em 2025?').run()
    assert not app.exception
    assert any('€ 46.483 mi' in x.value for x in app.markdown)
    assert app.session_state['chat_memoria']['indicador'] == 'receita'
    assert 'credencial-ficticia' not in repr(app.session_state)
