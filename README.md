# Projeto Ciência de Dados — Previsão de Surto de Dengue

Projeto desenvolvido para a disciplina de Ciência de Dados, com foco na coleta, processamento e análise de dados públicos (dengue, clima, população e indicadores socioeconômicos das 27 capitais brasileiras), utilizando pipeline ETL em Python, PostgreSQL + Flyway, Machine Learning (RandomForest), API FastAPI e interface Angular.

## Integrantes

- **José Kauã de Lima Souza**
- **Leandro Felix de Almeida Silva**
- **Davi Barbosa Gibson**

## Estrutura do Projeto

```text
projeto-ciencia-de-dados/
├── backend/
│   ├── api/                  # API REST em FastAPI (GET /capitais, POST /prever-surto)
│   ├── etl/
│   │   ├── extractors/       # Extração (IBGE, indicadores CSV, dengue, clima)
│   │   ├── transformers/     # Consolidação da tabela do modelo (tb_dataset_modelo)
│   │   └── loaders/          # Carga em lote no PostgreSQL
│   └── utils/                # Conexão com banco, sanitizer e logger
├── frontend/                 # Interface web em Angular (porta 4200)
├── database/
│   ├── init/                 # Criação inicial dos schemas `core` e `dominio`
│   ├── sql/                  # Migrações versionadas pelo Flyway (V1–V7)
│   └── flyway.conf           # Configuração do Flyway
├── ai/
│   ├── models/               # Modelo treinado (.joblib)
│   ├── training/             # Treinamento e avaliação do classificador de surto
│   └── predictions/          # Métricas, previsões e gráficos
├── arquivos/                 # Datasets CSV/Parquet tratados
├── docs/                     # Documentação do projeto
├── docker-compose.yml        # Containers do PostgreSQL, Flyway e Frontend Angular
├── .env-modelo               # Modelo de variáveis de ambiente
└── requirements.txt          # Dependências Python
```

## Pré-requisitos

Antes de começar, certifique-se de ter instalado:

- [Git](https://git-scm.com/)
- [Python 3.10+](https://www.python.org/)
- [Docker](https://www.docker.com/) e Docker Compose
- **[WSL 2](https://learn.microsoft.com/pt-br/windows/wsl/install)** *(obrigatório apenas no Windows para rodar o Docker Desktop)*

## Como baixar e configurar

### 1. Clonar o repositório

```bash
git clone https://github.com/leandrofelix20k/projeto-ciencia-de-dados.git
cd projeto-ciencia-de-dados
```

### 2. Configurar o ambiente Python

Crie e ative um ambiente virtual e instale as dependências:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configurar as variáveis de ambiente

Copie o arquivo `.env-modelo` para `.env` e ajuste os valores se necessário:

**Windows (PowerShell):**
```powershell
Copy-Item .env-modelo .env
```

**Linux / macOS:**
```bash
cp .env-modelo .env
```

> Nunca versione o arquivo `.env` no Git.

### 4. Subir os containers (PostgreSQL + Flyway + Angular)

```bash
docker compose up -d --build
```

Esse comando:
1. Inicia o **PostgreSQL** e cria os schemas `core` e `dominio` (`database/init/`).
2. Executa o **Flyway** aplicando as migrações `V1`–`V7` (`database/sql/`).
3. Sobe o **Frontend Angular** em `http://localhost:4200`.

> Na primeira vez em um dispositivo novo, instale os pacotes do Angular dentro do container:
> ```bash
> docker exec frontend_etl npm install --no-audit --no-fund
> docker restart frontend_etl
> ```

### 5. Executar o Pipeline ETL

Com o `.venv` ativo e o PostgreSQL rodando, execute os extratores e o consolidador na raiz do projeto:

```powershell
python -m backend.etl.extractors.extrator_populacao
python -m backend.etl.extractors.extrator_indicadores_socioeconomicos
python -m backend.etl.extractors.extrator_dengue
python -m backend.etl.extractors.extrator_clima
python -m backend.etl.transformers.gerar_dataset_modelo
```

### 6. Treinar o Modelo e Subir a API (FastAPI)

```powershell
python -m ai.training.treinar_classificador_surto
uvicorn backend.api.main:app --reload --port 8000
```

## Acessando a Aplicação

- **Frontend Angular:** http://localhost:4200
- **Documentação interativa da API (Swagger):** http://localhost:8000/docs

## Versionamento do Banco (Flyway)

Adicione novas migrações na pasta `database/sql/` seguindo o padrão:

```text
V8__descricao_da_migracao.sql
```

Para aplicar novas migrações com o banco já em execução:

```bash
docker compose run --rm flyway
```

## Conexão ao Banco de Dados

Com o container do PostgreSQL em execução (`docker compose up -d`), conecte-se utilizando qualquer cliente PostgreSQL (DBeaver, pgAdmin, DataGrip, `psql`, etc.) com os valores configurados no seu `.env`:

- **Host:** `localhost` *(fora do Docker, use `localhost` em vez de `db`)*
- **Porta:** `5432` *(ou o valor de `POSTGRES_PORT`)*
- **Banco de dados:** `db_etl` *(ou o valor de `POSTGRES_DB`)*
- **Usuário:** `user_pg` *(ou o valor de `POSTGRES_USER`)*
- **Senha:** `pass_pg` *(ou o valor de `POSTGRES_PASSWORD`)*

As tabelas do projeto ficam organizadas nos schemas **`core`** (`tb_capital`) e **`dominio`** (`tb_dengue_semanal`, `tb_clima_mensal`, `tb_populacao_anual`, `tb_indicadores_socioeconomicos`, `tb_dataset_modelo`).
