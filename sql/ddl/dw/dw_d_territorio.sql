CREATE TABLE IF NOT EXISTS dw.dim_territorio (
    sk_territorio SERIAL PRIMARY KEY,
    bk_territorio_id INT NOT NULL UNIQUE,
    nome_regiao VARCHAR(100),
    codigo_pais VARCHAR(10),
    grupo_continente VARCHAR(100)
);

INSERT INTO dw.dim_territorio (sk_territorio, bk_territorio_id, nome_regiao, codigo_pais, grupo_continente)
VALUES (-1, -1, 'Não informado', 'N/A', 'Não informado')
ON CONFLICT DO NOTHING;
