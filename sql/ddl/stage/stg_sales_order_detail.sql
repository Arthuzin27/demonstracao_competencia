CREATE TABLE IF NOT EXISTS stage.stg_sales_order_detail (
    sales_order_id INT,
    sales_order_detail_id INT,
    product_id INT,
    order_qty INT,
    unit_price NUMERIC(19,4),
    unit_price_discount NUMERIC(19,4),
    line_total NUMERIC(38,6),
    modified_date TIMESTAMP
);
