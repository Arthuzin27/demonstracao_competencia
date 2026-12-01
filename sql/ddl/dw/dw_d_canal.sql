CREATE TABLE IF NOT EXISTS dw.dim_canal (
    sk_canal INT PRIMARY KEY,
    nome_canal VARCHAR(20) NOT NULL
);

INSERT INTO dw.dim_canal (sk_canal, nome_canal)
VALUES (1, 'Online'), (2, 'Revenda')
ON CONFLICT DO NOTHING;
