from decimal import Decimal

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

ANTERIOR = "c7d2e9014a85"
REVISAO = "d8f4a2b91c60"
INDICE = "uq_pedidos_usuario_pendente"


def test_migration_pedidos_com_dados_existentes(postgres):
    config = Config("alembic.ini")
    command.upgrade(config, ANTERIOR)
    with postgres.begin() as conn:
        executar = conn.exec_driver_sql
        executar("""INSERT INTO usuarios (nome,email,senha,ativo,admin)
            VALUES ('Ana','ana@example.org','x',true,false),
                   ('Bia','bia@example.org','x',true,false)""")
        executar("INSERT INTO categorias (nome) VALUES ('Teste')")
        executar("""INSERT INTO produtos (nome,categoria_id,preco)
            SELECT 'Pastel', MAX(id), 12.50 FROM categorias""")
        executar("""INSERT INTO "Pedidos" (usuario,status,preco) VALUES
            (1,'PENDENTE',99),(1,'PENDENTE',99),(1,'PENDENTE',99),
            (2,'CONFIRMADO',77),(2,'PENDENTE',99)""")
        executar("""INSERT INTO itens_pedido (pedido_id,produto_id,quantidade,preco_unitario)
            VALUES (1,1,2,1.25),(2,1,3,2.15)""")
        itens = executar("SELECT * FROM itens_pedido ORDER BY id").all()

    def verificar(revisao):
        atualizado = revisao == REVISAO
        insp = inspect(postgres)
        colunas = {c["name"]: c for c in insp.get_columns("Pedidos")}
        indices = {i["name"]: i for i in insp.get_indexes("Pedidos")}
        assert ("atualizado_em" in colunas) == atualizado
        assert (INDICE in indices) == atualizado
        with postgres.connect() as conn:
            executar = conn.exec_driver_sql
            assert (
                executar("SELECT version_num FROM alembic_version").scalar_one()
                == revisao
            )
            assert executar("SELECT * FROM itens_pedido ORDER BY id").all() == itens
            assert executar(
                'SELECT status, preco FROM "Pedidos" ORDER BY id'
            ).all() == [
                ("CANCELADO", Decimal("2.50")),
                ("PENDENTE", Decimal("6.45")),
                ("CANCELADO", 0),
                ("CONFIRMADO", 77),
                ("PENDENTE", 0),
            ]
            if atualizado:
                assert not colunas["atualizado_em"]["nullable"]
                assert indices[INDICE]["unique"]
                assert (
                    executar('SELECT count(atualizado_em) FROM "Pedidos"').scalar_one()
                    == 5
                )

    command.upgrade(config, REVISAO)
    verificar(REVISAO)
    with pytest.raises(IntegrityError) as erro, postgres.begin() as conn:
        conn.exec_driver_sql("""INSERT INTO "Pedidos" (usuario,status,preco)
            VALUES (1,'PENDENTE',0)""")
    assert erro.value.orig.diag.constraint_name == INDICE
    # O downgrade desfaz a estrutura e mantém as correções dos dados.
    command.downgrade(config, ANTERIOR)
    verificar(ANTERIOR)
    command.upgrade(config, REVISAO)
    verificar(REVISAO)
