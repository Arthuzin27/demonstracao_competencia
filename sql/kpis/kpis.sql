CREATE OR REPLACE VIEW kpi.vw_kpi01_margem_por_categoria AS
SELECT
    p.nome_categoria,
    SUM(f.valor_receita_liquida) AS receita_total,
    SUM(f.valor_custo) AS custo_total,
    SUM(f.valor_receita_liquida - f.valor_custo) AS margem_bruta,
    ROUND(
        SUM(f.valor_receita_liquida - f.valor_custo)
        / NULLIF(SUM(f.valor_receita_liquida), 0) * 100,
        2
    ) AS margem_percentual
FROM dw.fato_vendas f
INNER JOIN dw.dim_produto p
    ON f.sk_produto = p.sk_produto
GROUP BY p.nome_categoria
ORDER BY margem_bruta DESC;


CREATE OR REPLACE VIEW kpi.vw_kpi02_lucratividade_por_regiao AS
SELECT
    t.nome_regiao,
    t.codigo_pais,
    SUM(f.valor_receita_liquida) AS receita_total,
    SUM(f.valor_custo) AS custo_total,
    SUM(f.valor_receita_liquida - f.valor_custo) AS lucro,
    ROUND(
        SUM(f.valor_receita_liquida - f.valor_custo)
        / NULLIF(SUM(f.valor_receita_liquida), 0) * 100,
        2
    ) AS margem_percentual
FROM dw.fato_vendas f
INNER JOIN dw.dim_territorio t
    ON f.sk_territorio = t.sk_territorio
GROUP BY t.nome_regiao, t.codigo_pais
ORDER BY lucro DESC;


CREATE OR REPLACE VIEW kpi.vw_kpi03_ticket_medio AS
SELECT
    c.nome_canal,
    COUNT(DISTINCT f.bk_pedidoid) AS total_pedidos,
    SUM(f.valor_receita_liquida) AS receita_total,
    ROUND(
        SUM(f.valor_receita_liquida)
        / NULLIF(COUNT(DISTINCT f.bk_pedidoid), 0),
        2
    ) AS receita_media_por_pedido
FROM dw.fato_vendas f
INNER JOIN dw.dim_canal c
    ON f.sk_canal = c.sk_canal
GROUP BY c.nome_canal
ORDER BY receita_media_por_pedido DESC;


CREATE OR REPLACE VIEW kpi.vw_kpi04_clientes_ativos_mes AS
SELECT
    t.ano,
    t.mes,
    t.nome_mes,
    COUNT(DISTINCT f.sk_cliente) AS clientes_ativos
FROM dw.fato_vendas f
INNER JOIN dw.dim_tempo t
    ON f.sk_tempo = t.sk_tempo
GROUP BY t.ano, t.mes, t.nome_mes
ORDER BY t.ano, t.mes;


CREATE OR REPLACE VIEW kpi.vw_kpi05_taxa_recompra AS
WITH pedidos_cliente AS (
    SELECT
        f.sk_cliente,
        COUNT(DISTINCT f.bk_pedidoid) AS quantidade_pedidos
    FROM dw.fato_vendas f
    GROUP BY f.sk_cliente
),
resumo AS (
    SELECT
        COUNT(*) AS total_clientes,
        COUNT(*) FILTER (WHERE quantidade_pedidos > 1) AS clientes_recompra
    FROM pedidos_cliente
)
SELECT
    total_clientes,
    clientes_recompra,
    ROUND(
        clientes_recompra::NUMERIC / NULLIF(total_clientes, 0) * 100,
        2
    ) AS taxa_recompra_percentual
FROM resumo;


