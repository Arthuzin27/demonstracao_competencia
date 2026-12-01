from datetime import datetime

from airflow.decorators import dag
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator

from aw_etl import carga
from aw_etl.conexoes import CONN_DW


@dag(
    dag_id="etl_build_dw",
    description="Cria os schemas dw/kpi, as dimensões e a fato no PostgreSQL",
    schedule="@once",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    template_searchpath=[carga.SQL_DIR],
    tags=["adventureworks", "dw", "ddl"],
)
def etl_build_dw():

    create_schemas_dw = SQLExecuteQueryOperator(
        task_id="create_schemas_dw",
        conn_id=CONN_DW,
        sql=carga.DDL_SCHEMAS_DW,
    )

    dimensoes = [
        SQLExecuteQueryOperator(task_id=f"create_{nome}", conn_id=CONN_DW, sql=arquivo)
        for nome, arquivo in carga.DDL_DIMENSOES.items()
    ]

    fatos = [
        SQLExecuteQueryOperator(task_id=f"create_{nome}", conn_id=CONN_DW, sql=arquivo)
        for nome, arquivo in carga.DDL_FATOS.items()
    ]

    create_schemas_dw >> dimensoes
    for fato in fatos:
        dimensoes >> fato


etl_build_dw()
