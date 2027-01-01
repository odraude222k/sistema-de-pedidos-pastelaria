# Sistema de pedidos para pastelaria

[![Backend CI](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/backend-ci.yml/badge.svg?branch=main)](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/backend-ci.yml)
[![Frontend CI](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/frontend-ci.yml/badge.svg?branch=main)](https://github.com/odraude222k/sistema-de-pedidos-pastelaria/actions/workflows/frontend-ci.yml)

O projeto tem como objetivo permitir que clientes consultem o cardápio, montem pedidos e acompanhem o preparo, enquanto a equipe da pastelaria gerencia o atendimento.

**Em desenvolvimento.** A API permite criar uma conta, fazer login, renovar o acesso, gerenciar o cardápio e adicionar produtos a um pedido. O pedido começa vazio, com status `PENDENTE` e preço zero. A interface React ainda exibe a página inicial do Vite. Para experimentar o fluxo atual, use o [Swagger UI](http://localhost:8001/docs) após a instalação.

[Instalação](#instalação) · [Endpoints](#endpoints) · [Testes](#testes) · [Roadmap](#roadmap)

## Tecnologias

| Área | Ferramentas |
| --- | --- |
| API | Python 3.12, FastAPI, Uvicorn, Pydantic Settings e Poetry 2.4.1 |
| Persistência | PostgreSQL 17, SQLAlchemy 2, Psycopg 3 e Alembic |
| Autenticação | JWT com python-jose e hash de senhas com Passlib e bcrypt |
| Interface | React 19, JavaScript, Vite 8, Tailwind CSS 4 e Node.js 24 |
| Qualidade | Pytest, pytest-cov, HTTPX, Ruff, Vitest, Testing Library e Oxlint |
| Infraestrutura | Docker Compose, Nginx e GitHub Actions |

## Arquitetura

O monorepo reúne três serviços definidos em [compose.yaml](compose.yaml). O Nginx serve o build do frontend. A API recebe requisições HTTP e acessa o PostgreSQL pela rede interna do Compose. A integração entre a interface e a API está planejada.

| Diretório | Responsabilidade |
| --- | --- |
| [backend/app](backend/app) | Registro das rotas, configuração e sessões de banco |
| [backend/app/auth](backend/app/auth) | Cadastro, login, emissão de tokens e identificação do usuário |
| [backend/app/core](backend/app/core) | Geração e verificação de hashes de senha |
| [backend/app/categories](backend/app/categories) | Cadastro e consulta das categorias do cardápio |
| [backend/app/products](backend/app/products) | Modelos, validação e CRUD do cardápio |
| [backend/app/orders](backend/app/orders) | Modelos e regras para criação de pedidos e inclusão de itens |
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
| `POST /categories` | Administrador; `nome`, `descricao` e `ativo` | `201` com a categoria |
| `GET /categories` | Público, sem corpo | `200` com as categorias ativas |
| `POST /products` | Administrador; `categoria_id`, `nome`, `preco` e campos opcionais | `201` com o produto |
| `GET /products` | Público; filtro opcional `categoria_id` | `200` com produtos disponíveis |
| `GET /products/admin` | Administrador | `200` com todos os produtos, inclusive os inativos |
| `GET /products/{produto_id}` | Público | `200` com o produto disponível |
| `PATCH /products/{produto_id}` | Administrador; campos a atualizar | `200` com o produto atualizado |
| `DELETE /products/{produto_id}` | Administrador | `204`, desativa o produto sem apagar o histórico |
| `POST /orders/pedido` | Cabeçalho `Authorization: Bearer <access_token>`, sem corpo | `200` com `Mensagem` e `id` do pedido novo ou reutilizado |
| `POST /orders/{pedido_id}/items` | Cliente autenticado; `produto_id`, `quantidade`, `observacao` opcional | `201` com o item e o preço total do pedido |
| `POST /orders/{pedido_id}/items/batch` | Cliente autenticado; lista `itens` (1 a 100) | `201` com os itens adicionados e o preço total do pedido |
| `DELETE /orders/{pedido_id}/items/{item_id}` | Proprietário do pedido pendente; sem corpo | `200` com IDs e preço total atualizado |
| `POST /orders/{pedido_id}/confirmar` | Proprietário do pedido pendente com itens; sem corpo | `200` com status `CONFIRMADO` e preço total |
| `POST /orders/{pedido_id}/cancelar` | Proprietário do pedido pendente; sem corpo | `200` com status `CANCELADO` e preço total |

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
4. Execute `POST /orders/pedido`. A resposta de uma nova criação terá o formato `{"Mensagem":"Pedido criado com sucesso. ID do pedido 1","id":1}`. Se já houver um pedido pendente válido, a API retorna seu ID existente, evitando carrinhos duplicados.
5. Quando o acesso expirar, envie `{"refresh_token":"<token de renovação>"}` para `POST /auth/refresh` e atualize a autorização com o novo token. O token de renovação vale sete dias.

Um e-mail já cadastrado gera `409`. Credenciais inválidas ou tokens expirados geram `401`. Campos obrigatórios ausentes geram `422`.

### Como cadastrar produtos e adicionar itens ao pedido

1. Com o token de um administrador existente, cadastre uma categoria em `POST /categories`, por exemplo `{"nome":"Pastéis salgados"}`.
2. Use o ID retornado em `POST /products`, por exemplo `{"categoria_id":1,"nome":"Pastel de carne","preco":"12.50"}`. O preço aceita até duas casas decimais.
3. Com o token do cliente, crie um pedido e consulte o cardápio em `GET /products`.
4. Envie `{"produto_id":1,"quantidade":2,"observacao":"Sem cebola"}` a `POST /orders/{pedido_id}/items`, usando os IDs reais do produto e do pedido.

O cliente não envia preços nem o ID do proprietário. O servidor registra o preço unitário atual do produto e calcula o total. Cada inclusão cria um item separado, permitindo observações e preços históricos distintos. Apenas pedidos pendentes do próprio usuário aceitam itens; a quantidade aceita é de 1 a 1000 por item. Operações administrativas exigem uma conta ativa com `admin=True` no banco; o cadastro público não concede essa permissão.

Para incluir produtos de categorias diferentes em uma única requisição, envie a lista `itens` para `POST /orders/{pedido_id}/items/batch`. Por exemplo, `{"itens":[{"produto_id":1,"quantidade":2},{"produto_id":2,"quantidade":1}]}` inclui os dois produtos no mesmo pedido, independentemente de suas categorias. Se qualquer item for inválido ou estiver indisponível, nenhuma inclusão dessa requisição será gravada e o total anterior será mantido. A rota individual continua disponível.

Para retirar um item de um pedido pendente, envie `DELETE /orders/{pedido_id}/items/{item_id}` com o token do proprietário. Use o ID do item retornado pela inclusão, não o ID do produto. Todas as unidades daquele item são removidas, sem excluir o produto do cardápio ou os demais itens. O total é atualizado com base no preço unitário registrado na compra; se o pedido ficar vazio, o total será zero.

### Consistência e ciclo de vida do pedido

- O total é recalculado pela soma de `quantidade × preco_unitario` de todos os itens após cada inclusão ou remoção, sem depender do total anterior. Um pedido vazio vale zero.
- Produtos gratuitos (preço zero) são permitidos, por exemplo como brindes. A confirmação exige pelo menos um item, não um total positivo. Preços negativos continuam proibidos.
- `POST /orders/{pedido_id}/confirmar` encerra a edição do carrinho, passando de `PENDENTE` para `CONFIRMADO`. Pedidos vazios, expirados ou não pendentes retornam `409`. A entrega e o pagamento não são confirmados por essa rota.
- `POST /orders/{pedido_id}/cancelar` cancela um carrinho pendente e preserva seus itens no histórico.
- Cada usuário tem no máximo um pedido pendente. A abertura de um pedido existente e alterações nos itens renovam o prazo de 24 horas de inatividade. Ao tentar criar ou editar um pedido expirado, ele é cancelado; uma criação abre um novo carrinho. Não há um processo de limpeza em segundo plano, portanto a expiração é aplicada sob demanda.
- A migration corrige os totais pendentes existentes e cancela duplicatas, preservando as linhas e priorizando o pedido mais recente com itens. Pedidos anteriores recebem a data da migration como início do prazo de inatividade. O downgrade remove os novos campos e restrições, sem reabrir os pedidos cancelados ou restaurar totais incorretos.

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

Os testes da API usam SQLite em memória para isolar os dados, com chaves estrangeiras habilitadas. Eles cobrem cadastro, senhas, login, renovação de tokens, acesso às rotas protegidas, categorias, produtos, criação de pedidos, autorização e cálculo dos itens. A compatibilidade das migrations com PostgreSQL exige uma verificação separada.

A cada push ou pull request, os [workflows do GitHub Actions](.github/workflows) verificam o código, executam os testes e constroem as imagens Docker. O workflow do frontend também valida o build de produção.

### Cobertura do backend

Após instalar as dependências com `poetry install` em `backend/`, execute `make test-backend` na raiz ou `poetry run pytest` em `backend/`. O pytest-cov mede as linhas e as ramificações do código em `backend/app/`.

Para incluir os testes de migration e concorrência, defina `TEST_DATABASE_URL` no ambiente antes de executar `make test-backend`. Use um banco PostgreSQL 17 exclusivo para testes com permissão para criar schemas, por exemplo `postgresql+psycopg://teste:teste@localhost:5432/pastelaria_test`. Cada teste cria e remove seu próprio schema. Sem essa variável, apenas os testes de integração com PostgreSQL ficam de fora. O CI configura esse banco automaticamente.

- No terminal, a coluna `Missing` indica as linhas e os caminhos de decisão que os testes não executaram.
- Abra `backend/htmlcov/index.html` no navegador para explorar a cobertura por arquivo.
- No GitHub Actions, consulte o resumo da execução do workflow **Backend CI**.

O percentual combina linhas e ramificações. Executar apenas parte dos testes substitui o relatório local pelos resultados daquela seleção. Rode a suíte completa para medir o backend inteiro.

## Decisões técnicas

- **Autoria do pedido.** A API obtém o usuário pelo token de acesso e verifica se a conta continua ativa. O cliente não precisa informar o ID do proprietário.
- **Tokens com funções distintas.** A rota de pedidos aceita o token de acesso. A rota de renovação exige o tipo `refresh`, o que permite renovar o acesso sem reenviar a senha.
- **Senhas centralizadas.** O módulo [security.py](backend/app/core/security.py) concentra a geração e a verificação dos hashes para manter a mesma política no cadastro e no login.
- **Sessões por requisição.** A dependência `get_db` gerencia a sessão do SQLAlchemy e permite substituir o banco nos testes.
- **Esquema versionado.** O Alembic usa os metadados compartilhados pelos modelos para acompanhar a evolução do banco.
- **Preços e histórico.** Valores monetários usam `Numeric` e `Decimal`. O item mantém o preço unitário da compra; a desativação de um produto não remove os itens existentes. A inclusão e a remoção usam uma única transação, bloqueiam o pedido e recalculam o total a partir dos itens.
- **Carrinho único.** Um índice único parcial protege contra mais de um pedido pendente por usuário. O bloqueio do usuário serializa as criações concorrentes no PostgreSQL.

## Roadmap

As etapas abaixo propõem uma ordem de implementação para completar o fluxo de atendimento.

- [x] **Cardápio** - cadastrar produtos e consultar preços e disponibilidade.
- [x] **Inclusão de itens** - adicionar produtos ao pedido e calcular o total no servidor.
- [x] **Remoção de itens** - retirar um item do pedido e atualizar o total.
- [ ] **Edição dos itens** - alterar quantidades.
- [x] **Consistência e ciclo de vida** — recalcular totais, confirmar e cancelar pedidos pendentes e evitar carrinhos duplicados.
- [ ] **Acompanhamento** — consultar o histórico do cliente e gerenciar os estados de preparo, entrega e finalização.
- [ ] **Interface do cliente** — integrar cadastro, login, cardápio e carrinho à API.
- [ ] **Painel da pastelaria** — permitir que a equipe acompanhe e atualize os pedidos com controle de permissões.
- [ ] **Validação do fluxo completo** — testar migrations no PostgreSQL e automatizar o percurso do cadastro à finalização do pedido.
