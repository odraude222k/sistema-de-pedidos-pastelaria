import pytest

from app.core.security import verificar_senha

ROTA = "/auth/criar_conta"


def test_criar_conta_com_dados_validos(cliente, dados_usuario):
    """Verifica se a API retorna 201 ao receber dados válidos."""
    resposta = cliente.post(ROTA, json=dados_usuario)

    assert resposta.status_code == 201


def test_rejeita_email_duplicado(cliente, dados_usuario):
    """Confirma que a API retorna 409 ao reutilizar um e-mail já cadastrado."""
    assert cliente.post(ROTA, json=dados_usuario).status_code == 201

    resposta = cliente.post(ROTA, json={**dados_usuario, "nome": "Outro nome"})

    assert resposta.status_code == 409


@pytest.mark.parametrize("campo", ["nome", "senha", "email"])
def test_rejeita_campo_obrigatorio_ausente(cliente, dados_usuario, campo):
    """Verifica se a API retorna 422 e identifica o campo ausente (nome, senha ou e-mail)."""
    del dados_usuario[campo]

    resposta = cliente.post(ROTA, json=dados_usuario)

    assert resposta.status_code == 422
    assert resposta.json()["detail"][0]["loc"] == ["body", campo]


def test_rejeita_campo_admin(cliente, dados_usuario):
    """Confirma que a API retorna 422 se o cliente enviar admin=True no cadastro."""
    resposta = cliente.post(ROTA, json={**dados_usuario, "admin": True})

    assert resposta.status_code == 422
    assert resposta.json()["detail"][0]["loc"] == ["body", "admin"]


def test_persiste_usuario_no_banco(usuario_salvo, dados_usuario):
    """Confere se o banco gerou um ID e salvou o nome e o e-mail informados."""
    assert usuario_salvo.id is not None
    assert usuario_salvo.nome == dados_usuario["nome"]
    assert usuario_salvo.email == dados_usuario["email"]


def test_armazena_hash_valido_da_senha(usuario_salvo, dados_usuario):
    """Verifica se o valor salvo difere da senha original e é um hash válido dela."""
    assert usuario_salvo.senha != dados_usuario["senha"]
    assert verificar_senha(dados_usuario["senha"], usuario_salvo.senha)


def test_define_valores_padrao(usuario_salvo):
    """Confirma que a conta é criada ativa e sem privilégios de administrador."""
    assert usuario_salvo.ativo is True
    assert usuario_salvo.admin is False
