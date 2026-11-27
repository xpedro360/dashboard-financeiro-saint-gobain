import os
import pytest
from utils.chat.config import configurar
from utils.chat.orchestrator import responder
from utils.chat.tools import Contexto
from test_ferramentas import bases


@pytest.mark.live
@pytest.mark.skipif(os.getenv('RUN_LIVE_CHAT') != '1', reason='Teste remoto desativado por padrão.')
def test_provedor_real(bases):
    cfg = configurar()
    if cfg.provedor == 'offline':
        pytest.skip('Configure uma chave e um modelo para o provedor.')
    r = responder(Contexto(*bases, [2025]), 'Qual foi a receita em 2025? Use a ferramenta.', cfg)
    assert r.modo == cfg.provedor and '46.483' in r.texto and r.trilha
