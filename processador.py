import re
import pandas as pd


def extrair_itens(texto):
    """
    Extrai os materiais existentes dentro de uma célula.
    """

    if pd.isna(texto):
        return []

    texto = str(texto).strip()

    if not texto:
        return []

    # Divide cada material pelo início de um novo Código:
    blocos = re.split(
        r'(?=Código\s*:)',
        texto,
        flags=re.IGNORECASE
    )

    itens = []

    for bloco in blocos:

        bloco = bloco.strip()

        if not bloco:
            continue

        codigo = re.search(
            r'Código\s*:\s*([^|;\n]+)',
            bloco,
            flags=re.IGNORECASE
        )

        descricao = re.search(
            r'Descrição\s*:\s*([^|;\n]+)',
            bloco,
            flags=re.IGNORECASE
        )

        unidade = re.search(
            r'Und\s*:\s*([^|;\n]+)',
            bloco,
            flags=re.IGNORECASE
        )

        quantidade = re.search(
            r'Qtd\s*:\s*([^|;\n]+)',
            bloco,
            flags=re.IGNORECASE
        )

        retirado = re.search(
            r'Retirado\s*:\s*([^|;\n]+)',
            bloco,
            flags=re.IGNORECASE
        )

        ordem_ln = re.search(
            r'Ordem\s*LN\s*:\s*([^|;\n]+)',
            bloco,
            flags=re.IGNORECASE
        )

        item = {
            "Código": codigo.group(1).strip() if codigo else "",
            "Descrição": descricao.group(1).strip() if descricao else "",
            "Und": unidade.group(1).strip() if unidade else "",
            "Qtd": quantidade.group(1).strip() if quantidade else "",
            "Retirado": retirado.group(1).strip() if retirado else "",
            "Ordem LN": ordem_ln.group(1).strip() if ordem_ln else ""
        }

        if item["Código"]:
            itens.append(item)

    return itens


def processar_planilha(df, coluna_itens):

    resultado = []
    erros = []

    for indice, linha in df.iterrows():

        texto = linha.get(
            coluna_itens,
            ""
        )

        itens = extrair_itens(texto)

        if not itens:

            erros.append({
                "Linha": indice + 2,
                "Request No.": linha.get(
                    "Request No.",
                    ""
                ),
                "Motivo": "Nenhum código encontrado"
            })

            continue

        # Preserva todas as informações da solicitação
        dados_solicitacao = linha.drop(
            labels=[coluna_itens]
        ).to_dict()

        for item in itens:

            registro = dados_solicitacao.copy()

            registro.update(item)

            resultado.append(registro)

    resultado_df = pd.DataFrame(
        resultado
    )

    erros_df = pd.DataFrame(
        erros
    )

    return resultado_df, erros_df