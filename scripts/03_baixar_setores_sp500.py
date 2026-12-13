"""
Baixa a tabela de constituintes do S&P 500 (setor e subindústria GICS) e a grava em Parquet.

Fonte: https://github.com/datasets/s-and-p-500-companies (data/constituents.csv)
Origem dos dados: Wikipedia, lista de empresas do S&P 500.
Licença: Creative Commons Atribuição-CompartilhaIgual 4.0 (CC-BY-SA-4.0).

Uso (a partir da raiz do repositório):
    python scripts/03_baixar_setores_sp500.py

Saída: data/setores/constituintes_sp500.parquet
A tabela reflete os constituintes e setores atuais na data do download, não o histórico.
"""

import io
from datetime import date
from pathlib import Path

import pandas as pd
import requests

RAIZ_REPOSITORIO = Path(__file__).resolve().parents[1]
URL_CONSTITUINTES = (
    "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
)
ARQUIVO_SAIDA = RAIZ_REPOSITORIO / "data" / "setores" / "constituintes_sp500.parquet"


def principal() -> None:
    resposta = requests.get(URL_CONSTITUINTES, timeout=60)
    resposta.raise_for_status()
    df_setores = pd.read_csv(io.BytesIO(resposta.content))

    # Colunas esperadas: a tabela é a fonte de setor do projeto
    colunas_esperadas = {"Symbol", "Security", "GICS Sector", "GICS Sub-Industry"}
    if not colunas_esperadas.issubset(df_setores.columns):
        raise ValueError(f"Colunas ausentes na fonte: {colunas_esperadas - set(df_setores.columns)}")

    # Ticker no padrão do dataset de preços (Yahoo Finance): ponto vira hífen (BRK.B -> BRK-B)
    df_setores["Ticker"] = df_setores["Symbol"].str.replace(".", "-", regex=False)
    if df_setores["Ticker"].duplicated().any():
        raise ValueError("Tickers duplicados na tabela de constituintes.")

    ARQUIVO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    df_setores.to_parquet(ARQUIVO_SAIDA, engine="pyarrow", compression="zstd", index=False)

    # Verificação de fidelidade: a leitura de volta deve ser idêntica à tabela em memória
    if not pd.read_parquet(ARQUIVO_SAIDA).equals(df_setores):
        raise RuntimeError("O Parquet gravado difere da tabela em memória.")

    print(f"Data do download: {date.today().isoformat()}")
    print(f"Parquet gravado: {ARQUIVO_SAIDA} ({ARQUIVO_SAIDA.stat().st_size / 1e3:.1f} KB)")
    print(f"Dimensões: {df_setores.shape} | setores: {df_setores['GICS Sector'].nunique()}")


if __name__ == "__main__":
    principal()
