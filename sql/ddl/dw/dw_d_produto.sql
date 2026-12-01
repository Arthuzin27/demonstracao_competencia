CREATE TABLE IF NOT EXISTS dw.dim_produto (
    sk_produto SERIAL PRIMARY KEY,
    bk_produto_id INT NOT NULL UNIQUE,
    nome_produto VARCHAR(100) NOT NULL,
    codigo_produto VARCHAR(50),
    cor VARCHAR(20),
    nome_subcategoria VARCHAR(100),
    nome_categoria VARCHAR(100)
);

INSERT INTO dw.dim_produto (sk_produto, bk_produto_id, nome_produto, codigo_produto, cor, nome_subcategoria, nome_categoria)
VALUES (-1, -1, 'Não informado', 'N/A', 'N/A', 'Não informado', 'Não informado')
ON CONFLICT DO NOTHING;
