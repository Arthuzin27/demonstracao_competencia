CREATE TABLE IF NOT EXISTS stage.stg_product (
    product_id INT,
    name VARCHAR(50),
    product_number VARCHAR(25),
    color VARCHAR(15),
    standard_cost NUMERIC(19,4),
    product_subcategory_id INT,
    modified_date TIMESTAMP
);
