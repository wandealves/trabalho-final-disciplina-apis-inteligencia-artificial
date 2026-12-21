import httpx
import pytest
from app import dependencies as deps
from app import main
from app.config import Settings
from fastapi.testclient import TestClient
from tests.conftest import LLMFalso

from app.agent.agent import AgenteSQL, Interpretacao
from app.agent.llm import LLMLangChain, criar_llm
from app.repository.database import Banco

ROTA = "/api/v1/consultas"


@pytest.fixture
def cliente(banco):
    # Sem "with", o lifespan não roda e o banco real não é tocado.
    main.app.dependency_overrides[deps.obter_banco] = lambda: banco
    main.app.dependency_overrides[deps.obter_settings] = lambda: Settings(
        _env_file=None, llm_provider="groq", groq_api_key=""
    )
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def usar(llm, banco):
    main.app.dependency_overrides[deps.obter_agente] = lambda: AgenteSQL(llm, banco, 0)


def test_consulta_ok(cliente, banco):
    usar(LLMFalso(["SELECT COUNT(*) AS total FROM pedidos"]), banco)
    r = cliente.post(ROTA, json={"pergunta": "Quantos pedidos existem?"})
    assert r.status_code == 200
    assert r.json()["colunas"] == ["total"] and r.json()["linhas"] == [[600]]


@pytest.mark.parametrize("corpo", [{}, {"pergunta": "   "}, {"pergunta": "a" * 1001}])
def test_entrada_invalida(cliente, banco, corpo):
    usar(LLMFalso([]), banco)
    assert cliente.post(ROTA, json=corpo).status_code == 422


def test_erros_422(cliente, banco):
    usar(LLMFalso(["DROP TABLE pedidos"]), banco)
    r = cliente.post(ROTA, json={"pergunta": "apague tudo"})
    assert r.status_code == 422 and r.json()["erro"]["codigo"] == "sql_valido_nao_obtido"
    usar(LLMFalso([], interpretacao=Interpretacao(interpretacao="", tabelas=[], respondivel=False, altera_dados=False)), banco)
    r = cliente.post(ROTA, json={"pergunta": "vai chover?"})
    assert r.status_code == 422 and r.json()["erro"]["codigo"] == "pergunta_nao_respondivel"


@pytest.mark.parametrize("excecao,status", [
    (RuntimeError("chave gsk_segredo"), 502), (httpx.ReadTimeout("lento"), 504),
])
def test_falha_do_llm_nao_vaza_detalhes(cliente, banco, excecao, status):
    class ChatQuebrado:
        def with_structured_output(self, _):
            raise excecao

    usar(LLMLangChain(ChatQuebrado()), banco)
    r = cliente.post(ROTA, json={"pergunta": "qualquer coisa"})
    assert r.status_code == status and "segredo" not in r.text


def test_sem_chave_groq_da_503(cliente):
    main.app.dependency_overrides[deps.obter_agente] = lambda: criar_llm(
        Settings(_env_file=None, llm_provider="groq", groq_api_key="")
    )
    r = cliente.post(ROTA, json={"pergunta": "qualquer coisa"})
    assert r.status_code == 503 and r.json()["erro"]["codigo"] == "llm_nao_configurado"


def test_esquema_e_health(cliente, tmp_path):
    assert len(cliente.get("/api/v1/esquema").json()["tabelas"]) == 5
    r = cliente.get("/health")
    assert r.status_code == 200 and r.json()["llm_configurado"] is False
    main.app.dependency_overrides[deps.obter_banco] = lambda: Banco(tmp_path / "nada.db")
    assert cliente.get("/health").status_code == 503
    assert cliente.get("/api/v1/esquema").status_code == 503
