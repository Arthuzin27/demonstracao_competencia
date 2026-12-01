CREATE TABLE IF NOT EXISTS stage.stg_person (
    business_entity_id INT,
    person_type VARCHAR(2),
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    modified_date TIMESTAMP
);
