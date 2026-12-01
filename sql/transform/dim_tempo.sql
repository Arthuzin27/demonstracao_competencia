UPDATE dw.dim_tempo
SET mes_ano = ano * 100 + mes,
    eh_feriado = TO_CHAR(data_completa, 'MM-DD') IN ('01-01', '07-04', '11-11', '12-25')
WHERE mes_ano IS NULL OR eh_feriado IS NULL;

INSERT INTO dw.dim_tempo (
    sk_tempo, data_completa, ano, semestre, trimestre, mes, mes_ano, nome_mes,
    dia, dia_semana, fim_de_semana, eh_feriado
)
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INT,
    d,
    EXTRACT(YEAR FROM d)::INT,
    CASE WHEN EXTRACT(MONTH FROM d) <= 6 THEN 1 ELSE 2 END,
    EXTRACT(QUARTER FROM d)::INT,
    EXTRACT(MONTH FROM d)::INT,
    TO_CHAR(d, 'YYYYMM')::INT,
    (ARRAY['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho',
           'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'])[EXTRACT(MONTH FROM d)::INT],
    EXTRACT(DAY FROM d)::INT,
    (ARRAY['Domingo', 'Segunda-feira', 'Terça-feira', 'Quarta-feira',
           'Quinta-feira', 'Sexta-feira', 'Sábado'])[EXTRACT(DOW FROM d)::INT + 1],
    EXTRACT(DOW FROM d) IN (0, 6),
    TO_CHAR(d, 'MM-DD') IN ('01-01', '07-04', '11-11', '12-25')
FROM (SELECT DISTINCT order_date::DATE AS d FROM stage.stg_sales_order_header) datas
ON CONFLICT (sk_tempo) DO NOTHING
