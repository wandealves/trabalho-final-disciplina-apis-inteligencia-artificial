"""Indexa os relatórios 10-K e 10-Q mais recentes. Uso: python ingestion/ingestion.py AAPL MSFT NVDA"""

import argparse
import os
import sys

from dotenv import load_dotenv
from utils.edgar_client import EdgarClient, FilingNotFound
from utils.indexer import index_chunks
from utils.semantic_chunker import SemanticChunker

load_dotenv()

EMAIL = os.getenv("EDGAR_EMAIL")
MAX_TOKENS = 300
FORM_TYPES = ["10-K", "10-Q"]

parser = argparse.ArgumentParser(description="Indexa os relatórios 10-K e 10-Q mais recentes da SEC.")
parser.add_argument("tickers", nargs="+", type=str.upper, metavar="TICKER", help="ex.: AAPL MSFT NVDA")
tickers = list(dict.fromkeys(parser.parse_args().tickers))

if not EMAIL:
    sys.exit("Defina EDGAR_EMAIL no .env da pasta finlab/ (a SEC exige um e-mail de contato).")

edgar = EdgarClient(email=EMAIL)

filings = []
for ticker in tickers:
    for form_type in FORM_TYPES:
        try:
            data = edgar.fetch_filing_data(ticker, form_type)
        except FilingNotFound as error:
            print(f"Aviso: {error}")
            continue
        filings.append((data, edgar.get_combined_text(data)))

if not filings:
    sys.exit("Nenhum relatório encontrado.")

chunker = SemanticChunker(max_tokens=MAX_TOKENS)

all_chunks = []
for data, text in filings:
    chunks = chunker.create_chunks(text)
    print(f"{data['metadata']['ticker']} {data['metadata']['form_type']}: {len(chunks)} trechos")
    for chunk in chunks:
        all_chunks.append({"text": chunk, "metadata": data["metadata"]})

print(f"{index_chunks(all_chunks)} trechos indexados.")
