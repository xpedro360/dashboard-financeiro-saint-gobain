from pathlib import Path
import warnings
import io

import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

from sklearn.linear_model import Ridge
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, mean_absolute_percentage_error
from statsmodels.tsa.arima.model import ARIMA

warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="Previsão Financeira - Indicadores Reais",
    page_icon="📈",
    layout="wide"
)

ANOS_FUTUROS = [2026, 2027]
ANOS_TESTE = [2023, 2024, 2025]
MODELOS = ["Ridge", "Gradient Boosting", "ARIMA"]


@st.cache_data
def carregar_excel_indicadores(caminho):
    df_raw = pd.read_excel(caminho, skiprows=2)
    cabecalhos = [str(c).strip() for c in df_raw.iloc[0].values]
    df = df_raw[1:].copy()
    df.columns = cabecalhos
    
    if 'Ano' not in df.columns and len(df.columns) > 0:
        df = df.rename(columns={df.columns[0]: 'Ano'})
        
    df["Ano"] = pd.to_numeric(df["Ano"], errors="coerce")
    df = df.dropna(subset=["Ano"])
    df["Ano"] = df["Ano"].astype(int)
    df = df.set_index("Ano")
    
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        
    return df.sort_index()


def prever_ridge(anos, valores, anos_futuros):
    modelo = Ridge(alpha=1.0)
    modelo.fit(np.asarray(anos).reshape(-1, 1), np.asarray(valores, dtype=float))
    return modelo.predict(np.asarray(anos_futuros).reshape(-1, 1))


def prever_gradient_boosting(anos, valores, anos_futuros):
    modelo = GradientBoostingRegressor(
        n_estimators=50,
        learning_rate=0.03,
        max_depth=1,
        loss="squared_error",
        random_state=42
    )
    modelo.fit(np.asarray(anos).reshape(-1, 1), np.asarray(valores, dtype=float))
    return modelo.predict(np.asarray(anos_futuros).reshape(-1, 1))


def prever_arima(valores, passos):
    serie = pd.Series(np.asarray(valores, dtype=float))
    try:
        ajuste = ARIMA(
            serie,
            order=(1, 1, 0),
            enforce_stationarity=False,
            enforce_invertibility=False
        ).fit()
        previsao = np.asarray(ajuste.forecast(steps=passos), dtype=float)
        if not np.all(np.isfinite(previsao)):
            raise ValueError("Previsão inválida")
        return previsao
    except Exception:
        return np.repeat(float(serie.iloc[-1]), passos)


def calcular_metricas(real, previsto):
    real = np.asarray(real, dtype=float)
    previsto = np.asarray(previsto, dtype=float)
    mape = (
        mean_absolute_percentage_error(real, previsto) * 100
        if np.all(real != 0) else np.nan
    )
    return {
        "MAE": mean_absolute_error(real, previsto),
        "RMSE": np.sqrt(mean_squared_error(real, previsto)),
        "MAPE (%)": mape
    }


def gerar_resultados(tabela):
    previsoes = []
    metricas = []
    validacao = []

    for indicador in tabela.columns:
        serie = tabela[indicador].dropna()
        if len(serie) < 4:
            continue
        anos = serie.index.to_numpy(dtype=int)
        valores = serie.to_numpy(dtype=float)

        acumulado = {m: {"real": [], "previsto": []} for m in MODELOS}

        for ano_teste in ANOS_TESTE:
            treino = anos < ano_teste
            teste = anos == ano_teste
            if treino.sum() < 3 or teste.sum() != 1:
                continue

            anos_treino = anos[treino]
            valores_treino = valores[treino]
            real = float(valores[teste][0])

            previsoes_teste = {
                "Ridge": prever_ridge(anos_treino, valores_treino, [ano_teste])[0],
                "Gradient Boosting": prever_gradient_boosting(
                    anos_treino, valores_treino, [ano_teste]
                )[0],
                "ARIMA": prever_arima(valores_treino, 1)[0]
            }

            for nome, previsto in previsoes_teste.items():
                acumulado[nome]["real"].append(real)
                acumulado[nome]["previsto"].append(float(previsto))
                validacao.append({
                    "Indicador": indicador,
                    "Modelo": nome,
                    "Ano testado": ano_teste,
                    "Valor real": real,
                    "Valor previsto": float(previsto),
                    "Erro absoluto": abs(real - float(previsto))
                })

        for nome, valores_metricas in acumulado.items():
            if valores_metricas["real"]:
                metricas.append({
                    "Indicador": indicador,
                    "Modelo": nome,
                    "Nº de testes": len(valores_metricas["real"]),
                    **calcular_metricas(
                        valores_metricas["real"], valores_metricas["previsto"]
                    )
                })

        estimativas = {
            "Ridge": prever_ridge(anos, valores, ANOS_FUTUROS),
            "Gradient Boosting": prever_gradient_boosting(anos, valores, ANOS_FUTUROS),
            "ARIMA": prever_arima(valores, len(ANOS_FUTUROS))
        }

        for nome, vals in estimativas.items():
            for ano, valor in zip(ANOS_FUTUROS, vals):
                previsoes.append({
                    "Indicador": indicador,
                    "Modelo": nome,
                    "Ano": ano,
                    "Valor previsto": float(valor)
                })

    return (
        pd.DataFrame(previsoes),
        pd.DataFrame(metricas),
        pd.DataFrame(validacao)
    )


