INSERT INTO dw.fato_vendas (
    sk_tempo, sk_produto, sk_cliente, sk_territorio, sk_vendedor, sk_canal,
    bk_pedidoid, bk_itemid, data_modificacao,
    quantidade, preco_unitario, percentual_desconto,
    valor_receita_bruta, valor_desconto, valor_receita_liquida,
    valor_custo, valor_frete_rateado
)
SELECT
    TO_CHAR(h.order_date, 'YYYYMMDD')::INT,
    COALESCE(dp.sk_produto, -1),
    COALESCE(dc.sk_cliente, -1),
    COALESCE(dt.sk_territorio, -1),
    COALESCE(dv.sk_vendedor, -1),
    CASE WHEN h.online_order_flag THEN 1 ELSE 2 END,
    d.sales_order_id,
    d.sales_order_detail_id,
    GREATEST(h.modified_date, d.modified_date),
    d.order_qty,
    d.unit_price,
    d.unit_price_discount,
    ROUND(d.unit_price * d.order_qty, 2),
    ROUND(d.unit_price * d.order_qty * d.unit_price_discount, 2),
    ROUND(d.line_total, 2),
    ROUND(COALESCE(custo.standard_cost, p.standard_cost, 0) * d.order_qty, 2),
    ROUND(COALESCE(d.line_total / NULLIF(h.sub_total, 0) * h.freight, 0), 2)
FROM stage.stg_sales_order_detail d
INNER JOIN stage.stg_sales_order_header h ON h.sales_order_id = d.sales_order_id
LEFT JOIN stage.stg_product p ON p.product_id = d.product_id
LEFT JOIN LATERAL (
    SELECT pch.standard_cost
    FROM stage.stg_product_cost_history pch
    WHERE pch.product_id = d.product_id
      AND pch.start_date <= h.order_date
      AND (pch.end_date IS NULL OR pch.end_date >= h.order_date)
    ORDER BY pch.start_date DESC
    LIMIT 1
) custo ON TRUE
LEFT JOIN dw.dim_produto dp    ON dp.bk_produto_id = d.product_id
LEFT JOIN dw.dim_cliente dc    ON dc.bk_cliente_id = h.customer_id
LEFT JOIN dw.dim_territorio dt ON dt.bk_territorio_id = h.territory_id
LEFT JOIN dw.dim_vendedor dv   ON dv.bk_vendedor_id = h.sales_person_id
ON CONFLICT (bk_pedidoid, bk_itemid) DO UPDATE SET
    sk_tempo = EXCLUDED.sk_tempo,
    sk_produto = EXCLUDED.sk_produto,
    sk_cliente = EXCLUDED.sk_cliente,
    sk_territorio = EXCLUDED.sk_territorio,
    sk_vendedor = EXCLUDED.sk_vendedor,
    sk_canal = EXCLUDED.sk_canal,
    data_modificacao = EXCLUDED.data_modificacao,
    quantidade = EXCLUDED.quantidade,
    preco_unitario = EXCLUDED.preco_unitario,
    percentual_desconto = EXCLUDED.percentual_desconto,
    valor_receita_bruta = EXCLUDED.valor_receita_bruta,
    valor_desconto = EXCLUDED.valor_desconto,
    valor_receita_liquida = EXCLUDED.valor_receita_liquida,
    valor_custo = EXCLUDED.valor_custo,
    valor_frete_rateado = EXCLUDED.valor_frete_rateado
