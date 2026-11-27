from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_pergunta_app_offline(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER','offline')
    app = AppTest.from_file(Path('app.py').resolve(), default_timeout=50).run()
    assert not app.exception
    assert app.chat_input(key='chat_input') is not None
    app.multiselect(key='years').set_value([2023,2024,2025]).run()
    app.chat_input(key='chat_input').set_value('Qual foi a receita em 2025?').run()
    assert not app.exception
    assert len(app.chat_message) == 2
    assert any('€ 46.483 mi' in x.value for x in app.markdown)
    assert any(e.label == 'Fontes e cálculos' for e in app.expander)
    app.button(key='chat_sug_3').click().run()
    assert not app.exception and len(app.chat_message) == 4
    assert any('Gráfico gerado' in x.value for x in app.markdown)
    app.button(key='chat_nova').click().run()
    assert not app.exception and not app.chat_message
    next(b for b in app.button if b.label == 'Limpar filtros').click().run()
    assert not app.exception and app.multiselect(key='years').value == list(range(2020,2026))
