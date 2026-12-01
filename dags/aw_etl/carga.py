import csv
import logging
import os
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal

from psycopg2.extras import execute_values

from aw_etl.conexoes import conectar_dw, conectar_oltp

log = logging.getLogger(__name__)

_RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SQL_DIR = os.getenv("AW_SQL_DIR", os.path.join(_RAIZ, "sql"))
RESULTADOS_DIR = os.getenv("AW_RESULTADOS_DIR", os.path.join(_RAIZ, "resultados"))

PROCESSO_FATO = "fato_vendas"
WATERMARK_INICIAL = datetime(1900, 1, 1)


@contextmanager
def _dw():
    conn = conectar_dw()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


@contextmanager
def _oltp():
    conn = conectar_oltp()
    try:
        yield conn
    finally:
        conn.close()


def _ler_sql(caminho_relativo):
    with open(os.path.join(SQL_DIR, caminho_relativo), encoding="utf-8") as arquivo:
        return arquivo.read().strip().rstrip(";")


def executar_arquivo_sql(caminho_relativo):
    sql = _ler_sql(caminho_relativo)
    with _dw() as dw, dw.cursor() as cur:
        cur.execute(sql)
        linhas = cur.rowcount
    log.info("Script %s executado.", caminho_relativo)
    return linhas


DDL_SCHEMA_STAGE = "ddl/stage/00_schema_stage.sql"
DDL_STAGE = {
    "stg_product": "ddl/stage/stg_product.sql",
    "stg_product_subcategory": "ddl/stage/stg_product_subcategory.sql",
    "stg_product_category": "ddl/stage/stg_product_category.sql",
    "stg_product_cost_history": "ddl/stage/stg_product_cost_history.sql",
    "stg_customer": "ddl/stage/stg_customer.sql",
    "stg_person": "ddl/stage/stg_person.sql",
    "stg_store": "ddl/stage/stg_store.sql",
    "stg_sales_territory": "ddl/stage/stg_sales_territory.sql",
    "stg_sales_person": "ddl/stage/stg_sales_person.sql",
    "stg_employee": "ddl/stage/stg_employee.sql",
    "stg_sales_order_header": "ddl/stage/stg_sales_order_header.sql",
    "stg_sales_order_detail": "ddl/stage/stg_sales_order_detail.sql",
    "controle_carga": "ddl/stage/controle_carga.sql",
}

DDL_SCHEMAS_DW = "ddl/dw/00_schemas_dw.sql"
DDL_DIMENSOES = {
    "d_tempo": "ddl/dw/dw_d_tempo.sql",
    "d_produto": "ddl/dw/dw_d_produto.sql",
    "d_cliente": "ddl/dw/dw_d_cliente.sql",
    "d_territorio": "ddl/dw/dw_d_territorio.sql",
    "d_vendedor": "ddl/dw/dw_d_vendedor.sql",
    "d_canal": "ddl/dw/dw_d_canal.sql",
}
DDL_FATOS = {
    "f_vendas": "ddl/dw/dw_f_vendas.sql",
}

DDL_COMPLETO = (
    [DDL_SCHEMA_STAGE, *DDL_STAGE.values(), DDL_SCHEMAS_DW, *DDL_DIMENSOES.values(), *DDL_FATOS.values()]
)


def criar_estrutura():
    for arquivo in DDL_COMPLETO:
        executar_arquivo_sql(arquivo)


def _extrair_para_stage(oltp, dw, consulta, tabela_stage, params=()):
    cur_origem = oltp.cursor()
    cur_origem.execute(consulta, params)
    colunas = ", ".join(c[0] for c in cur_origem.description)

    total = 0
    with dw.cursor() as cur:
        cur.execute(f"TRUNCATE TABLE {tabela_stage}")
        while True:
            linhas = cur_origem.fetchmany(5000)
            if not linhas:
                break
            execute_values(cur, f"INSERT INTO {tabela_stage} ({colunas}) VALUES %s", [tuple(l) for l in linhas])
            total += len(linhas)
    cur_origem.close()
    return total


