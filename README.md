# Dashboard de Análise Financeira | Saint-Gobain
PEDRO HENRIQUE ALVES DA SILVA
**Projeto Integrador | Ciência de Dados | Fatec Cotia**

## Sobre o projeto

Desenvolvido em dupla como Projeto Integrador do curso de Ciência de Dados da Fatec Cotia, este trabalho explora o desempenho financeiro da **Saint-Gobain** a partir de informações públicas divulgadas pela companhia a investidores.

Os dados foram organizados em uma aplicação interativa que reúne indicadores financeiros, gráficos, comparações históricas e projeções exploratórias. A interface combina **Streamlit, HTML e CSS**, com identidade visual personalizada.

## Objetivos

- Transformar demonstrações financeiras públicas em indicadores acessíveis.
- Examinar a evolução de receita, rentabilidade, liquidez e capital de giro.
- Permitir exploração interativa de períodos e exportação dos resultados.
- Complementar a análise descritiva com projeções financeiras.

## Funcionalidades

### Análise financeira (2020 a 2025)

- KPIs de receita, EBITDA, lucro líquido e indicadores de rentabilidade.
- Gráficos interativos de evolução dos resultados, margens, liquidez e capital de giro.
- Filtros por ano e comparações entre períodos.
- Insights automáticos sobre os dados selecionados.
- Tabela pesquisável com exportação em **CSV** e **Excel**.

### Análise preditiva

Projeções exploratórias para **2026 e 2027**, utilizando **regressão Ridge** e séries anuais de 2020 a 2025. O painel diferencia visualmente dados históricos e estimativas.

> **Limitação:** a série contém apenas seis observações anuais. As projeções estão sujeitas a elevada incerteza, não foram validadas como previsões confiáveis e não representam resultados realizados.

### Assistente financeiro

Interface de perguntas e respostas para consultar indicadores, comparar períodos, verificar fontes e cálculos e solicitar gráficos. Inclui modo offline e possibilidade de integração com provedores de IA configurados separadamente.

## Tecnologias

| Tecnologia | Utilização |
|---|---|
| Python | Lógica da aplicação e processamento |
| Pandas | Tratamento e análise dos dados |
| Streamlit | Aplicação web interativa |
| HTML e CSS | Estrutura e personalização visual |
| Plotly | Gráficos interativos |
| Scikit-learn | Regressão Ridge |
| Excel / OpenPyXL | Bases e exportação de dados |
| Pytest | Testes automatizados |

## Organização do projeto

```text
projeto/
├── app.py                  # Aplicação principal
├── assets/
│   ├── css/style.css       # Identidade visual
│   └── images/             # Recursos visuais
├── components/             # Cabeçalho, filtros, KPIs, gráficos,
│                           # insights, tabela, chatbot e rodapé
├── utils/                  # Leitura, limpeza, cálculos,
│   ├── forecasting.py      # projeções e utilitários
│   └── chat/               # Lógica do assistente financeiro
├── data/                   # Bases financeiras
├── requirements.txt        # Dependências
└── README.md
```

## Como executar

**1.** Clone o repositório e entre na pasta do projeto.

**2.** Crie um ambiente virtual:

```bash
python -m venv .venv
```

**3.** Ative-o:

Windows (PowerShell):

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

**4.** Instale as dependências:

```bash
pip install -r requirements.txt
```

**5.** Verifique se as bases esperadas estão na pasta `data/`, incluindo `metricas_e_margens_2020_2025.xlsx` e `Dados_padronizados_corrigidos.xlsx`.

**6.** Execute:

```bash
streamlit run app.py
```

O Streamlit exibirá o endereço local para acessar o dashboard no navegador. O assistente pode ser utilizado em modo offline, sem configurar uma API externa.

## Metodologia e fonte dos dados

As informações foram obtidas de **relatórios financeiros públicos da Saint-Gobain destinados a investidores**, organizadas e tratadas para construção de métricas e visualizações. A análise cobre **2020 a 2025**, com valores monetários expressos em **milhões de euros (€)**.

Entre as métricas derivadas estão margem EBITDA, margem operacional, margem líquida, crescimento anual da receita, liquidez corrente e capital de giro líquido. A aplicação apresenta informações de metodologia e validação, com atenção à rastreabilidade dos registros.

## Autores e contribuições

**Pedro Henrique Alves da Silva**
- Levantamento, organização e tratamento dos dados.
- Análise exploratória e construção dos indicadores financeiros.
- Desenvolvimento do dashboard em Python e Streamlit.
- Interface personalizada em HTML e CSS.
- Gráficos, componentes interativos e integração dos módulos.

**Segundo integrante: [inserir nome]**
- Desenvolvimento da análise preditiva e da modelagem para projeções financeiras.

## Captura de tela

> Adicione uma imagem do dashboard em `assets/images/dashboard-preview.png` e descomente a linha abaixo.

<!-- ![Prévia do dashboard](assets/images/dashboard-preview.png) -->

## Aviso

Este é um **projeto acadêmico independente**, elaborado com dados públicos. Não constitui um produto oficial da Saint-Gobain, recomendação de investimento ou previsão financeira garantida.
