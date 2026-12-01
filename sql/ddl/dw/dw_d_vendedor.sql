CREATE TABLE IF NOT EXISTS dw.dim_vendedor (
    sk_vendedor SERIAL PRIMARY KEY,
    bk_vendedor_id INT NOT NULL UNIQUE,
    nome_vendedor VARCHAR(150) NOT NULL,
    cargo VARCHAR(100)
);

INSERT INTO dw.dim_vendedor (sk_vendedor, bk_vendedor_id, nome_vendedor, cargo)
VALUES (-1, -1, 'Sem vendedor (venda online)', 'N/A')
ON CONFLICT DO NOTHING;
