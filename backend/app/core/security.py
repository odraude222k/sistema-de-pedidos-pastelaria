from passlib.context import CryptContext

bcrypt_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)


def gerar_hash_senha(senha: str) -> str:
    return bcrypt_context.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return bcrypt_context.verify(senha, senha_hash)
