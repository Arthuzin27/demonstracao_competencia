CREATE TABLE IF NOT EXISTS dw.fato_vendas (
    sk_tempo INT NOT NULL REFERENCES dw.dim_tempo(sk_tempo),
    sk_produto INT NOT NULL REFERENCES dw.dim_produto(sk_produto),
    sk_cliente INT NOT NULL REFERENCES dw.dim_cliente(sk_cliente),
    sk_territorio INT NOT NULL REFERENCES dw.dim_territorio(sk_territorio),
    sk_vendedor INT NOT NULL REFERENCES dw.dim_vendedor(sk_vendedor),
    sk_canal INT NOT NULL REFERENCES dw.dim_canal(sk_canal),

    bk_pedidoid INT NOT NULL,
    bk_itemid INT NOT NULL,
    data_modificacao TIMESTAMP NOT NULL,

    quantidade INT NOT NULL,
    preco_unitario NUMERIC(14,4) NOT NULL,
    percentual_desconto NUMERIC(6,4) NOT NULL,
    valor_receita_bruta NUMERIC(14,2) NOT NULL,
    valor_desconto NUMERIC(14,2) NOT NULL,
    valor_receita_liquida NUMERIC(14,2) NOT NULL,
    valor_custo NUMERIC(14,2) NOT NULL,
    valor_frete_rateado NUMERIC(14,2) NOT NULL,

    PRIMARY KEY (bk_pedidoid, bk_itemid)
);

CREATE INDEX IF NOT EXISTS ix_fato_vendas_tempo ON dw.fato_vendas (sk_tempo);
CREATE INDEX IF NOT EXISTS ix_fato_vendas_produto ON dw.fato_vendas (sk_produto);
CREATE INDEX IF NOT EXISTS ix_fato_vendas_cliente ON dw.fato_vendas (sk_cliente);
CREATE INDEX IF NOT EXISTS ix_fato_vendas_territorio ON dw.fato_vendas (sk_territorio);
