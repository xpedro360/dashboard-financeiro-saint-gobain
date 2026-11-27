import pytest
from utils.chat.tools import Contexto, executar
from utils.data_loader import load_metrics, load_raw, load_notes
from utils.forecasting import prever_ridge


@pytest.fixture(scope='session')
def bases():
    return load_metrics(), load_raw(), load_notes()


@pytest.fixture
def ctx(bases):
    return Contexto(*bases, [2020, 2022, 2025])


def test_valores(ctx):
    def f(nome, **args): return executar(ctx, nome, args)
    assert len(f('listar_indicadores')['dados']) == 14
    assert f('consultar_indicador', indicador='sales')['dados']['linhas'][-1]['texto'] == '€ 46.483 mi'
    assert f('consultar_indicador', indicador='receita', anos=[2019])['ok'] is False
    assert f('consultar_indicador', indicador='crescimento_receita', anos=[2020])['dados']['linhas'][0]['valor'] is None
    cresc = f('consultar_indicador', indicador='crescimento_receita', anos=[2025])
    assert cresc['dados']['linhas'][0]['valor'] == pytest.approx(-0.19, abs=.01)
    comp = f('comparar_periodos', indicador='margem_ebitda', ano_base=2024, ano_comparado=2025)
    assert comp['formatado']['pp'] == '+0,02 p.p.' and comp['avisos']
    assert comp['dados']['variacao_relativa_pct'] != comp['dados']['pontos_percentuais']
    e = f('estatisticas_indicador', indicador='receita')
    assert e['dados']['maximo']['ano'] == 2022 and e['dados']['maior_alta'] is None
    p = f('projetar_indicador', indicador='receita')
    assert p['dados']['linhas'][0]['valor'] == pytest.approx(prever_ridge(ctx.metrics, 'Sales')['Valor previsto'].iloc[0])
    assert any('diverge' in a for a in p['avisos'])
    assert f('notas_e_correcoes', topico='ebitda 2020')['dados']['correcoes_extracao'] == 16
    assert f('qualidade_dos_dados')['dados']['linhas_raw'] == 13987
    bruto = f('buscar_registros_brutos', termo='GOODWÍLL', ano_documento=2020, limite=999)
    assert len(bruto['dados']['linhas']) <= 30
    assert any('p. 12' in c for c in bruto['citacoes'])
    assert 'evidência' in bruto['fonte']
    assert f('gerar_grafico', tipo='linha', indicadores=['receita'])['ok'] and len(ctx.figuras) == 1
