import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from app import database


@pytest.fixture
def postgres(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Defina TEST_DATABASE_URL para testar com PostgreSQL")

    schema = f"teste_{uuid4().hex}"
    engine = create_engine(
        url,
        connect_args={
            "options": f"-c search_path={schema} -c statement_timeout=15000",
        },
    )
    # O env.py do Alembic importa este engine a cada comando.
    monkeypatch.setattr(database, "engine", engine)
    try:
        with engine.begin() as conn:
            conn.execute(CreateSchema(schema))
        try:
            yield engine
        finally:
            with engine.begin() as conn:
                conn.execute(DropSchema(schema, cascade=True))
    finally:
        engine.dispose()


@pytest.fixture
def banco(postgres):
    command.upgrade(Config("alembic.ini"), "head")
    return postgres
