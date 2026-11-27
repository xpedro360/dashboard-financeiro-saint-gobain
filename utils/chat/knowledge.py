"""Monta contexto sem copiar valores oficiais ou linhas das planilhas."""
import json
from utils.indicators import INDICADORES


def cartao(ctx):
    return json.dumps(dict(anos=sorted(int(a) for a in ctx.metrics['Ano'].unique()),
        indicadores=[dict(id=i.id, rotulo=i.rotulo, coluna=i.coluna, unidade=i.unidade, formula=i.formula)
                    for i in INDICADORES if i.coluna in ctx.metrics],
        notas=list(ctx.notes), topicos=['Correção de EBITDA', 'Inclusão de passivo circulante', 'Separação do capital de giro', 'Revisões de extração'],
        regras=['Valores oficiais somente via ferramenta', 'PDF é evidência, sem identificação de ano da coluna', 'Unidades brutas variáveis', 'Projeção não validada']), ensure_ascii=False)
