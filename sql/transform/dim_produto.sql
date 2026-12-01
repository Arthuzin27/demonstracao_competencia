SELECT
    p.product_id                               AS bk_produto_id,
    p.name                                     AS nome_produto,
    p.product_number                           AS codigo_produto,
    COALESCE(p.color, 'Sem cor')               AS cor,
    COALESCE(s.name, 'Sem Subcategoria')       AS nome_subcategoria,
    COALESCE(c.name, 'Sem Categoria')          AS nome_categoria
FROM stage.stg_product p
LEFT JOIN stage.stg_product_subcategory s ON s.product_subcategory_id = p.product_subcategory_id
LEFT JOIN stage.stg_product_category c    ON c.product_category_id = s.product_category_id
