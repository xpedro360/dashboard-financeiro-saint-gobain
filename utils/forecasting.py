import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge


def prever_ridge(dados, indicador, anos_futuros=(2026, 2027)):
    # Mantém apenas as linhas que têm ano e valor do indicador.
    historico = dados[["Ano", indicador]].dropna()

    if historico["Ano"].nunique() < 2:
        raise ValueError("São necessários dados de pelo menos dois anos diferentes.")

    # X: os anos. Os colchetes duplos mantêm X como uma tabela de uma coluna.
    X = historico[["Ano"]].to_numpy()

    # y: os valores históricos que o modelo vai aprender a estimar.
    y = historico[indicador].to_numpy()

    modelo = Ridge(alpha=1.0)
    modelo.fit(X, y)

    # Transforma (2026, 2027) em duas linhas com uma coluna: [[2026], [2027]].
    X_futuro = np.asarray(anos_futuros).reshape(-1, 1)
    previsoes = modelo.predict(X_futuro)

    return pd.DataFrame({
        "Ano": X_futuro.ravel(),
        "Indicador": indicador,
        "Valor previsto": previsoes,
    })