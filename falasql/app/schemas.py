from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ConsultaRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"pergunta": "Quais são os 10 clientes com maior volume de pedidos neste mês?"}
        }
    )

    pergunta: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)
    ] = Field(description="Pergunta em linguagem natural sobre os dados")


class ConsultaResponse(BaseModel):
    pergunta: str
    interpretacao: str = Field(description="Como o agente entendeu a pergunta")
    tabelas: list[str] = Field(description="Tabelas usadas pela consulta")
    sql: str
    aprovada: bool = Field(description="Se a revisão por LLM aprovou o SQL")
    revisoes: int = Field(description="Quantas vezes o SQL foi refeito")
    colunas: list[str]
    linhas: list[list[Any]]
    total_linhas: int = Field(description="Quantidade de linhas devolvidas nesta resposta")
    truncado: bool = Field(description="Se havia mais linhas além do limite")
    resposta: str = Field(description="Resultado explicado em português")
    avisos: list[str]


class Coluna(BaseModel):
    nome: str
    tipo: str
    chave_primaria: bool


class Relacionamento(BaseModel):
    coluna: str
    tabela_referenciada: str
    coluna_referenciada: str


class Tabela(BaseModel):
    nome: str
    colunas: list[Coluna]
    relacionamentos: list[Relacionamento]


class EsquemaResponse(BaseModel):
    tabelas: list[Tabela]


class HealthResponse(BaseModel):
    status: str
    banco: str
    provedor: str
    modelo: str
    llm_configurado: bool


class Erro(BaseModel):
    codigo: str
    mensagem: str
    detalhes: dict[str, Any] = {}


class ErroResponse(BaseModel):
    erro: Erro
