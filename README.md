# Data Warehouse AdventureWorks com Apache Airflow

Data Warehouse no padrão **Star Schema**, construído a partir do banco transacional (OLTP) **AdventureWorks2016** (SQL Server). A carga é feita por um **ETL incremental** orquestrado pelo **Apache Airflow**, o destino é o **PostgreSQL**, e o projeto inclui **10 indicadores** calculados em SQL.

## Arquitetura

```mermaid
flowchart LR
    A[(SQL Server<br/>AdventureWorks2016<br/>OLTP)] -->|Extract<br/>pyodbc, SELECT puro| B[(PostgreSQL<br/>schema stage<br/>dado cru)]
    B -->|Transform + Load<br/>SQL em sql/transform| C[(PostgreSQL<br/>schema dw<br/>Star Schema)]
    C -->|Views SQL| D[(schema kpi<br/>10 indicadores)]
    D -->|CSV| E[resultados/]
    F{{Apache Airflow<br/>DAG etl_adventureworks_dw}} -. orquestra .-> A & B & C & D
```

| Serviço (docker-compose) | Função | Acesso |
|---|---|---|
| `sqlserver_oltp` | Origem: AdventureWorks2016 | `localhost,1433` (`OLTP_USER` / `OLTP_PASSWORD`) |
| `postgres_dw` | Destino: stage + Data Warehouse | `localhost:5432` (`DW_USER` / `DW_PASSWORD`) |
| `airflow_webserver` / `airflow_scheduler` | Orquestração do ETL | http://localhost:8080 (`AIRFLOW_ADMIN_USER` / `AIRFLOW_ADMIN_PASSWORD`) |
| `airflow_metadb` | Metadados do Airflow | interno |

