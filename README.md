# trabalho-final-disciplina-apis-inteligencia-artificial
Trabalho final da disciplina de Construção de APIs para Inteligência Artificial

## Serviços

### [Serviço 1: FalaSQL](falasql/README.md)

Serviço de **Text-to-SQL**: o usuário pergunta em português e recebe a resposta em linguagem natural, sem precisar escrever SQL. Agentes de IA interpretam a pergunta, geram a consulta, validam sua segurança e correção, executam no banco em modo somente leitura e explicam o resultado.

**Tecnologias:** FastAPI, LangGraph, SQLite e LLM da Groq ou local, com Ollama.

### [Serviço 2: FinLab](finlab/README.md)

Serviço de **RAG** (Retrieval-Augmented Generation) para consultar relatórios financeiros de empresas listadas em bolsa. Os documentos, vindos da SEC ou de arquivos próprios, são convertidos em embeddings e armazenados em um banco vetorial. A API recupera os trechos mais relevantes para cada pergunta (`/search`) e pode gerar uma resposta com base neles (`/rag`).

**Tecnologias:** FastAPI, Qdrant local, busca híbrida com FastEmbed e LLM da Groq.
