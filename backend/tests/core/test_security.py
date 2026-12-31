import pytest

from app.core.security import bcrypt_context, gerar_hash_senha, verificar_senha

SENHA = "SenhaDeTeste!42"


@pytest.fixture(scope="module")
def senha_hash():
    return gerar_hash_senha(SENHA)


def test_gera_hash_bcrypt(senha_hash):
    """Confirma que o hash gerado é reconhecido como bcrypt."""
    assert bcrypt_context.identify(senha_hash) == "bcrypt"


def test_hash_difere_da_senha_original(senha_hash):
    """Verifica se a função não devolve a senha em texto puro."""
    assert senha_hash != SENHA


def test_aceita_senha_correta(senha_hash):
    """Confirma que a senha original é aceita pelo verificador."""
    assert verificar_senha(SENHA, senha_hash) is True


def test_rejeita_senha_incorreta(senha_hash):
    """Verifica se a troca de um único caractere invalida a senha."""
    assert verificar_senha("SenhaDeTeste!43", senha_hash) is False


def test_mesma_senha_gera_hashes_diferentes(senha_hash):
    """Confirma que dois hashes distintos são válidos para a mesma senha."""
    outro_hash = gerar_hash_senha(SENHA)

    assert outro_hash != senha_hash
    assert verificar_senha(SENHA, senha_hash) is True
    assert verificar_senha(SENHA, outro_hash) is True
