-- 2.12 Dim_Customer  (SCD Type 2)  --------------------------------------------
CREATE TABLE dim_customer (
    customer_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(30) NOT NULL, -- business key
    customer_type VARCHAR(20) NOT NULL, -- Individual / Corporate
    first_name VARCHAR(60) NULL,
    last_name VARCHAR(60) NULL,
    full_name VARCHAR(120) NULL,
    company_name VARCHAR(150) NULL, -- για Corporate
    date_of_birth DATE NULL,
    gender VARCHAR(10) NULL,
    marital_status VARCHAR(20) NULL,
    tax_id VARCHAR(20) NULL, -- ΑΦΜ
    national_id VARCHAR(20) NULL,
    email VARCHAR(120) NULL,
    phone VARCHAR(30) NULL,
    mobile VARCHAR(30) NULL,
    occupation VARCHAR(80) NULL,
    income_bracket VARCHAR(30) NULL,
    education_level VARCHAR(40) NULL,
    nationality VARCHAR(50) NULL,
    segment_key INT NULL, -- FK -> dim_customer_segment
    geography_key INT NULL, -- FK -> dim_geography
    risk_profile VARCHAR(20) NULL, -- Low / Medium / High
    kyc_status VARCHAR(20) NULL,
    onboarding_date DATE NULL,
    preferred_channel VARCHAR(30) NULL,
    preferred_language VARCHAR(20) NULL,
    marketing_consent TINYINT(1) NOT NULL DEFAULT 0,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    -- SCD Type 2
    scd_effective_date DATE NOT NULL DEFAULT (CURRENT_DATE),
    scd_end_date DATE NOT NULL DEFAULT '9999-12-31',
    scd_is_current TINYINT(1) NOT NULL DEFAULT 1,
    scd_version INT NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Πελάτες (ιδιώτες & εταιρικοί) — SCD Type 2.';

-- 2.13 Dim_Account  (SCD Type 2)  ---------------------------------------------
CREATE TABLE dim_account (
    account_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    account_id VARCHAR(30) NOT NULL, -- business key
    account_number VARCHAR(40) NULL,
    iban VARCHAR(34) NULL,
    account_name VARCHAR(120) NULL,
    product_key INT NULL, -- FK -> dim_product
    branch_key INT NULL, -- FK -> dim_branch
    currency_key INT NULL, -- FK -> dim_currency
    status_key INT NULL, -- FK -> dim_account_status
    account_open_date DATE NULL,
    account_close_date DATE NULL,
    interest_rate DECIMAL(7,4) NULL,
    credit_limit DECIMAL(18,2) NULL,
    overdraft_limit DECIMAL(18,2) NULL,
    is_joint_account TINYINT(1) NOT NULL DEFAULT 0,
    -- SCD Type 2
    scd_effective_date DATE NOT NULL DEFAULT (CURRENT_DATE),
    scd_end_date DATE NOT NULL DEFAULT '9999-12-31',
    scd_is_current TINYINT(1) NOT NULL DEFAULT 1,
    scd_version INT NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Τραπεζικοί λογαριασμοί — SCD Type 2.';


CREATE TABLE fact_customer_account_relationship (
    relationship_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    customer_key INT NOT NULL,
    account_key INT NOT NULL,
    relationship_type_key INT NOT NULL,
    start_date_key INT NOT NULL,
    end_date_key INT NULL,
    ownership_percentage DECIMAL(5,2) NULL,
    is_primary TINYINT(1) NOT NULL DEFAULT 0,
    is_active TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Σχέσεις πελάτη-λογαριασμού (factless / bridge).';