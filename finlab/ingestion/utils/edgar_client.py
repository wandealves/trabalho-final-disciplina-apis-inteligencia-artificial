from typing import Dict
from edgar import set_identity, Company, CompanyNotFoundError


class FilingNotFound(Exception):
    pass


class EdgarClient:
    # Esses itens contêm as informações mais relevantes para análise financeira
    FORM_ITEMS = {"10-K": ["1", "1A", "7", "8", "9A"], "10-Q": ["1", "2", "3", "4"]}

    def __init__(self, email: str):
        set_identity(email)

    def fetch_filing_data(self, ticker: str, form_type: str) -> Dict[str, any]:
        try:
            company = Company(ticker)
        except CompanyNotFoundError as error:
            raise FilingNotFound(f"empresa '{ticker}' não encontrada na SEC.") from error

        # amendments=False: um 10-K/A costuma trazer só parte dos itens.
        filing = company.get_filings(form=form_type, amendments=False).latest()
        if filing is None:
            raise FilingNotFound(f"{ticker} não tem relatório {form_type} na SEC.")

        metadata = {
            "ticker": ticker,
            "company_name": filing.company,
            "report_date": str(filing.report_date),
            "form_type": filing.form,
        }

        filing_obj = filing.obj()
        items = {}

        for item_num in self.FORM_ITEMS[form_type]:
            item_key = f"Item {item_num}"
            try:
                content = filing_obj[item_key]
            except (KeyError, IndexError):
                continue
            if content:
                items[item_key] = content

        return {"metadata": metadata, "items": items}

    def get_combined_text(self, data: Dict) -> str:
        texts = []
        for item_name, item_content in data["items"].items():
            texts.append(f"## {item_name}\n\n{item_content}")

        return "\n\n".join(texts)
