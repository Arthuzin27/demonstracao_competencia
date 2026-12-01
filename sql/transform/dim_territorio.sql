SELECT
    t.territory_id          AS bk_territorio_id,
    t.name                  AS nome_regiao,
    t.country_region_code   AS codigo_pais,
    t.group_name            AS grupo_continente
FROM stage.stg_sales_territory t
