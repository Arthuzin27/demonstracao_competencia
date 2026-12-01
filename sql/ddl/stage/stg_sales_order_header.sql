CREATE TABLE IF NOT EXISTS stage.stg_sales_order_header (
    sales_order_id INT,
    order_date TIMESTAMP,
    customer_id INT,
    territory_id INT,
    sales_person_id INT,
    online_order_flag BOOLEAN,
    sub_total NUMERIC(19,4),
    freight NUMERIC(19,4),
    modified_date TIMESTAMP
);
