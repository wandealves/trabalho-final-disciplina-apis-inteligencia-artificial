import json
import os

import requests
import yfinance as yf
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"), base_url="https://api.groq.com/openai/v1"
)


def search_kb(query: str, ticker: str | None = None):
    response = requests.post(
        "http://localhost:8000/search", json={"query": query, "limit": 3, "ticker": ticker}
    )
    return response.json()


tools = [
    {
        "type": "function",
        "name": "search_kb",
        "description": "Busca informações na base de conhecimento para responder perguntas",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A pergunta do usuário",
                },
                "ticker": {
                    "type": "string",
                    "description": "Símbolo da ação citada na pergunta (ex: AAPL, NVDA)",
                },
            },
            "required": ["query"],
        },
    }
]

input_list = [{"role": "user", "content": "what are AAPL main financial risks?"}]

response = client.responses.create(
    model="openai/gpt-oss-120b",
    tools=tools,
    input=input_list,
)

input_list += response.output

for item in response.output:
    if item.type == "function_call":
        args = json.loads(item.arguments)
        result = search_kb(**args)
        texts = [r["text"] for r in result["results"]]
        input_list.append(
            {
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": json.dumps({"results": texts}, ensure_ascii=False),
            }
        )

final_response = client.responses.create(
    model="openai/gpt-oss-120b",
    instructions="Responda á pergunta do usuário usando as informações retornadas pela busca.",
    tools=tools,
    input=input_list,
)

print(final_response.output_text)
