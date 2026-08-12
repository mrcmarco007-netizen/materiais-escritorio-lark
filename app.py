import streamlit as st
import pandas as pd
import numpy as np
import re
import io
from datetime import datetime

import plotly.express as px


# ============================================================
# CONFIGURAÇÃO
# ============================================================

st.set_page_config(
    page_title="Gestão de Materiais",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# FUNÇÕES
# ============================================================

def normalizar_texto(texto):

    if pd.isna(texto):
        return ""

    texto = str(texto).strip().lower()

    substituicoes = {
        "á": "a",
        "à": "a",
        "ã": "a",
        "â": "a",
        "é": "e",
        "ê": "e",
        "í": "i",
        "ó": "o",
        "ô": "o",
        "õ": "o",
        "ú": "u",
        "ç": "c"
    }

    for antigo, novo in substituicoes.items():
        texto = texto.replace(antigo, novo)

    texto = re.sub(r"[^a-z0-9]+", "_", texto)

    return texto.strip("_")


def encontrar_coluna(df, nomes):

    colunas = list(df.columns)

    # Correspondência exata
    for coluna in colunas:

        normalizada = normalizar_texto(coluna)

        for nome in nomes:

            if normalizada == normalizar_texto(nome):
                return coluna

    # Correspondência parcial
    for coluna in colunas:

        normalizada = normalizar_texto(coluna)

        for nome in nomes:

            nome_normalizado = normalizar_texto(nome)

            if nome_normalizado in normalizada:
                return coluna

    return None


def detectar_colunas(df):

    return {

        "materiais": encontrar_coluna(
            df,
            [
                "Materiais",
                "Material",
                "Itens",
                "Item"
            ]
        ),

        "departamento": encontrar_coluna(
            df,
            [
                "Departamento",
                "Depto",
                "Setor",
                "Área",
                "Area"
            ]
        ),

        "request": encontrar_coluna(
            df,
            [
                "Request",
                "Solicitação",
                "Solicitacao",
                "Número da Solicitação",
                "Nº Solicitação",
                "Pedido",
                "Requisição",
                "Requisicao"
            ]
        ),

        "data": encontrar_coluna(
            df,
            [
                "Data",
                "Data da solicitação",
                "Data da solicitacao",
                "Data de criação",
                "Data de criacao",
                "Created"
            ]
        )
    }


def converter_quantidade(valor):

    if valor is None or pd.isna(valor):
        return 0

    texto = str(valor).strip()

    if not texto:
        return 0

    texto = texto.replace(".", "").replace(",", ".")

    try:

        numero = float(texto)

        if numero.is_integer():
            return int(numero)

        return numero

    except:

        return 0


def extrair_itens(texto):

    resultados = []

    if texto is None or pd.isna(texto):
        return resultados

    texto = str(texto)

    padrao = re.compile(
        r"C[oó]digo\s*:\s*(.*?)\s*\|\s*"
        r"Descri[cç][aã]o\s*:\s*(.*?)\s*\|\s*"
        r"Und\s*:\s*(.*?)\s*\|\s*"
        r"Qtd\s*:\s*(.*?)\s*(?:\||;|$)",
        flags=re.IGNORECASE | re.DOTALL
    )

    encontrados = padrao.findall(texto)

    for codigo, descricao, unidade, quantidade in encontrados:

        codigo = str(codigo).strip().replace(" ", "")

        if not codigo:
            continue

        resultados.append(
            {
                "Código": codigo,
                "Descrição": str(descricao).strip(),
                "Unidade": str(unidade).strip(),
                "Quantidade": converter_quantidade(quantidade)
            }
        )

    return resultados


def processar_planilha(df, coluna_itens):

    registros = []
    erros = []

    for indice, linha in df.iterrows():

        itens = extrair_itens(
            linha[coluna_itens]
        )

        if not itens:

            erros.append(
                {
                    "Linha": indice + 2,
                    "Motivo": "Nenhum item identificado"
                }
            )

            continue

        for item in itens:

            registro = item.copy()

            for coluna in df.columns:

                if coluna != coluna_itens:
                    registro[coluna] = linha[coluna]

            registros.append(registro)

    return (
        pd.DataFrame(registros),
        pd.DataFrame(erros)
    )


def preparar_dados(df):

    resultado = df.copy()

    col_departamento = encontrar_coluna(
        resultado,
        [
            "Departamento",
            "Depto",
            "Setor",
            "Área",
            "Area"
        ]
    )

    col_request = encontrar_coluna(
        resultado,
        [
            "Request",
            "Solicitação",
            "Solicitacao",
            "Número da Solicitação",
            "Nº Solicitação",
            "Pedido",
            "Requisição",
            "Requisicao"
        ]
    )

    col_data = encontrar_coluna(
        resultado,
        [
            "Data",
            "Data da solicitação",
            "Data da solicitacao",
            "Data de criação",
            "Data de criacao",
            "Created"
        ]
    )

    resultado["_Departamento"] = (
        resultado[col_departamento]
        .fillna("Não informado")
        .astype(str)
        if col_departamento
        else "Não informado"
    )

    resultado["_Request"] = (
        resultado[col_request]
        .fillna("")
        .astype(str)
        if col_request
        else "SOL-" + resultado.index.astype(str)
    )

    if col_data:

        resultado["_Data"] = pd.to_datetime(
            resultado[col_data],
            errors="coerce",
            dayfirst=True
        )

    else:

        resultado["_Data"] = pd.NaT

    resultado["_Codigo"] = (
        resultado["Código"]
        .fillna("")
        .astype(str)
    )

    resultado["_Descricao"] = (
        resultado["Descrição"]
        .fillna("")
        .astype(str)
    )

    resultado["_Quantidade"] = pd.to_numeric(
        resultado["Quantidade"],
        errors="coerce"
    ).fillna(0)

    resultado["_Solicitacao_Item"] = (
        resultado["_Request"]
        + "|"
        + resultado["_Codigo"]
    )

    resultado["_Periodo"] = (
        resultado["_Data"]
        .dt.to_period("M")
        .astype(str)
    )

    resultado.loc[
        resultado["_Data"].isna(),
        "_Periodo"
    ] = "Sem data"

    return resultado


# ============================================================
# CABEÇALHO
# ============================================================

st.title("📦 Gestão de Materiais")

st.caption(
    "Dashboard analítico para solicitações e consumo de materiais."
)


# ============================================================
# UPLOAD
# ============================================================

arquivo = st.file_uploader(
    "📁 Importe a planilha do Lark Base",
    type=["xlsx", "xls", "csv"]
)

if arquivo is None:

    st.info(
        "Envie uma planilha para iniciar a análise."
    )

    st.stop()


# ============================================================
# LEITURA
# ============================================================

try:

    if arquivo.name.lower().endswith(".csv"):

        df_original = pd.read_csv(
            arquivo,
            dtype=str
        )

    else:

        df_original = pd.read_excel(
            arquivo
        )

except Exception as erro:

    st.error("Erro ao ler a planilha.")

    st.exception(erro)

    st.stop()


# ============================================================
# DETECTA COLUNAS
# ============================================================

colunas = detectar_colunas(
    df_original
)

coluna_materiais = colunas["materiais"]


if coluna_materiais is None:

    st.error(
        "Não encontrei a coluna 'Materiais'."
    )

    st.write(
        "Colunas encontradas:"
    )

    st.write(
        list(df_original.columns)
    )

    st.stop()


# ============================================================
# PROCESSAMENTO
# ============================================================

with st.spinner(
    "Processando materiais..."
):

    resultado_df, erros_df = processar_planilha(
        df_original,
        coluna_materiais
    )


if resultado_df.empty:

    st.warning(
        "Nenhum item foi encontrado."
    )

    st.stop()


# ============================================================
# PREPARA DADOS
# ============================================================

df = preparar_dados(
    resultado_df
)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("🎛️ Filtros")

    departamentos = sorted(
        df["_Departamento"]
        .unique()
        .tolist()
    )

    departamentos_selecionados = st.multiselect(
        "🏢 Departamento",
        departamentos,
        default=departamentos
    )

    periodos = sorted(
        df["_Periodo"]
        .unique()
        .tolist()
    )

    periodos_selecionados = st.multiselect(
        "📅 Período",
        periodos,
        default=periodos
    )

    codigos = sorted(
        df["_Codigo"]
        .unique()
        .tolist()
    )

    codigos_selecionados = st.multiselect(
        "📦 Código",
        codigos
    )


# ============================================================
# FILTROS
# ============================================================

df_filtrado = df.copy()


if departamentos_selecionados:

    df_filtrado = df_filtrado[
        df_filtrado["_Departamento"].isin(
            departamentos_selecionados
        )
    ]


if periodos_selecionados:

    df_filtrado = df_filtrado[
        df_filtrado["_Periodo"].isin(
            periodos_selecionados
        )
    ]


if codigos_selecionados:

    df_filtrado = df_filtrado[
        df_filtrado["_Codigo"].isin(
            codigos_selecionados
        )
    ]


# ============================================================
# KPIs
# ============================================================

total_solicitacoes = (
    df_filtrado["_Request"]
    .nunique()
)

total_itens = (
    df_filtrado["_Solicitacao_Item"]
    .nunique()
)

codigos_distintos = (
    df_filtrado["_Codigo"]
    .nunique()
)

quantidade_total = (
    df_filtrado["_Quantidade"]
    .sum()
)

departamentos_total = (
    df_filtrado["_Departamento"]
    .nunique()
)

media_itens_solicitacao = (
    total_itens / total_solicitacoes
    if total_solicitacoes > 0
    else 0
)


# ============================================================
# CARDS
# ============================================================

c1, c2, c3, c4, c5, c6 = st.columns(6)


c1.metric(
    "📋 Solicitações",
    f"{total_solicitacoes:,}".replace(",", ".")
)

c2.metric(
    "📦 Solicitações de itens",
    f"{total_itens:,}".replace(",", ".")
)

c3.metric(
    "🔢 Códigos distintos",
    f"{codigos_distintos:,}".replace(",", ".")
)

c4.metric(
    "📊 Quantidade",
    f"{quantidade_total:,.0f}".replace(",", ".")
)

c5.metric(
    "🏢 Departamentos",
    f"{departamentos_total:,}".replace(",", ".")
)

c6.metric(
    "📈 Itens/Solicitação",
    f"{media_itens_solicitacao:.1f}"
)


# ============================================================
# ABAS
# ============================================================

aba_geral, aba_departamento, aba_material, aba_periodo, aba_consulta, aba_dados = st.tabs(
    [
        "📊 Visão Geral",
        "🏢 Departamentos",
        "📦 Materiais",
        "📅 Períodos",
        "🔎 Consulta",
        "📋 Dados"
    ]
)


# ============================================================
# VISÃO GERAL
# ============================================================

with aba_geral:

    st.subheader(
        "📊 Visão Geral"
    )

    col1, col2 = st.columns(2)

    with col1:

        dados = (
            df_filtrado
            .groupby("_Departamento")["_Request"]
            .nunique()
            .reset_index()
        )

        dados.columns = [
            "Departamento",
            "Solicitações"
        ]

        dados = dados.sort_values(
            "Solicitações",
            ascending=False
        )

        fig = px.bar(
            dados,
            x="Solicitações",
            y="Departamento",
            orientation="h",
            title="Solicitações por departamento"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        dados = (
            df_filtrado
            .groupby("_Departamento")["_Solicitacao_Item"]
            .nunique()
            .reset_index()
        )

        dados.columns = [
            "Departamento",
            "Itens"
        ]

        dados = dados.sort_values(
            "Itens",
            ascending=False
        )

        fig = px.bar(
            dados,
            x="Itens",
            y="Departamento",
            orientation="h",
            title="Itens solicitados por departamento"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# ============================================================
# DEPARTAMENTOS
# ============================================================

with aba_departamento:

    st.subheader(
        "🏢 Análise por Departamento"
    )

    tabela = (
        df_filtrado
        .groupby("_Departamento")
        .agg(
            Solicitações=(
                "_Request",
                "nunique"
            ),

            Solicitações_de_Itens=(
                "_Solicitacao_Item",
                "nunique"
            ),

            Itens_Distintos=(
                "_Codigo",
                "nunique"
            ),

            Quantidade=(
                "_Quantidade",
                "sum"
            )
        )
        .reset_index()
    )

    tabela.columns = [
        "Departamento",
        "Solicitações",
        "Solicitações de Itens",
        "Itens Distintos",
        "Quantidade"
    ]

    tabela = tabela.sort_values(
        "Solicitações de Itens",
        ascending=False
    )

    st.dataframe(
        tabela,
        use_container_width=True,
        hide_index=True
    )

    st.subheader(
        "📋 Solicitações"
    )

    fig = px.bar(
        tabela,
        x="Departamento",
        y="Solicitações",
        text="Solicitações"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader(
        "📦 Solicitações de itens"
    )

    fig = px.bar(
        tabela,
        x="Departamento",
        y="Solicitações de Itens",
        text="Solicitações de Itens"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader(
        "🔢 Quantidade solicitada"
    )

    fig = px.bar(
        tabela,
        x="Departamento",
        y="Quantidade",
        text="Quantidade"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ============================================================
# MATERIAIS
# ============================================================

with aba_material:

    st.subheader(
        "📦 Análise por Material"
    )

    materiais = (
        df_filtrado
        .groupby(
            [
                "_Codigo",
                "_Descricao"
            ]
        )
        .agg(
            Solicitações=(
                "_Request",
                "nunique"
            ),

            Solicitações_de_Itens=(
                "_Solicitacao_Item",
                "nunique"
            ),

            Departamentos=(
                "_Departamento",
                "nunique"
            ),

            Quantidade=(
                "_Quantidade",
                "sum"
            )
        )
        .reset_index()
    )

    materiais.columns = [
        "Código",
        "Descrição",
        "Solicitações",
        "Solicitações de Itens",
        "Departamentos",
        "Quantidade"
    ]

    materiais = materiais.sort_values(
        "Quantidade",
        ascending=False
    )

    st.dataframe(
        materiais,
        use_container_width=True,
        hide_index=True
    )

    st.subheader(
        "🔥 Top 10 materiais"
    )

    top10 = materiais.head(10).copy()

    top10["Material"] = (
        top10["Código"]
        + " - "
        + top10["Descrição"].str[:60]
    )

    fig = px.bar(
        top10,
        x="Quantidade",
        y="Material",
        orientation="h",
        title="Top 10 por quantidade"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ============================================================
# PERÍODOS
# ============================================================

with aba_periodo:

    st.subheader(
        "📅 Evolução por período"
    )

    periodo = (
        df_filtrado
        .groupby("_Periodo")
        .agg(
            Solicitações=(
                "_Request",
                "nunique"
            ),

            Solicitações_de_Itens=(
                "_Solicitacao_Item",
                "nunique"
            ),

            Quantidade=(
                "_Quantidade",
                "sum"
            )
        )
        .reset_index()
    )

    periodo.columns = [
        "Período",
        "Solicitações",
        "Solicitações de Itens",
        "Quantidade"
    ]

    st.dataframe(
        periodo,
        use_container_width=True,
        hide_index=True
    )

    fig = px.line(
        periodo,
        x="Período",
        y="Solicitações",
        markers=True,
        title="Solicitações por período"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    fig = px.line(
        periodo,
        x="Período",
        y="Quantidade",
        markers=True,
        title="Quantidade solicitada por período"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ============================================================
# CONSULTA
# ============================================================

with aba_consulta:

    st.subheader(
        "🔎 Consulta detalhada"
    )

    codigo_consulta = st.selectbox(
        "Selecione um material",
        sorted(
            df_filtrado["_Codigo"]
            .unique()
            .tolist()
        )
    )

    df_material = df_filtrado[
        df_filtrado["_Codigo"]
        == codigo_consulta
    ]

    if not df_material.empty:

        descricao = (
            df_material["_Descricao"]
            .iloc[0]
        )

        st.markdown(
            f"### {codigo_consulta} — {descricao}"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Solicitações",
            df_material["_Request"].nunique()
        )

        c2.metric(
            "Quantidade",
            f"{df_material['_Quantidade'].sum():,.0f}"
        )

        c3.metric(
            "Departamentos",
            df_material["_Departamento"].nunique()
        )

        c4.metric(
            "Média / solicitação",
            f"{df_material['_Quantidade'].sum() / max(df_material['_Request'].nunique(), 1):.1f}"
        )

        st.markdown(
            "#### 🏢 Departamentos que solicitaram"
        )

        ranking = (
            df_material
            .groupby("_Departamento")
            .agg(
                Solicitações=(
                    "_Request",
                    "nunique"
                ),
                Quantidade=(
                    "_Quantidade",
                    "sum"
                )
            )
            .reset_index()
        )

        ranking.columns = [
            "Departamento",
            "Solicitações",
            "Quantidade"
        ]

        ranking = ranking.sort_values(
            "Quantidade",
            ascending=False
        )

        st.dataframe(
            ranking,
            use_container_width=True,
            hide_index=True
        )

        st.markdown(
            "#### 📋 Histórico"
        )

        historico = df_material[
            [
                "_Data",
                "_Request",
                "_Departamento",
                "_Quantidade"
            ]
        ].copy()

        historico.columns = [
            "Data",
            "Solicitação",
            "Departamento",
            "Quantidade"
        ]

        historico = historico.sort_values(
            "Data"
        )

        st.dataframe(
            historico,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# DADOS
# ============================================================

with aba_dados:

    st.subheader(
        "📋 Dados processados"
    )

    exibicao = df_filtrado.copy()

    colunas_exibir = [
        "_Request",
        "_Departamento",
        "_Data",
        "_Codigo",
        "_Descricao",
        "Unidade",
        "_Quantidade",
        "_Periodo"
    ]

    colunas_exibir = [
        c for c in colunas_exibir
        if c in exibicao.columns
    ]

    exibicao = exibicao[
        colunas_exibir
    ].copy()

    exibicao.columns = [
        "Solicitação",
        "Departamento",
        "Data",
        "Código",
        "Descrição",
        "Unidade",
        "Quantidade",
        "Período"
    ]

    st.dataframe(
        exibicao,
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------------------------------
    # DOWNLOAD
    # --------------------------------------------------------

    buffer = io.BytesIO()

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        exibicao.to_excel(
            writer,
            index=False,
            sheet_name="Dados"
        )

    buffer.seek(0)

    st.download_button(
        "📥 Baixar dados processados",
        data=buffer,
        file_name="materiais_processados.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )


# ============================================================
# ERROS
# ============================================================

if not erros_df.empty:

    with st.expander(
        f"⚠️ Registros não processados: {len(erros_df)}"
    ):

        st.dataframe(
            erros_df,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# RODAPÉ
# ============================================================

st.divider()

st.caption(
    "Sistema de Gestão de Materiais • "
    + datetime.now().strftime("%d/%m/%Y %H:%M")
)