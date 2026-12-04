# Projeto Ciência de Dados (ETL)

Projeto desenvolvido para a disciplina de Ciência de Dados, com foco na coleta, processamento e análise de dados públicos, utilizando um pipeline ETL, PostgreSQL e técnicas de Machine Learning para explorar dados e desenvolver um modelo preditivo.

## Integrantes

- **José Kauã de Lima Souza** 
- **Leandro Felix de Almeida Silva**
- **Davi Barbosa Gibson** 

## Estrutura do Projeto

```text
projeto-ciencia-de-dados/
├── backend/
│   └── etl/
│       ├── extractors/       # Extração de dados
│       ├── transformers/     # Transformação e limpeza
│       └── loaders/          # Carga no banco de dados
├── frontend/                 # Interface do usuário
├── database/
│   ├── init/                 # Script inicial do banco (criação do schema `dominio`)
│   ├── sql/                  # Migrações versionadas pelo Flyway
│   └── flyway.conf           # Configuração do Flyway
├── ai/
│   ├── models/               # Modelos de Machine Learning salvos
│   ├── training/             # Scripts de treinamento
│   └── predictions/          # Geração de previsões
├── docs/                     # Documentação do projeto
├── docker-compose.yml        # Containers do PostgreSQL e Flyway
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

### 4. Subir o banco de dados (PostgreSQL + Flyway)

```bash
docker compose up -d
```

Esse comando:
1. Inicia o **PostgreSQL** e executa os scripts em `database/init/` (criando o schema `dominio`).
2. Executa o **Flyway** para aplicar as migrações pendentes em `database/sql/`.

## Versionamento do Banco (Flyway)

Adicione novas migrações na pasta `database/sql/` seguindo o padrão:

```text
V1__descricao_da_migracao.sql
V2__outra_alteracao.sql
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

O schema inicial do projeto estará disponível em `dominio`.
