"""Configuração por execução; credenciais não fazem parte do estado da sessão."""
import os
from dataclasses import dataclass, field
from math import isfinite


@dataclass(frozen=True)
class Config:
    provedor: str = 'offline'
    modelo: str = ''
    chave: str = field(default='', repr=False)
    base_url: str = field(default='', repr=False)
    temperatura: float | None = None
    tokens: int = 1024
    timeout: int = 45
    iteracoes: int = 6
    historico: int = 8
    caracteres: int = 1000
    taxa: int = 20
    debug: bool = False


def configurar():
    import streamlit as st
    def obter(nome, padrao=''):
        try:
            segredo = st.secrets.get(nome)
            if segredo is not None:
                return segredo
        except (FileNotFoundError, KeyError, ValueError):
            pass
        return os.getenv(nome, padrao)
    def inteiro(nome, padrao, teto):
        try:
            return min(teto, max(1, int(obter(nome, padrao))))
        except (ValueError, TypeError):
            return padrao
    p = str(obter('LLM_PROVIDER', 'auto')).strip().lower()
    a, o = (str(obter(k)).strip() for k in ('ANTHROPIC_API_KEY', 'OPENAI_API_KEY'))
    modelo = str(obter('LLM_MODEL')).strip()
    if p == 'auto':
        p = 'anthropic' if a else 'openai' if o else 'offline'
    chave = {'anthropic': a, 'openai': o}.get(p, '')
    if not chave or not modelo:
        p, chave, modelo = 'offline', '', ''
    try:
        temp = float(obter('CHAT_TEMPERATURE'))
        if not isfinite(temp) or not 0 <= temp <= 2:
            temp = None
    except (ValueError, TypeError):
        temp = None
    return Config(p, modelo, chave, str(obter('OPENAI_BASE_URL')) if p == 'openai' else '', temp,
        inteiro('CHAT_MAX_OUTPUT_TOKENS', 1024, 16384), inteiro('CHAT_TIMEOUT_S', 45, 180),
        inteiro('CHAT_MAX_TOOL_ITERATIONS', 6, 12), inteiro('CHAT_MAX_HISTORY_TURNS', 8, 30),
        inteiro('CHAT_MAX_INPUT_CHARS', 1000, 8000), inteiro('CHAT_RATE_LIMIT', 20, 100),
        str(obter('CHAT_DEBUG')).lower() in ('true', '1', 'sim'))
