"""Indexa arquivos próprios de ingestion/documentos/: <TICKER>/arquivo.pdf ou <TICKER>.pdf.

Uso: python ingestion/ingestion_arquivos.py [TICKER ...]   (sem ticker: todas as empresas)
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from pypdf import PdfReader
from utils.indexer import index_chunks

DOCS_DIR = Path(__file__).resolve().parent / "documentos"
EXTENSIONS = {".pdf", ".md", ".txt"}
FORM_TYPE = "arquivo"
# O modelo denso lê só o começo de textos longos, por isso os trechos são curtos.
CHUNK_WORDS = 150
OVERLAP_WORDS = 30


def read_pages(path: Path) -> list[tuple[int | None, str]]:
    """Devolve pares (página, texto); só PDFs têm número de página."""
    if path.suffix.lower() == ".pdf":
        return [(number, page.extract_text()) for number, page in enumerate(PdfReader(path).pages, 1)]
    content = path.read_bytes()
    try:
        return [(None, content.decode("utf-8-sig"))]
    except UnicodeDecodeError:
        return [(None, content.decode("cp1252", errors="replace"))]


def split_text(text: str) -> list[str]:
    words = text.split()
    step = CHUNK_WORDS - OVERLAP_WORDS
    last_start = max(len(words) - OVERLAP_WORDS, 1)
    return [" ".join(words[i : i + CHUNK_WORDS]) for i in range(0, last_start, step)] if words else []


def file_chunks(path: Path, ticker: str) -> list[dict]:
    chunks = []
    for page, text in read_pages(path):
        metadata = {"ticker": ticker, "form_type": FORM_TYPE, "source": path.name}
        if page is not None:
            metadata["page"] = page
        chunks.extend({"text": chunk, "metadata": metadata} for chunk in split_text(text))
    return chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexa arquivos de ingestion/documentos/.")
    parser.add_argument("tickers", nargs="*", type=str.upper, metavar="TICKER", help="padrão: todas as empresas")
    requested = set(parser.parse_args().tickers)

    # O ticker é o nome da subpasta ou, em arquivos soltos, o nome do arquivo sem extensão.
    documents = defaultdict(list)
    for entry in sorted(DOCS_DIR.iterdir()):
        if entry.is_dir():
            documents[entry.name.upper()] += sorted(p for p in entry.rglob("*") if p.is_file())
        elif not entry.name.startswith("."):
            documents[entry.stem.upper()].append(entry)
    for ticker in sorted(requested - documents.keys()):
        print(f"Aviso: nenhum documento de {ticker} em {DOCS_DIR}.")

    chunks = []
    for ticker, paths in documents.items():
        if requested and ticker not in requested:
            continue
        for path in paths:
            if path.suffix.lower() not in EXTENSIONS:
                print(f"Aviso: {path.name} ignorado (formato não suportado).")
                continue
            try:
                found = file_chunks(path, ticker)
            except Exception as error:  # pypdf lança tipos variados
                sys.exit(f"Erro ao ler {ticker}/{path.name}: {error}. Nada foi alterado no banco.")
            if not found:
                print(f"Aviso: {path.name} não tem texto (PDF digitalizado ou arquivo vazio).")
                continue
            print(f"{ticker} {path.name}: {len(found)} trechos")
            chunks.extend(found)

    if not chunks:
        sys.exit(f"Nenhum documento para indexar. Coloque arquivos em {DOCS_DIR}, como MSFT.md ou MSFT/relatorio.pdf.")
    print(f"{index_chunks(chunks)} trechos indexados.")


if __name__ == "__main__":
    load_dotenv()
    main()
