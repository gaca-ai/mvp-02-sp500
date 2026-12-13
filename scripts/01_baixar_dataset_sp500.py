"""
Baixa o dataset de ações do S&P 500 no Kaggle e o converte para Parquet.

Fonte: https://www.kaggle.com/datasets/parsalatifi/s-and-p-500-us-stock-market-data
Uso (a partir da raiz do repositório):
    python scripts/01_baixar_dataset_sp500.py                  (baixa do Kaggle)
    python scripts/01_baixar_dataset_sp500.py --csv <caminho>  (usa um CSV que você já tem)

As credenciais do Kaggle (KAGGLE_USERNAME / KAGGLE_KEY ou ~/.kaggle/kaggle.json) só
são necessárias para o download e nunca devem ser escritas no código.
Saída: data/master_stock_data.parquet (o CSV bruto não é versionado: excede o limite
de 100 MB por arquivo do GitHub).
"""

import argparse
import hashlib
from pathlib import Path

import pandas as pd

RAIZ_REPOSITORIO = Path(__file__).resolve().parents[1]
IDENTIFICADOR_KAGGLE = "parsalatifi/s-and-p-500-us-stock-market-data"
NOME_CSV = "master_stock_data.csv"
CSV_LOCAL_PADRAO = RAIZ_REPOSITORIO / "data" / "raw" / NOME_CSV
PARQUET_SAIDA = RAIZ_REPOSITORIO / "data" / "master_stock_data.parquet"


def localizar_csv(caminho_informado: str | None) -> Path:
    """Retorna o CSV de origem: o caminho informado, a cópia local padrão ou um novo download do Kaggle."""
    if caminho_informado:
        caminho = Path(caminho_informado)
        if not caminho.exists():
            raise FileNotFoundError(f"CSV não encontrado: {caminho}")
        return caminho
    if CSV_LOCAL_PADRAO.exists():
        return CSV_LOCAL_PADRAO

    # Importado aqui para que o pacote só seja exigido quando houver download
    import kagglehub

    print(f"Baixando {IDENTIFICADOR_KAGGLE} do Kaggle...")
    pasta = Path(kagglehub.dataset_download(IDENTIFICADOR_KAGGLE))
    encontrados = list(pasta.rglob(NOME_CSV))
    if not encontrados:
        raise FileNotFoundError(f"{NOME_CSV} não encontrado em {pasta}")
    return encontrados[0]


def sha256_arquivo(caminho: Path) -> str:
    """Calcula o hash SHA-256 de um arquivo em blocos (mantém o uso de memória baixo)."""
    resumo_sha = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            resumo_sha.update(bloco)
    return resumo_sha.hexdigest()


def principal() -> None:
    parser = argparse.ArgumentParser(description="Baixa e converte o dataset S&P 500 para Parquet.")
    parser.add_argument("--csv", help="Caminho de um CSV já baixado (evita o download).")
    argumentos = parser.parse_args()

    origem = localizar_csv(argumentos.csv)
    print(f"Lendo {origem} ({origem.stat().st_size / 1e6:.1f} MB)...")
    df_acoes = pd.read_csv(origem)

    PARQUET_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    df_acoes.to_parquet(PARQUET_SAIDA, engine="pyarrow", compression="zstd", index=False)

    # Verificação de fidelidade: o Parquet deve reproduzir o CSV exatamente
    conferido = pd.read_parquet(PARQUET_SAIDA)
    if not conferido.equals(df_acoes):
        raise RuntimeError("O Parquet gravado difere do CSV de origem.")

    print(f"Parquet gravado: {PARQUET_SAIDA} ({PARQUET_SAIDA.stat().st_size / 1e6:.1f} MB)")
    print(f"Dimensões: {df_acoes.shape} | tickers: {df_acoes['Ticker'].nunique()}")
    print(f"Período: {df_acoes['Date'].min()} a {df_acoes['Date'].max()}")
    print(f"SHA-256: {sha256_arquivo(PARQUET_SAIDA)}")


if __name__ == "__main__":
    principal()
