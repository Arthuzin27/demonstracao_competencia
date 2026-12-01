CREATE TABLE IF NOT EXISTS dw.dim_cliente (
    sk_cliente SERIAL PRIMARY KEY,
    bk_cliente_id INT NOT NULL UNIQUE,
    nome_cliente VARCHAR(150) NOT NULL,
    tipo_cliente VARCHAR(20)
);

INSERT INTO dw.dim_cliente (sk_cliente, bk_cliente_id, nome_cliente, tipo_cliente)
VALUES (-1, -1, 'Não informado', 'N/A')
ON CONFLICT DO NOTHING;
