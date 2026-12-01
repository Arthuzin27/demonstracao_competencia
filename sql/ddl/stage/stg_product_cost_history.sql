CREATE TABLE IF NOT EXISTS stage.stg_product_cost_history (
    product_id INT,
    start_date TIMESTAMP,
    end_date TIMESTAMP,
    standard_cost NUMERIC(19,4),
    modified_date TIMESTAMP
);