STAGE_TABELAS = {
    "stg_product": """
        SELECT ProductID AS product_id, Name AS name, ProductNumber AS product_number,
               Color AS color, StandardCost AS standard_cost,
               ProductSubcategoryID AS product_subcategory_id, ModifiedDate AS modified_date
        FROM Production.Product
    """,
    "stg_product_subcategory": """
        SELECT ProductSubcategoryID AS product_subcategory_id, ProductCategoryID AS product_category_id,
               Name AS name, ModifiedDate AS modified_date
        FROM Production.ProductSubcategory
    """,
    "stg_product_category": """
        SELECT ProductCategoryID AS product_category_id, Name AS name, ModifiedDate AS modified_date
        FROM Production.ProductCategory
    """,
    "stg_product_cost_history": """
        SELECT ProductID AS product_id, StartDate AS start_date, EndDate AS end_date,
               StandardCost AS standard_cost, ModifiedDate AS modified_date
        FROM Production.ProductCostHistory
    """,
    "stg_customer": """
        SELECT CustomerID AS customer_id, PersonID AS person_id, StoreID AS store_id,
               TerritoryID AS territory_id, ModifiedDate AS modified_date
        FROM Sales.Customer
    """,
    "stg_person": """
        SELECT BusinessEntityID AS business_entity_id, PersonType AS person_type,
               FirstName AS first_name, LastName AS last_name, ModifiedDate AS modified_date
        FROM Person.Person
    """,
    "stg_store": """
        SELECT BusinessEntityID AS business_entity_id, Name AS name,
               SalesPersonID AS sales_person_id, ModifiedDate AS modified_date
        FROM Sales.Store
    """,
    "stg_sales_territory": """
        SELECT TerritoryID AS territory_id, Name AS name, CountryRegionCode AS country_region_code,
               [Group] AS group_name, ModifiedDate AS modified_date
        FROM Sales.SalesTerritory
    """,
    "stg_sales_person": """
        SELECT BusinessEntityID AS business_entity_id, TerritoryID AS territory_id,
               ModifiedDate AS modified_date
        FROM Sales.SalesPerson
    """,
    "stg_employee": """
        SELECT BusinessEntityID AS business_entity_id, JobTitle AS job_title,
               ModifiedDate AS modified_date
        FROM HumanResources.Employee
    """,
}


def extrair_tabela_stage(nome):
    with _oltp() as oltp, _dw() as dw:
        linhas = _extrair_para_stage(oltp, dw, STAGE_TABELAS[nome], f"stage.{nome}")
    log.info("stage.%s: %s linhas extraídas do OLTP.", nome, linhas)
    return linhas


CONSULTA_STG_SALES_ORDER_HEADER = """
    SELECT soh.SalesOrderID AS sales_order_id, soh.OrderDate AS order_date,
           soh.CustomerID AS customer_id, soh.TerritoryID AS territory_id,
           soh.SalesPersonID AS sales_person_id, soh.OnlineOrderFlag AS online_order_flag,
           soh.SubTotal AS sub_total, soh.Freight AS freight,
           CAST(soh.ModifiedDate AS DATETIME2(3)) AS modified_date
    FROM Sales.SalesOrderHeader soh
    WHERE CAST(soh.ModifiedDate AS DATETIME2(3)) > ?
       OR EXISTS (SELECT 1 FROM Sales.SalesOrderDetail sod
                  WHERE sod.SalesOrderID = soh.SalesOrderID
                    AND CAST(sod.ModifiedDate AS DATETIME2(3)) > ?)
"""

CONSULTA_STG_SALES_ORDER_DETAIL = """
    SELECT sod.SalesOrderID AS sales_order_id, sod.SalesOrderDetailID AS sales_order_detail_id,
           sod.ProductID AS product_id, sod.OrderQty AS order_qty, sod.UnitPrice AS unit_price,
           sod.UnitPriceDiscount AS unit_price_discount, sod.LineTotal AS line_total,
           CAST(sod.ModifiedDate AS DATETIME2(3)) AS modified_date
    FROM Sales.SalesOrderDetail sod
    INNER JOIN Sales.SalesOrderHeader soh ON soh.SalesOrderID = sod.SalesOrderID
    WHERE CAST(soh.ModifiedDate AS DATETIME2(3)) > ?
       OR CAST(sod.ModifiedDate AS DATETIME2(3)) > ?
"""


def obter_watermark(dw):
    with dw.cursor() as cur:
        cur.execute(
            "SELECT ultima_data_modificacao FROM stage.controle_carga WHERE processo = %s",
            (PROCESSO_FATO,),
        )
        linha = cur.fetchone()
    return linha[0] if linha else WATERMARK_INICIAL


