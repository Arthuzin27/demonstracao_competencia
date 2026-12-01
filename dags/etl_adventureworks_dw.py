from datetime import datetime, timedelta

from airflow.decorators import dag, task
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.utils.task_group import TaskGroup
from airflow.utils.trigger_rule import TriggerRule

from aw_etl import carga
from aw_etl.conexoes import CONN_DW


@dag(
    dag_id="etl_adventureworks_dw",
    description="ETL incremental AdventureWorks -> Stage -> DW Star Schema no PostgreSQL",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    template_searchpath=[carga.SQL_DIR],
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2)},
    tags=["adventureworks", "stage", "dw", "etl"],
)
def etl_adventureworks_dw():

    @task
    def extrair_tabela_stage(nome: str):
        return carga.extrair_tabela_stage(nome)

    @task
    def extrair_vendas_incremental():
        return carga.extrair_vendas_incremental()

    @task
    def carregar_dimensao(nome: str):
        return carga.carregar_dimensao(nome)

    @task.short_circuit(ignore_downstream_trigger_rules=False)
    def verificar_novos_dados(extracao: dict):
        return extracao["linhas"] > 0

    @task
    def atualizar_watermark(extracao: dict):
        carga.atualizar_watermark(extracao["nova_watermark"], extracao["linhas"])

    @task(trigger_rule=TriggerRule.NONE_FAILED)
    def validar_qualidade():
        return carga.validar_qualidade()

    @task
    def publicar_kpis():
        return carga.publicar_kpis()

    estrutura = SQLExecuteQueryOperator(
        task_id="criar_estrutura_dw",
        conn_id=CONN_DW,
        sql=carga.DDL_COMPLETO,
    )

    with TaskGroup("stage") as stage:
        for nome in carga.STAGE_TABELAS:
            extrair_tabela_stage.override(task_id=f"extrair_{nome}")(nome)
        extracao = extrair_vendas_incremental()

    with TaskGroup("dimensoes") as dimensoes:
        for nome in carga.DIMENSOES:
            carregar_dimensao.override(task_id=f"carregar_dim_{nome}")(nome)

    tem_dados = verificar_novos_dados(extracao)

    dim_tempo = SQLExecuteQueryOperator(
        task_id="carregar_dim_tempo",
        conn_id=CONN_DW,
        sql="transform/dim_tempo.sql",
    )
    fato = SQLExecuteQueryOperator(
        task_id="carregar_fato_vendas",
        conn_id=CONN_DW,
        sql="transform/fato_vendas.sql",
    )

    estrutura >> stage >> dimensoes
    tem_dados >> dim_tempo
    [dimensoes, dim_tempo] >> fato
    fato >> atualizar_watermark(extracao) >> validar_qualidade() >> publicar_kpis()


etl_adventureworks_dw()