CREATE OR REPLACE VIEW kpi.vw_kpi06_concentracao_clientes AS
WITH receita_clientes AS (
    SELECT
        f.sk_cliente,
        c.nome_cliente,
        c.tipo_cliente,
        SUM(f.valor_receita_liquida) AS receita_cliente
    FROM dw.fato_vendas f
    INNER JOIN dw.dim_cliente c
        ON f.sk_cliente = c.sk_cliente
    GROUP BY f.sk_cliente, c.nome_cliente, c.tipo_cliente
),
ranking AS (
    SELECT
        r.*,
        RANK() OVER (ORDER BY r.receita_cliente DESC) AS posicao,
        SUM(r.receita_cliente) OVER () AS receita_total,
        SUM(r.receita_cliente) OVER (
            ORDER BY r.receita_cliente DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS receita_acumulada
    FROM receita_clientes r
)
SELECT
    posicao,
    nome_cliente,
    tipo_cliente,
    receita_cliente,
    ROUND(receita_cliente / NULLIF(receita_total, 0) * 100, 2) AS participacao_receita_percentual,
    ROUND(receita_acumulada / NULLIF(receita_total, 0) * 100, 2) AS participacao_acumulada_percentual
FROM ranking
WHERE posicao <= 20
ORDER BY posicao;


CREATE OR REPLACE VIEW kpi.vw_kpi07_crescimento_mensal AS
WITH receita_mensal AS (
    SELECT
        t.ano,
        t.mes,
        t.nome_mes,
        SUM(f.valor_receita_liquida) AS receita
    FROM dw.fato_vendas f
    INNER JOIN dw.dim_tempo t
        ON f.sk_tempo = t.sk_tempo
    GROUP BY t.ano, t.mes, t.nome_mes
),
com_anterior AS (
    SELECT
        ano,
        mes,
        nome_mes,
        receita,
        LAG(receita) OVER (ORDER BY ano, mes) AS receita_mes_anterior
    FROM receita_mensal
)
SELECT
    ano,
    mes,
    nome_mes,
    receita,
    receita_mes_anterior,
    ROUND(
        (receita - receita_mes_anterior) / NULLIF(receita_mes_anterior, 0) * 100,
        2
    ) AS crescimento_percentual
FROM com_anterior
ORDER BY ano, mes;


CREATE OR REPLACE VIEW kpi.vw_kpi08_crescimento_anual AS
WITH receita_anual AS (
    SELECT
        t.ano,
        COUNT(DISTINCT t.mes) AS meses_com_venda,
        SUM(f.valor_receita_liquida) AS receita
    FROM dw.fato_vendas f
    INNER JOIN dw.dim_tempo t
        ON f.sk_tempo = t.sk_tempo
    GROUP BY t.ano
),
com_anterior AS (
    SELECT
        ano,
        meses_com_venda,
        receita,
        LAG(receita) OVER (ORDER BY ano) AS receita_ano_anterior
    FROM receita_anual
)
SELECT
    ano,
    meses_com_venda,
    receita,
    receita_ano_anterior,
    ROUND(
        (receita - receita_ano_anterior) / NULLIF(receita_ano_anterior, 0) * 100,
        2
    ) AS crescimento_percentual
FROM com_anterior
ORDER BY ano;


CREATE OR REPLACE VIEW kpi.vw_kpi09_margem_por_produto AS
SELECT
    p.codigo_produto,
    p.nome_produto,
    p.nome_categoria,
    SUM(f.quantidade) AS quantidade_vendida,
    SUM(f.valor_receita_liquida) AS receita_total,
    SUM(f.valor_custo) AS custo_total,
    SUM(f.valor_receita_liquida - f.valor_custo) AS margem_bruta,
    ROUND(
        SUM(f.valor_receita_liquida - f.valor_custo)
        / NULLIF(SUM(f.valor_receita_liquida), 0) * 100,
        2
    ) AS margem_percentual
FROM dw.fato_vendas f
INNER JOIN dw.dim_produto p
    ON f.sk_produto = p.sk_produto
GROUP BY p.codigo_produto, p.nome_produto, p.nome_categoria
ORDER BY margem_bruta DESC
LIMIT 20;


CREATE OR REPLACE VIEW kpi.vw_kpi10_frete_sobre_receita AS
SELECT
    t.nome_regiao,
    SUM(f.valor_receita_liquida) AS receita_total,
    SUM(f.valor_frete_rateado) AS frete_total,
    ROUND(
        SUM(f.valor_frete_rateado)
        / NULLIF(SUM(f.valor_receita_liquida), 0) * 100,
        2
    ) AS frete_sobre_receita_percentual
FROM dw.fato_vendas f
INNER JOIN dw.dim_territorio t
    ON f.sk_territorio = t.sk_territorio
GROUP BY t.nome_regiao
ORDER BY frete_sobre_receita_percentual DESC;
