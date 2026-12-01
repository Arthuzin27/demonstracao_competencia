CREATE TABLE IF NOT EXISTS dw.dim_tempo (
    sk_tempo INT PRIMARY KEY,
    data_completa DATE NOT NULL,
    ano INT NOT NULL,
    semestre INT NOT NULL,
    trimestre INT NOT NULL,
    mes INT NOT NULL,
    mes_ano INT,
    nome_mes VARCHAR(20) NOT NULL,
    dia INT NOT NULL,
    dia_semana VARCHAR(20) NOT NULL,
    fim_de_semana BOOLEAN NOT NULL,
    eh_feriado BOOLEAN
);

ALTER TABLE dw.dim_tempo ADD COLUMN IF NOT EXISTS mes_ano INT;
ALTER TABLE dw.dim_tempo ADD COLUMN IF NOT EXISTS eh_feriado BOOLEAN;
