from datetime import datetime

from airflow.decorators import dag
from airflow.operators.empty import EmptyOperator
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator

from aw_etl import carga
from aw_etl.conexoes import CONN_DW


@dag(
    dag_id="etl_build_stage",
    description="Cria o schema stage e as tabelas stg_* no PostgreSQL",
    schedule="@once",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    template_searchpath=[carga.SQL_DIR],
    tags=["adventureworks", "stage", "ddl"],
)
def etl_build_stage():

    create_schema_stage = SQLExecuteQueryOperator(
        task_id="create_schema_stage",
        conn_id=CONN_DW,
        sql=carga.DDL_SCHEMA_STAGE,
    )

    tabelas = [
        SQLExecuteQueryOperator(
            task_id=f"create_{nome}",
            conn_id=CONN_DW,
            sql=arquivo,
        )
        for nome, arquivo in carga.DDL_STAGE.items()
    ]

    stage_pronto = EmptyOperator(task_id="stage_pronto")

    create_schema_stage >> tabelas >> stage_pronto


etl_build_stage()
