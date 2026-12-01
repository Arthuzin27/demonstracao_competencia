CREATE TABLE IF NOT EXISTS stage.controle_carga (
    processo VARCHAR(50) PRIMARY KEY,
    ultima_data_modificacao TIMESTAMP NOT NULL,
    ultima_execucao TIMESTAMP NOT NULL,
    linhas_processadas INT NOT NULL
);
