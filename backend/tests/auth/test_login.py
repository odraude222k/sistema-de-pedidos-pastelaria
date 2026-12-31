import pytest
from jose import jwt
from sqlalchemy.orm import Session

from app.config import settings

ROTA = "/auth/login"


@pytest.fixture
def credenciais(usuario_salvo, dados_usuario):
    return {"email": usuario_salvo.email, "senha": dados_usuario["senha"]}


@pytest.fixture
def resposta_login(cliente, credenciais):
    return cliente.post(ROTA, json=credenciais)


def test_login_com_credenciais_corretas(resposta_login):
    """Confirma que o login com e-mail e senha corretos retorna 200."""
    assert resposta_login.status_code == 200


def test_rejeita_senha_incorreta(cliente, credenciais):
    """Verifica se a API retorna 401 para uma senha incorreta."""
    resposta = cliente.post(ROTA, json={**credenciais, "senha": "senha-errada"})

    assert resposta.status_code == 401


def test_rejeita_email_inexistente(cliente, credenciais):
    """Verifica se a API retorna 401 para um e-mail sem cadastro."""
    resposta = cliente.post(ROTA, json={**credenciais, "email": "outra@example.com"})

    assert resposta.status_code == 401


def test_rejeita_usuario_inativo(cliente, banco, usuario_salvo, credenciais):
    """Confirma que uma conta inativa recebe 401 mesmo com a senha correta."""
    with Session(banco) as sessao:
        usuario_salvo.ativo = False
        sessao.add(usuario_salvo)
        sessao.commit()

    resposta = cliente.post(ROTA, json=credenciais)

    assert resposta.status_code == 401


@pytest.mark.parametrize("campo", ["senha", "email"])
def test_login_sem_campo_obrigatorio(cliente, credenciais, campo):
    """Confirma que a API retorna 422 e identifica a senha ou o e-mail ausente."""
    del credenciais[campo]
    resposta = cliente.post(ROTA, json=credenciais)

    assert resposta.status_code == 422
    assert resposta.json()["detail"][0]["loc"] == ["body", campo]


@pytest.mark.parametrize("tipo", ["access", "refresh"])
def test_login_retorna_token_valido(resposta_login, usuario_salvo, tipo):
    """Valida a assinatura, a expiração, o titular e o tipo de cada token."""
    token = resposta_login.json()[f"{tipo}_token"]
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
        options={"require_exp": True, "require_sub": True},
    )

    assert payload["sub"] == str(usuario_salvo.id)
    assert payload["tipo"] == tipo


def test_login_retorna_tipo_bearer(resposta_login):
    """Confirma que o login informa Bearer como tipo de autenticação."""
    assert resposta_login.json()["token_type"] == "Bearer"