# --- Interface Streamlit ---
st.title("📈 Previsão e Análise de Indicadores Financeiros")
st.write(
    "Análise de histórico (2020–2025) e projeções "
    "para 2026 e 2027 utilizando *Ridge*, *Gradient Boosting* e *ARIMA*."
)

arquivo_padrao = Path(__file__).with_name("indicadores_metricas.xlsx")
arquivo_enviado = st.sidebar.file_uploader("Enviar Excel de indicadores (opcional)", type=["xlsx"])

if arquivo_enviado is not None:
    try:
        tabela = carregar_excel_indicadores(arquivo_enviado)
    except Exception as exc:
        st.error(f"Não foi possível ler o Excel enviado: {exc}")
        st.stop()
else:
    if not arquivo_padrao.exists():
        st.warning(
            "Coloque o arquivo `indicadores_metricas.xlsx` na mesma pasta do app "
            "ou envie o arquivo pela barra lateral."
        )
        st.stop()
    try:
        tabela = carregar_excel_indicadores(str(arquivo_padrao))
    except Exception as exc:
        st.error(f"Erro ao carregar o Excel padrão: {exc}")
        st.stop()

if tabela.empty:
    st.error("O arquivo não contém dados válidos.")
    st.stop()

with st.spinner("Treinando modelos e calculando previsões para todos os indicadores..."):
    previsoes, metricas, validacao = gerar_resultados(tabela)

if previsoes.empty:
    st.error("Não há observações suficientes para gerar previsões.")
    st.stop()

anos = tabela.index.to_list()
indicadores = tabela.columns.to_list()

st.caption(
    f"Histórico carregado: {min(anos)}–{max(anos)} · "
    f"{len(anos)} anos observados · {len(indicadores)} indicadores "
    f"({', '.join(indicadores)})"
)

# Organização por Abas
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Visão Consolidada", 
    "🔍 Detalhes por Indicador", 
    "📏 Métricas de Erro", 
    "📁 Validação e Gráficos"
])

