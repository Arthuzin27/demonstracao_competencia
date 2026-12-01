SELECT
    c.customer_id                                                              AS bk_cliente_id,
    COALESCE(st.name, p.first_name || ' ' || p.last_name, 'Cliente Desconhecido') AS nome_cliente,
    CASE WHEN c.store_id IS NOT NULL THEN 'Loja' ELSE 'Individual' END         AS tipo_cliente
FROM stage.stg_customer c
LEFT JOIN stage.stg_person p ON p.business_entity_id = c.person_id
LEFT JOIN stage.stg_store st ON st.business_entity_id = c.store_id
