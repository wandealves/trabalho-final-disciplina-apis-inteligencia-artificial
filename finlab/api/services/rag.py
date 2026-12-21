from config.prompts import NO_RESULTS_ANSWER, RAG_PROMPT
from config.settings import settings
from groq import Groq
from models.rag import RagResponse

from services.search import SearchService


class RagService:
    def __init__(self, search_service: SearchService):
        self.search_service = search_service
        self.client = Groq(api_key=settings.groq_api_key)

    def generate_answer(self, query: str, limit: int = 3, ticker: str | None = None):
        search_results = self.search_service.search(query, limit, ticker)
        if not search_results.results:
            # Sem contexto, o modelo responderia por conta própria, sem base nos documentos.
            return RagResponse(query=query, answer=NO_RESULTS_ANSWER, metadata=[])

        context = "\n\n".join(result.text for result in search_results.results)
        prompt = RAG_PROMPT.format(context=context, query=query)

        response = self.client.chat.completions.create(
            model=settings.groq_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )

        metadata = [
            {
                **result.metadata,
                "score": result.score,
            }
            for result in search_results.results
        ]

        return RagResponse(
            query=query,
            answer=response.choices[0].message.content,
            metadata=metadata,
        )