def extrair_vendas_incremental():
    with _oltp() as oltp, _dw() as dw:
        watermark = obter_watermark(dw)
        log.info("Extraindo pedidos modificados após %s", watermark)
        pedidos = _extrair_para_stage(oltp, dw, CONSULTA_STG_SALES_ORDER_HEADER,
                                      "stage.stg_sales_order_header", (watermark, watermark))
        linhas = _extrair_para_stage(oltp, dw, CONSULTA_STG_SALES_ORDER_DETAIL,
                                     "stage.stg_sales_order_detail", (watermark, watermark))
        with dw.cursor() as cur:
            cur.execute("""
                SELECT MAX(GREATEST(h.modified_date, d.modified_date))
                FROM stage.stg_sales_order_detail d
                INNER JOIN stage.stg_sales_order_header h ON h.sales_order_id = d.sales_order_id
            """)
            nova_watermark = cur.fetchone()[0] or watermark

    log.info("%s pedidos / %s itens novos ou alterados. Nova marca d'água: %s",
             pedidos, linhas, nova_watermark)
    return {
        "pedidos": pedidos,
        "linhas": linhas,
        "watermark_anterior": watermark.isoformat(),
        "nova_watermark": nova_watermark.isoformat(),
    }


DIMENSOES = {
    "produto": {
        "tabela": "dim_produto",
        "bk": "bk_produto_id",
        "atributos": ["nome_produto", "codigo_produto", "cor", "nome_subcategoria", "nome_categoria"],
    },
    "cliente": {
        "tabela": "dim_cliente",
        "bk": "bk_cliente_id",
        "atributos": ["nome_cliente", "tipo_cliente"],
    },
    "territorio": {
        "tabela": "dim_territorio",
        "bk": "bk_territorio_id",
        "atributos": ["nome_regiao", "codigo_pais", "grupo_continente"],
    },
    "vendedor": {
        "tabela": "dim_vendedor",
        "bk": "bk_vendedor_id",
        "atributos": ["nome_vendedor", "cargo"],
    },
}


def carregar_dimensao(nome):
    cfg = DIMENSOES[nome]
    tabela, bk, atributos = cfg["tabela"], cfg["bk"], cfg["atributos"]
    origem = _ler_sql(os.path.join("transform", f"dim_{nome}.sql"))
    cols_stage = ", ".join(f"s.{a}" for a in atributos)
    cols_dw = ", ".join(f"d.{a}" for a in atributos)

    with _dw() as dw, dw.cursor() as cur:
        cur.execute(f"""
            WITH s AS ({origem})
            UPDATE dw.{tabela} d
            SET {", ".join(f"{a} = s.{a}" for a in atributos)}
            FROM s
            WHERE d.{bk} = s.{bk}
              AND ({cols_dw}) IS DISTINCT FROM ({cols_stage})
        """)
        atualizadas = cur.rowcount
        cur.execute(f"""
            WITH s AS ({origem})
            INSERT INTO dw.{tabela} ({bk}, {", ".join(atributos)})
            SELECT s.{bk}, {cols_stage}
            FROM s
            WHERE NOT EXISTS (SELECT 1 FROM dw.{tabela} d WHERE d.{bk} = s.{bk})
        """)
        inseridas = cur.rowcount

    log.info("dim %s: %s novas, %s alteradas.", nome, inseridas, atualizadas)
    return {"novas": inseridas, "alteradas": atualizadas}


def carregar_dim_tempo():
    novas = executar_arquivo_sql(os.path.join("transform", "dim_tempo.sql"))
    log.info("dim_tempo: %s datas novas.", novas)
    return novas


def carregar_fato_vendas():
    linhas = executar_arquivo_sql(os.path.join("transform", "fato_vendas.sql"))
    log.info("fato_vendas: %s linhas inseridas/atualizadas.", linhas)
    return linhas


def atualizar_watermark(nova_watermark, linhas):
    with _dw() as dw, dw.cursor() as cur:
        cur.execute("""
            INSERT INTO stage.controle_carga (processo, ultima_data_modificacao, ultima_execucao, linhas_processadas)
            VALUES (%s, %s, NOW(), %s)
            ON CONFLICT (processo) DO UPDATE SET
                ultima_data_modificacao = EXCLUDED.ultima_data_modificacao,
                ultima_execucao = EXCLUDED.ultima_execucao,
                linhas_processadas = EXCLUDED.linhas_processadas
        """, (PROCESSO_FATO, datetime.fromisoformat(nova_watermark), linhas))
    log.info("Marca d'água atualizada para %s.", nova_watermark)


