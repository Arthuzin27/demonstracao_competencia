SELECT
    sp.business_entity_id               AS bk_vendedor_id,
    p.first_name || ' ' || p.last_name  AS nome_vendedor,
    e.job_title                         AS cargo
FROM stage.stg_sales_person sp
INNER JOIN stage.stg_employee e ON e.business_entity_id = sp.business_entity_id
INNER JOIN stage.stg_person p   ON p.business_entity_id = sp.business_entity_id
