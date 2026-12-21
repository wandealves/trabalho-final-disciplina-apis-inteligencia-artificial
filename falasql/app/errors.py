"""Erros de domínio. Cada um define o status HTTP e uma mensagem segura para o cliente."""


class ErroFalaSQL(Exception):
    status = 500
    codigo = "erro_interno"

    def __init__(self, mensagem: str, **detalhes):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes


class PerguntaNaoRespondivel(ErroFalaSQL):
    status = 422
    codigo = "pergunta_nao_respondivel"


class SQLNaoObtido(ErroFalaSQL):
    status = 422
    codigo = "sql_valido_nao_obtido"


class ErroLLM(ErroFalaSQL):
    status = 502
    codigo = "falha_no_llm"


class LLMNaoConfigurado(ErroFalaSQL):
    status = 503
    codigo = "llm_nao_configurado"


class BancoIndisponivel(ErroFalaSQL):
    status = 503
    codigo = "banco_indisponivel"


class TempoExcedido(ErroFalaSQL):
    status = 504
    codigo = "tempo_excedido"


class SQLInvalido(ErroFalaSQL):
    """SQL recusado pela validação ou pelo banco. O grafo captura e tenta corrigir."""

    status = 422
    codigo = "sql_invalido"
