# Sistema de pedidos para pastelaria

[![Backend CI](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/backend-ci.yml/badge.svg?branch=main)](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/backend-ci.yml)
[![Frontend CI](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/frontend-ci.yml/badge.svg?branch=main)](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/frontend-ci.yml)

O projeto tem como objetivo permitir que clientes consultem o cardápio, montem pedidos e acompanhem o preparo, enquanto a equipe da pastelaria gerencia o atendimento.

**Em desenvolvimento.** A API já permite criar uma conta, fazer login, renovar o acesso e abrir um pedido. O pedido começa vazio, com status `PENDENTE` e preço zero. A interface React ainda exibe a página inicial do Vite. Para experimentar o fluxo atual, use o [Swagger UI](http://localhost:8001/docs) após a instalação.

[Instalação](#instalação) · [Endpoints](#endpoints) · [Testes](#testes) · [Roadmap](#roadmap)

## Tecnologias

| Área | Ferramentas |
| --- | --- |
| API | Python 3.12, FastAPI, Uvicorn, Pydantic Settings e Poetry 2.4.1 |
| Persistência | PostgreSQL 17, SQLAlchemy 2, Psycopg 3 e Alembic |
| Autenticação | JWT com python-jose e hash de senhas com Passlib e bcrypt |
| Interface | React 19, JavaScript, Vite 8, Tailwind CSS 4 e Node.js 24 |
| Qualidade | Pytest, HTTPX, Ruff, Vitest, Testing Library e Oxlint |
| Infraestrutura | Docker Compose, Nginx e GitHub Actions |

## Arquitetura

O monorepo reúne três serviços definidos em [compose.yaml](compose.yaml). O Nginx serve o build do frontend. A API recebe requisições HTTP e acessa o PostgreSQL pela rede interna do Compose. A integração entre a interface e a API está planejada.

| Diretório | Responsabilidade |
| --- | --- |
| [backend/app](backend/app) | Registro das rotas, configuração e sessões de banco |
| [backend/app/auth](backend/app/auth) | Cadastro, login, emissão de tokens e identificação do usuário |
| [backend/app/core](backend/app/core) | Geração e verificação de hashes de senha |
| [backend/app/orders](backend/app/orders) | Modelo e rota de criação de pedidos |
| [backend/migrations](backend/migrations) | Histórico de alterações do esquema do banco |
| [backend/tests](backend/tests) | Testes da API e das regras de autenticação |
| [frontend/src](frontend/src) | Componentes, estilos e testes da interface |

## Instalação

Instale o Git e o Docker com Compose v2. Com os serviços em contêineres, Python e Node.js só são necessários na máquina para executar as verificações locais.

```bash
git clone https://github.com/odraude222k/sistema-de-pedidos-pastelaria.git
cd sistema-de-pedidos-pastelaria
```

### Variáveis de ambiente

Na raiz do repositório, copie [.env.example](.env.example) para `.env`. Se o arquivo já existir, preserve a configuração local.

```powershell
Copy-Item .env.example .env
```

No Linux, macOS ou Git Bash, use `cp .env.example .env`.

| Variável | Uso |
| --- | --- |
| `POSTGRES_DB` | Nome do banco, inicialmente `pastelaria` |
| `POSTGRES_USER` | Usuário do PostgreSQL, inicialmente `pastelaria` |
| `POSTGRES_PASSWORD` | Senha do banco para desenvolvimento |
| `POSTGRES_PORT` | Porta do banco na máquina, inicialmente `5433` |
| `DATABASE_URL` | Conexão do backend e do Alembic quando executados fora do Docker |
| `FRONTEND_PORT` | Porta da interface, inicialmente `3000` |
| `SECRET_KEY` | Chave de assinatura dos tokens JWT |
| `ALGORITHM` | Algoritmo de assinatura, por padrão `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do token de acesso, por padrão 30 minutos |

Substitua a senha e a chave de exemplo antes de iniciar os serviços. Para gerar uma chave aleatória com Python, execute `python -c "import secrets; print(secrets.token_hex(32))"` e copie o resultado para `SECRET_KEY`. Mantenha o `.env` fora do Git.

Ao mudar as credenciais ou a porta, ajuste também a URL local no formato `postgresql+psycopg://USUARIO:SENHA@localhost:5433/BANCO`. Dentro do Docker, o Compose monta a URL com as variáveis do PostgreSQL e usa `db:5432`.

### Inicialização e migrations

Execute na raiz do projeto com o Docker em funcionamento.

```bash
docker compose up -d --build
docker compose ps
docker compose exec backend alembic upgrade head
docker compose exec backend alembic current
```

O backend aguarda o banco ficar saudável. O Alembic aplica as migrations em uma etapa separada. Repita `upgrade head` após receber novas migrations e confira se `current` indica `(head)`.

| Serviço | Endereço padrão |
| --- | --- |
| Interface | <http://localhost:3000> |
| Saúde da API | <http://localhost:8001/health> |
| Swagger UI | <http://localhost:8001/docs> |
| ReDoc | <http://localhost:8001/redoc> |
| OpenAPI | <http://localhost:8001/openapi.json> |

Use `docker compose logs -f backend` para acompanhar a API e `docker compose down` para encerrar os serviços. Os dados permanecem no volume `postgres_data`.

## Endpoints

A URL base no Docker é `http://localhost:8001`. Envie os corpos das requisições em JSON.

| Método e rota | Entrada | Sucesso |
| --- | --- | --- |
| `GET /health` | Sem corpo | `200` com `{"status":"ok"}` |
| `POST /auth/criar_conta` | `nome`, `email`, `senha` | `201` com mensagem de cadastro |
| `POST /auth/login` | `email`, `senha` | `200` com `access_token`, `refresh_token` e `token_type` |
| `POST /auth/refresh` | `refresh_token` | `200` com novo `access_token` e `token_type` |
| `POST /orders/pedido` | Cabeçalho `Authorization: Bearer <access_token>`, sem corpo | `200` com o ID do pedido no texto de `Mensagem` |

### Como criar o primeiro pedido

1. Abra o [Swagger UI](http://localhost:8001/docs), expanda `POST /auth/criar_conta`, clique em **Try it out** e execute com os dados fictícios abaixo.

   ```json
   {
     "nome": "Ana Silva",
     "email": "ana@example.com",
     "senha": "SenhaDeExemplo123!"
   }
   ```

2. Em `POST /auth/login`, envie apenas `email` e `senha` com os mesmos valores. Copie o valor de `access_token`.
3. Clique em **Authorize**, cole apenas o token e confirme. O Swagger adiciona o prefixo `Bearer`.
4. Execute `POST /orders/pedido`. A resposta terá o formato `{"Mensagem":"Pedido criado com sucesso. ID do pedido 1"}`. O ID varia a cada criação.
5. Quando o acesso expirar, envie `{"refresh_token":"<token de renovação>"}` para `POST /auth/refresh` e atualize a autorização com o novo token. O token de renovação vale sete dias.

Um e-mail já cadastrado gera `409`. Credenciais inválidas ou tokens expirados geram `401`. Campos obrigatórios ausentes geram `422`.

## Testes

Para executar as verificações fora dos contêineres, configure o `.env` da raiz e instale Python 3.12, Poetry 2.4.1, Node.js 24 e npm. Execute os comandos a partir da raiz.

```bash
cd backend
poetry install
poetry run ruff check .
poetry run ruff format --check .
poetry run pytest
cd ../frontend
npm ci
npm run lint
npm test
npm run build
cd ..
```

Com as dependências instaladas e o Make disponível, use os atalhos do [Makefile](Makefile).

```bash
make lint-backend
make test-backend
make lint-frontend
make test-frontend
make build-frontend
```

Os testes da API usam SQLite em memória para isolar os dados. Eles cobrem cadastro, senhas, login, renovação de tokens, acesso às rotas protegidas e criação de pedidos. A compatibilidade das migrations com PostgreSQL exige uma verificação separada.

A cada push ou pull request, os [workflows do GitHub Actions](.github/workflows) verificam o código, executam os testes e constroem as imagens Docker. O workflow do frontend também valida o build de produção.

## Decisões técnicas

- **Autoria do pedido.** A API obtém o usuário pelo token de acesso e verifica se a conta continua ativa. O cliente não precisa informar o ID do proprietário.
- **Tokens com funções distintas.** A rota de pedidos aceita o token de acesso. A rota de renovação exige o tipo `refresh`, o que permite renovar o acesso sem reenviar a senha.
- **Senhas centralizadas.** O módulo [security.py](backend/app/core/security.py) concentra a geração e a verificação dos hashes para manter a mesma política no cadastro e no login.
- **Sessões por requisição.** A dependência `get_db` gerencia a sessão do SQLAlchemy e permite substituir o banco nos testes.
- **Esquema versionado.** O Alembic usa os metadados compartilhados pelos modelos de usuário e pedido para acompanhar a evolução do banco.

## Roadmap

As etapas abaixo propõem uma ordem de implementação para completar o fluxo de atendimento.

- [ ] **Cardápio** — cadastrar produtos e consultar preços e disponibilidade.
- [ ] **Itens do pedido** — adicionar e remover produtos, alterar quantidades e calcular o total no servidor.
- [ ] **Acompanhamento** — consultar o histórico do cliente e definir regras para cancelamento e finalização.
- [ ] **Interface do cliente** — integrar cadastro, login, cardápio e carrinho à API.
- [ ] **Painel da pastelaria** — permitir que a equipe acompanhe e atualize os pedidos com controle de permissões.
- [ ] **Validação do fluxo completo** — testar migrations no PostgreSQL e automatizar o percurso do cadastro à finalização do pedido.
