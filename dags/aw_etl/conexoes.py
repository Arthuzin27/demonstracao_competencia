import os

import psycopg2
import pyodbc

CONN_OLTP = "mssql_oltp"
CONN_DW = "postgres_dw"


def _conexao_airflow(conn_id):
    try:
        from airflow.hooks.base import BaseHook
    except ImportError:
        return None
    try:
        return BaseHook.get_connection(conn_id)
    except Exception:
        return None


def conectar_dw():
    conn = _conexao_airflow(CONN_DW)
    if conn:
        return psycopg2.connect(
            host=conn.host, port=conn.port or 5432, dbname=conn.schema,
            user=conn.login, password=conn.password,
        )
    return psycopg2.connect(
        host=os.getenv("DW_HOST", "localhost"), port=os.getenv("DW_PORT", "5432"),
        dbname=os.getenv("DW_DATABASE"), user=os.getenv("DW_USER"), password=os.getenv("DW_PASSWORD"),
    )


def conectar_oltp():
    conn = _conexao_airflow(CONN_OLTP)
    if conn:
        driver = conn.extra_dejson.get("driver", "ODBC Driver 18 for SQL Server")
        servidor = f"{conn.host},{conn.port or 1433}"
        banco, usuario, senha = conn.schema, conn.login, conn.password
    else:
        driver = os.getenv("OLTP_DRIVER", "ODBC Driver 18 for SQL Server")
        servidor = os.getenv("OLTP_SERVER", "localhost")
        banco, usuario, senha = os.getenv("OLTP_DATABASE"), os.getenv("OLTP_USER"), os.getenv("OLTP_PASSWORD")

    conn_str = (
        f"DRIVER={{{driver.strip('{}')}}};"
        f"SERVER={servidor};"
        f"DATABASE={banco};"
        f"UID={usuario};"
        f"PWD={senha};"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)
