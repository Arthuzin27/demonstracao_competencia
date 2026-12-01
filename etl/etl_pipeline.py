import logging
import os
import sys

from dotenv import load_dotenv

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "dags"))

from aw_etl import carga


def main():
    load_dotenv(os.path.join(RAIZ, ".env"))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    carga.criar_estrutura()

    for nome in carga.STAGE_TABELAS:
        carga.extrair_tabela_stage(nome)
    extracao = carga.extrair_vendas_incremental()

    for nome in carga.DIMENSOES:
        carga.carregar_dimensao(nome)
    if extracao["linhas"] > 0:
        carga.carregar_dim_tempo()
        linhas = carga.carregar_fato_vendas()
        carga.atualizar_watermark(extracao["nova_watermark"], linhas)
    else:
        logging.info("Nenhum registro novo ou modificado encontrado.")

    carga.validar_qualidade()
    carga.publicar_kpis()
    logging.info("ETL incremental concluída com sucesso!")


if __name__ == "__main__":
    main()