Usuários e senhas ficam só no arquivo `.env` (fora do Git). Veja [Conexões e `.env`](#conexões-com-os-bancos-e-env).

## Estrutura do repositório

```
├── airflow/Dockerfile           # Airflow 2.10 + driver ODBC do SQL Server
├── dags/
│   ├── etl_build_stage.py       # DAG @once: cria o stage (uma task por tabela)
│   ├── etl_build_dw.py          # DAG @once: cria dimensões >> fato
│   ├── etl_adventureworks_dw.py # DAG @daily: ETL incremental
│   └── aw_etl/                  # Código do ETL (conexões, extração, dimensões, fato, KPIs)
├── sql/
│   ├── ddl/stage/*.sql          # Um script por tabela do stage (cópia crua do OLTP) + controle_carga
│   ├── ddl/dw/*.sql             # Um script por dimensão (dw_d_*) e pela fato (dw_f_vendas)
│   ├── transform/               # SQL stage -> estrela (dim_*.sql, fato_vendas.sql)
│   ├── kpis/kpis.sql            # 10 indicadores (views no schema kpi)
│   └── oltp/restore_adventureworks.sql
├── etl/etl_pipeline.py          # Mesmo ETL, executável sem o Airflow
├── resultados/                  # CSVs dos indicadores gerados pela DAG
├── .env.example                 # Modelo das variáveis (vai para o Git)
└── .env                         # Senhas reais (NÃO vai para o Git)
```

## Como executar

1. Crie o `.env` a partir do modelo e troque as senhas:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Coloque o `AdventureWorks2016.bak` na pasta `backup/`.
3. Suba o ambiente (o primeiro build demora alguns minutos):
   ```bash
   docker compose up -d --build
   ```
4. Restaure o AdventureWorks no SQL Server (só na primeira vez). A senha é lida da variável do próprio container, sem aparecer no comando:
   ```bash
   docker exec sqlserver_oltp bash -c '/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -i /scripts/restore_adventureworks.sql'
   ```
5. Acesse http://localhost:8080 (usuário e senha do `.env`) e ative as DAGs `etl_build_stage` e `etl_build_dw` (são `@once`: rodam uma vez sozinhas e criam as tabelas).
6. Ative a DAG `etl_adventureworks_dw` e clique em **Trigger DAG**.
7. Ao final, os indicadores estarão nas views `kpi.*` e em CSV na pasta `resultados/`.

Para recriar tudo do zero (apaga os dados): `docker compose down -v`.

## DAGs

Seguindo a organização dos exemplos de aula, são três DAGs. Tasks que só executam um arquivo SQL usam o `SQLExecuteQueryOperator`; tasks com lógica em Python (leitura do SQL Server, marca d'água, SCD, validação) usam `@task`.

| DAG | Agendamento | Fluxo |
|---|---|---|
| `etl_build_stage` | `@once` | `create_schema_stage` → `create_stg_*` (13 tasks em paralelo) → `stage_pronto` |
| `etl_build_dw` | `@once` | `create_schemas_dw` → `create_d_*` (6 dimensões em paralelo) → `create_f_vendas` |
| `etl_adventureworks_dw` | `@daily` | ETL incremental (tabela abaixo) |

Diferente dos exemplos de aula (`DROP TABLE` + `CREATE TABLE`), os scripts usam `CREATE TABLE IF NOT EXISTS`: como a carga é incremental, recriar as tabelas apagaria o histórico e a marca d'água.

### DAG `etl_adventureworks_dw`

| Task | O que faz |
|---|---|
| `criar_estrutura_dw` | `SQLExecuteQueryOperator`: executa os mesmos scripts de `sql/ddl/` (idempotente: `IF NOT EXISTS`) |
| `stage.extrair_stg_*` | **Extract**, em paralelo: copia cada tabela de cadastro do OLTP, crua, para `stage.stg_*` (carga completa) |
| `stage.extrair_vendas_incremental` | **Extract** incremental: lê a marca d'água em `stage.controle_carga` e copia para `stg_sales_order_header` / `stg_sales_order_detail` só os pedidos com `ModifiedDate` maior que ela |
| `dimensoes.carregar_dim_*` | **Transform + Load**: roda `sql/transform/dim_*.sql` sobre o stage e aplica **SCD tipo 1** (insere novos, atualiza só os alterados) |
| `verificar_novos_dados` | *Short circuit*: se não há dados novos, pula a carga da fato |
| `carregar_dim_tempo` | `SQLExecuteQueryOperator`: cria as datas novas na `dim_tempo` (`sql/transform/dim_tempo.sql`) |
| `carregar_fato_vendas` | `SQLExecuteQueryOperator`, **Transform + Load** (`sql/transform/fato_vendas.sql`): calcula as métricas, busca as chaves substitutas e faz *upsert* (`ON CONFLICT`) |
| `atualizar_watermark` | Grava a nova marca d'água (só depois da carga com sucesso) |
| `validar_qualidade` | Reconcilia quantidade de itens e receita entre OLTP e DW |
| `publicar_kpis` | Recria as views dos indicadores e exporta os CSVs |

### Carga incremental

Estratégia **"incremento controlado por data com update"** (uma das três apresentadas em aula, junto com "por ID" e "por data com rotação"). A "rotação" não foi usada porque o AdventureWorks não tem flag de exclusão nos pedidos.

- **Marca d'água (watermark):** `stage.controle_carga` guarda o maior `ModifiedDate` já carregado. Para cada item, considera-se `GREATEST(SalesOrderHeader.ModifiedDate, SalesOrderDetail.ModifiedDate)`, então uma alteração no cabeçalho do pedido também é detectada.
- **Idempotência:** a fato tem chave primária `(bk_pedidoid, bk_itemid)` e é carregada com `INSERT ... ON CONFLICT DO UPDATE`. Reprocessar o mesmo lote não duplica dados.
- **Dimensões:** são atualizadas apenas as linhas novas ou que mudaram (`IS DISTINCT FROM`). O log mostra quantas foram novas ou alteradas.

**Como demonstrar** (gera o print para o artigo):

```bash
docker exec sqlserver_oltp bash -c '/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -d AdventureWorks2016 -Q "UPDATE Sales.SalesOrderDetail SET OrderQty = OrderQty + 1, ModifiedDate = GETDATE() WHERE SalesOrderDetailID = 1"'
```

Rode a DAG novamente. O log de `extrair_vendas_incremental` deve mostrar **1 item** novo ou alterado. Rodando outra vez sem alterações, a carga da fato fica *skipped*.

## Modelo de dados (Star Schema)

**Grão da fato:** uma linha por item de pedido de venda (`Sales.SalesOrderDetail`).

```mermaid
erDiagram
    dim_tempo ||--o{ fato_vendas : sk_tempo
    dim_produto ||--o{ fato_vendas : sk_produto
    dim_cliente ||--o{ fato_vendas : sk_cliente
    dim_territorio ||--o{ fato_vendas : sk_territorio
    dim_vendedor ||--o{ fato_vendas : sk_vendedor
    dim_canal ||--o{ fato_vendas : sk_canal
    fato_vendas {
        int bk_pedidoid PK
        int bk_itemid PK
        int quantidade
        numeric valor_receita_bruta
        numeric valor_desconto
        numeric valor_receita_liquida
        numeric valor_custo
        numeric valor_frete_rateado
    }
    dim_tempo {
        int sk_tempo PK
        date data_completa
        int ano
        int trimestre
        int mes
    }
    dim_produto {
        int sk_produto PK
        int bk_produto_id
        string nome_produto
        string nome_subcategoria
        string nome_categoria
    }
    dim_cliente {
        int sk_cliente PK
        int bk_cliente_id
        string nome_cliente
        string tipo_cliente
    }
    dim_territorio {
        int sk_territorio PK
        int bk_territorio_id
        string nome_regiao
        string codigo_pais
        string grupo_continente
    }
    dim_vendedor {
        int sk_vendedor PK
        int bk_vendedor_id
        string nome_vendedor
        string cargo
    }
    dim_canal {
        int sk_canal PK
        string nome_canal
    }
```

O stage tem uma tabela `stage.stg_*` para cada tabela de origem abaixo (dado cru); os JOINs são feitos do stage para o DW.

| Tabela OLTP (origem) | Destino no DW |
|---|---|
| `Sales.SalesOrderHeader` + `Sales.SalesOrderDetail` | `fato_vendas` |
| `Production.Product`, `ProductSubcategory`, `ProductCategory` | `dim_produto` (desnormalizada, sem snowflake) |
| `Production.ProductCostHistory` | `valor_custo` (custo vigente na data do pedido) |
| `Sales.Customer`, `Person.Person`, `Sales.Store` | `dim_cliente` |
| `Sales.SalesTerritory` | `dim_territorio` |
| `Sales.SalesPerson`, `HumanResources.Employee`, `Person.Person` | `dim_vendedor` |
| `SalesOrderHeader.OnlineOrderFlag` | `dim_canal` |
| `SalesOrderHeader.OrderDate` | `dim_tempo` |

**Métricas:**

| Métrica | Fórmula |
|---|---|
| `valor_receita_bruta` | `UnitPrice × OrderQty` |
| `valor_desconto` | receita bruta × `UnitPriceDiscount` |
| `valor_receita_liquida` | `LineTotal` (que já é bruta − desconto) |
| `valor_custo` | `StandardCost` vigente × `OrderQty` |
| `valor_frete_rateado` | `Freight × LineTotal / SubTotal` |

**Membro "Não informado" (`sk = -1`):** usado quando a chave de negócio é nula. Por exemplo, vendas online não têm vendedor. Assim a fato nunca tem chave estrangeira nula.

## Indicadores

Os indicadores estão em [`sql/kpis/kpis.sql`](sql/kpis/kpis.sql), como views do schema `kpi`.

| # | View | Indicador |
|---|---|---|
| 1 | `kpi.vw_kpi01_margem_por_categoria` | Margem bruta por categoria |
| 2 | `kpi.vw_kpi02_lucratividade_por_regiao` | Lucro e margem por região |
| 3 | `kpi.vw_kpi03_ticket_medio` | Receita média por pedido, por canal |
| 4 | `kpi.vw_kpi04_clientes_ativos_mes` | Clientes ativos por mês |
| 5 | `kpi.vw_kpi05_taxa_recompra` | % de clientes com mais de um pedido |
| 6 | `kpi.vw_kpi06_concentracao_clientes` | Top 20 clientes e participação acumulada (Pareto) |
| 7 | `kpi.vw_kpi07_crescimento_mensal` | Crescimento da receita mês a mês |
| 8 | `kpi.vw_kpi08_crescimento_anual` | Crescimento da receita ano a ano |
| 9 | `kpi.vw_kpi09_margem_por_produto` | Top 20 produtos por margem |
| 10 | `kpi.vw_kpi10_frete_sobre_receita` | Frete como % da receita, por região |

## Conexões com os bancos e `.env`

| Banco | Driver | Connection no Airflow | Variáveis no `.env` |
|---|---|---|---|
| SQL Server (OLTP) | `pyodbc` + ODBC Driver 18 | `mssql_oltp` | `OLTP_*` |
| PostgreSQL (stage + DW) | `psycopg2` | `postgres_dw` | `DW_*` |

- O `docker-compose.yml` não tem nenhuma senha: o Compose lê o `.env` da raiz e substitui os `${VARIAVEL}`. As Connections do Airflow são criadas pelas variáveis `AIRFLOW_CONN_POSTGRES_DW` e `AIRFLOW_CONN_MSSQL_OLTP`.
- O `.env` está no `.gitignore`. Só o `.env.example` (valores de exemplo) vai para o Git.

## Executar sem o Airflow (opcional)

Usa o mesmo `.env` da raiz (`DW_HOST=localhost`, `OLTP_SERVER=localhost,1433`):

```bash
pip install -r etl/requirements.txt
python etl/etl_pipeline.py
```