with tab1:
    st.subheader("Tabela Geral de Previsões (2026 e 2027) - Todos os Indicadores")
    st.markdown("Abaixo estão consolidadas as previsões geradas por cada modelo para todos os indicadores do seu arquivo.")
    
    pivot_geral = previsoes.pivot_table(
        index=["Indicador", "Modelo"], columns="Ano",
        values="Valor previsto"
    ).reset_index().round(2)
    
    st.dataframe(pivot_geral, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Análise Detalhada por Indicador")
    
    # Filtro posicionado em cima do conteúdo
    indicador_selecionado = st.selectbox("🔍 Escolha um Indicador para Analisar", indicadores, key="select_detalhe_ind")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("##### Histórico")
        st.dataframe(
            tabela[[indicador_selecionado]].rename_axis("Ano").reset_index(),
            use_container_width=True,
            hide_index=True
        )
    with col2:
        st.markdown("##### Previsões (2026-2027)")
        tabela_prev = previsoes[previsoes["Indicador"] == indicador_selecionado]
        pivot_prev = tabela_prev.pivot(index="Modelo", columns="Ano", values="Valor previsto")
        pivot_prev = pivot_prev.reindex(MODELOS)
        pivot_prev.columns = [str(c) for c in pivot_prev.columns]
        st.dataframe(
            pivot_prev.reset_index(),
            use_container_width=True,
            hide_index=True,
            column_config={
                "2026": st.column_config.NumberColumn("Previsão 2026", format="%.2f"),
                "2027": st.column_config.NumberColumn("Previsão 2027", format="%.2f")
            }
        )

    st.markdown("---")
    st.subheader("Gráfico Interativo do Indicador")
    modelos_grafico = st.multiselect(
        "Modelos para exibir no gráfico",
        MODELOS,
        default=MODELOS,
        key="multiselect_modelos_detalhe"
    )
    
    fig, ax = plt.subplots(figsize=(10, 4.5))
    historico_ind = tabela[indicador_selecionado].dropna()
    ax.plot(
        historico_ind.index, historico_ind.values,
        marker="o", linewidth=2.5, label="Histórico"
    )
    
    for modelo_nome in modelos_grafico:
        parte = tabela_prev[tabela_prev["Modelo"] == modelo_nome].sort_values("Ano")
        if not parte.empty:
            xs = [int(historico_ind.index[-1])] + parte["Ano"].astype(int).tolist()
            ys = [float(historico_ind.iloc[-1])] + parte["Valor previsto"].tolist()
            ax.plot(xs, ys, marker="o", linestyle="--", label=modelo_nome)
            
    ax.axvline(max(anos), linestyle=":", color="gray", linewidth=1)
    ax.set_title(f"{indicador_selecionado}: Histórico e Projeções")
    ax.set_xlabel("Ano")
    ax.set_ylabel("Valor")
    ax.grid(True, alpha=0.25)
    ax.legend()
    fig.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

with tab3:
    st.subheader("Desempenho dos Modelos por Métrica de Erro")
    st.caption(
        "Validação temporal cruzada (testando os anos de 2023, 2024 e 2025). "
        "Menores valores de MAE e RMSE indicam melhor precisão."
    )
    
    indicador_metrica = st.selectbox("Filtrar métricas por indicador", ["Todos"] + indicadores, key="selectbox_metrica_ind")
    
    if indicador_metrica == "Todos":
        metricas_exibir = metricas.sort_values(["Indicador", "MAE"])
    else:
        metricas_exibir = metricas[metricas["Indicador"] == indicador_metrica].sort_values("MAE")
        
    st.dataframe(
        metricas_exibir.round(3),
        use_container_width=True,
        hide_index=True,
        column_config={
            "MAE": st.column_config.NumberColumn("MAE", format="%.3f"),
            "RMSE": st.column_config.NumberColumn("RMSE", format="%.3f"),
            "MAPE (%)": st.column_config.NumberColumn("MAPE (%)", format="%.2f%%")
        }
    )

    st.markdown("---")
    st.markdown("##### 📊 Comparativo Visual de MAE (Erro Absoluto Médio) por Modelo")
    if not metricas.empty:
        fig_m, ax_m = plt.subplots(figsize=(10, 4))
        df_plot_metrica = metricas.pivot(index="Indicador", columns="Modelo", values="MAE")
        df_plot_metrica.plot(kind="bar", ax=ax_m, width=0.8)
        ax_m.set_title("Erro Absoluto Médio (MAE) por Indicador e Modelo")
        ax_m.set_ylabel("MAE")
        ax_m.set_xlabel("Indicador")
        plt.xticks(rotation=45, ha="right")
        ax_m.grid(True, alpha=0.25)
        ax_m.legend(title="Modelo")
        fig_m.tight_layout()
        st.pyplot(fig_m, use_container_width=True)
        plt.close(fig_m)

with tab4:
    st.subheader("Validação Temporal e Dados Detalhados")
    st.markdown("Registro detalhado de cada teste realizado por ano e por indicador:")
    st.dataframe(validacao.round(3), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("##### 📈 Real vs Previsto (Validação Histórica)")
    if not validacao.empty:
        indicador_val_grafico = st.selectbox("Escolha o indicador para comparar Real x Previsto na Validação", indicadores, key="sel_val_grafico")
        df_val_ind = pd.DataFrame(validacao)
        df_val_ind = df_val_ind[df_val_ind["Indicador"] == indicador_val_grafico]

        if not df_val_ind.empty:
            fig_v, ax_v = plt.subplots(figsize=(10, 4))
            
            anos_t = sorted(df_val_ind["Ano testado"].unique())
            reais = [df_val_ind[df_val_ind["Ano testado"] == a]["Valor real"].iloc[0] for a in anos_t]
            
            ax_v.plot(anos_t, reais, marker="o", linewidth=2.5, label="Valor Real", color="black")
            
            for modelo_nome in MODELOS:
                sub_m = df_val_ind[df_val_ind["Modelo"] == modelo_nome].sort_values("Ano testado")
                if not sub_m.empty:
                    ax_v.plot(sub_m["Ano testado"], sub_m["Valor previsto"], marker="x", linestyle="--", label=f"Previsto ({modelo_nome})")

            ax_v.set_title(f"Validação Temporal: Real vs Previsto para {indicador_val_grafico}")
            ax_v.set_xlabel("Ano Testado")
            ax_v.set_ylabel("Valor")
            ax_v.grid(True, alpha=0.25)
            ax_v.legend()
            fig_v.tight_layout()
            st.pyplot(fig_v, use_container_width=True)
            plt.close(fig_v)

st.markdown("---")
st.warning(
    "⚠️ **Limitação:** Há apenas seis observações anuais (2020–2025). "
    "As estimativas para 2026 e 2027 são exploratórias."
)

# Botão de exportação geral
saida = io.BytesIO()
with pd.ExcelWriter(saida, engine="openpyxl") as writer:
    tabela.rename_axis("Ano").to_excel(writer, sheet_name="Historico_Geral")
    previsoes.to_excel(writer, sheet_name="Previsoes_Geral", index=False)
    metricas.to_excel(writer, sheet_name="Metricas_Geral", index=False)
    validacao.to_excel(writer, sheet_name="Validacao_Geral", index=False)

st.download_button(
    "📥 Baixar Todos os Resultados (Excel)",
    data=saida.getvalue(),
    file_name="comparacao_previsoes_financeiras_completo.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)