def validar_qualidade():
    with _dw() as dw:
        watermark = obter_watermark(dw)

    with _oltp() as oltp:
        cur = oltp.cursor()
        cur.execute("""
            SELECT sod.SalesOrderID, sod.SalesOrderDetailID
            FROM Sales.SalesOrderHeader soh
            INNER JOIN Sales.SalesOrderDetail sod ON soh.SalesOrderID = sod.SalesOrderID
            WHERE CAST(soh.ModifiedDate AS DATETIME2(3)) > ?
               OR CAST(sod.ModifiedDate AS DATETIME2(3)) > ?
        """, (watermark, watermark))
        pendentes = cur.fetchall()
        cur.execute("""
            SELECT COUNT(*), COALESCE(SUM(sod.LineTotal), 0)
            FROM Sales.SalesOrderHeader soh
            INNER JOIN Sales.SalesOrderDetail sod ON soh.SalesOrderID = sod.SalesOrderID
            WHERE CAST(soh.ModifiedDate AS DATETIME2(3)) <= ?
              AND CAST(sod.ModifiedDate AS DATETIME2(3)) <= ?
        """, (watermark, watermark))
        linhas_oltp, receita_oltp = cur.fetchone()

    with _dw() as dw, dw.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*), COALESCE(SUM(f.valor_receita_liquida), 0)
            FROM dw.fato_vendas f
            WHERE NOT EXISTS (
                SELECT 1 FROM unnest(%s::int[], %s::int[]) AS p(pedido, item)
                WHERE p.pedido = f.bk_pedidoid AND p.item = f.bk_itemid
            )
        """, ([p[0] for p in pendentes], [p[1] for p in pendentes]))
        linhas_dw, receita_dw = cur.fetchone()
        cur.execute("""
            SELECT
                COUNT(*) FILTER (WHERE sk_produto = -1),
                COUNT(*) FILTER (WHERE sk_cliente = -1),
                COUNT(*) FILTER (WHERE sk_territorio = -1),
                COUNT(*) FILTER (WHERE sk_vendedor = -1)
            FROM dw.fato_vendas
        """)
        sem_produto, sem_cliente, sem_territorio, sem_vendedor = cur.fetchone()

    log.info("Itens: OLTP=%s DW=%s | Receita: OLTP=%.2f DW=%.2f", linhas_oltp, linhas_dw, receita_oltp, receita_dw)
    if pendentes:
        log.info("%s item(ns) alterado(s) após a marca d'água %s: ficam para a próxima carga.",
                 len(pendentes), watermark)
    log.info("Membro 'Não informado' na fato: produto=%s cliente=%s território=%s vendedor=%s (vendas online)",
             sem_produto, sem_cliente, sem_territorio, sem_vendedor)

    if linhas_oltp != linhas_dw:
        raise ValueError(f"Quantidade de itens divergente: OLTP={linhas_oltp}, DW={linhas_dw}")
    if abs(Decimal(receita_oltp) - Decimal(receita_dw)) > Decimal("0.01") * max(linhas_dw, 1):
        raise ValueError(f"Receita divergente: OLTP={receita_oltp}, DW={receita_dw}")
    if sem_produto or sem_cliente:
        raise ValueError("Existem vendas sem produto/cliente correspondente nas dimensões.")
    return {"linhas": linhas_dw, "receita": float(receita_dw), "pendentes": len(pendentes)}


def _formatar_csv(valor):
    if isinstance(valor, (Decimal, float)):
        return str(valor).replace(".", ",")
    return valor


def publicar_kpis():
    executar_arquivo_sql(os.path.join("kpis", "kpis.sql"))
    os.makedirs(RESULTADOS_DIR, exist_ok=True)

    resumo = {}
    with _dw() as dw, dw.cursor() as cur:
        cur.execute("""
            SELECT table_name FROM information_schema.views
            WHERE table_schema = 'kpi' ORDER BY table_name
        """)
        views = [linha[0] for linha in cur.fetchall()]
        for view in views:
            cur.execute(f"SELECT * FROM kpi.{view}")
            colunas = [c[0] for c in cur.description]
            linhas = cur.fetchall()
            caminho = os.path.join(RESULTADOS_DIR, f"{view.removeprefix('vw_')}.csv")
            with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
                escritor = csv.writer(arquivo, delimiter=";")
                escritor.writerow(colunas)
                escritor.writerows([[_formatar_csv(v) for v in linha] for linha in linhas])
            resumo[view] = len(linhas)
            log.info("%s: %s linhas -> %s", view, len(linhas), caminho)
    return resumo
