-- 1. SCHEMA ===================================================================
-- [database creation removed for anonymization]

USE crm_dw;


-- =============================================================================
-- 2. DIMENSION TABLES
-- =============================================================================

-- 2.1  dim_date_2  --------------------------------------------------------------
CREATE TABLE dim_date_2 (
    column_1 INT NOT NULL PRIMARY KEY,
    column_2 DATE NOT NULL,
    column_3 SMALLINT NOT NULL,
    column_4 VARCHAR(15) NOT NULL,
    column_5 SMALLINT NOT NULL,
    column_6 SMALLINT NOT NULL,
    column_7 SMALLINT NOT NULL,
    column_8 SMALLINT NOT NULL,
    column_9 VARCHAR(15) NOT NULL,
    column_10 SMALLINT NOT NULL,
    column_11 VARCHAR(2) NOT NULL,
    column_12 SMALLINT NOT NULL,
    column_13 TINYINT(1) NOT NULL DEFAULT 0,
    column_14 TINYINT(1) NOT NULL DEFAULT 0,
    column_15 VARCHAR(50) NULL,
    column_16 SMALLINT NULL,
    column_17 SMALLINT NULL
) ENGINE=InnoDB ;

-- 2.2  dim_geography_2  ---------------------------------------------------------
CREATE TABLE dim_geography_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(150) NULL,
    column_3 VARCHAR(15) NULL,
    column_4 VARCHAR(80) NULL,
    column_5 VARCHAR(80) NULL,
    column_6 VARCHAR(80) NULL,
    column_7 CHAR(2) NULL,
    column_8 VARCHAR(30) NULL,
    column_9 DECIMAL(9,6) NULL,
    column_10 DECIMAL(9,6) NULL
) ENGINE=InnoDB ;

-- 2.3  dim_currency_2  ----------------------------------------------------------
CREATE TABLE dim_currency_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 CHAR(3) NOT NULL,
    column_3 VARCHAR(50) NOT NULL,
    column_4 VARCHAR(5) NULL,
    column_5 TINYINT(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB ;

-- 2.4  dim_channel_2  -----------------------------------------------------------
CREATE TABLE dim_channel_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(20) NOT NULL,
    column_3 VARCHAR(50) NOT NULL,
    column_4 VARCHAR(30) NULL,
    column_5 TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB ;

-- 2.5  dim_customer_segment_2  --------------------------------------------------
CREATE TABLE dim_customer_segment_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(20) NOT NULL,
    column_3 VARCHAR(50) NOT NULL,
    column_4 VARCHAR(255) NULL,
    column_5 SMALLINT NULL,
    column_6 DECIMAL(18,2) NULL,
    column_7 DECIMAL(18,2) NULL
) ENGINE=InnoDB ;

-- 2.6  dim_account_status_2  ----------------------------------------------------
CREATE TABLE dim_account_status_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(20) NOT NULL,
    column_3 VARCHAR(50) NOT NULL,
    column_4 VARCHAR(255) NULL,
    column_5 TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB ;

-- 2.7  dim_transaction_type_2  --------------------------------------------------
CREATE TABLE dim_transaction_type_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(20) NOT NULL,
    column_3 VARCHAR(50) NOT NULL,
    column_4 VARCHAR(10) NOT NULL,
    column_5 VARCHAR(255) NULL
) ENGINE=InnoDB ;

-- 2.8  dim_relationship_type_2  -------------------------------------------------
CREATE TABLE dim_relationship_type_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(20) NOT NULL,
    column_3 VARCHAR(50) NOT NULL,
    column_4 VARCHAR(255) NULL
) ENGINE=InnoDB ;

-- 2.9  dim_product_2  -----------------------------------------------------------
CREATE TABLE dim_product_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(30) NOT NULL,
    column_3 VARCHAR(30) NULL,
    column_4 VARCHAR(100) NOT NULL,
    column_5 VARCHAR(50) NULL,
    column_6 VARCHAR(50) NULL,
    column_7 VARCHAR(50) NULL,
    column_8 DECIMAL(7,4) NULL,
    column_9 DECIMAL(18,2) NULL,
    column_10 DECIMAL(12,2) NULL,
    column_11 DECIMAL(12,2) NULL,
    column_12 DATE NULL,
    column_13 TINYINT(1) NOT NULL DEFAULT 1,
    column_14 VARCHAR(255) NULL
) ENGINE=InnoDB ;

-- 2.10 dim_branch_2  ------------------------------------------------------------
CREATE TABLE dim_branch_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(30) NOT NULL,
    column_3 VARCHAR(30) NULL,
    column_4 VARCHAR(100) NOT NULL,
    column_5 VARCHAR(30) NULL,
    column_6 INT NULL,
    column_7 VARCHAR(30) NULL,
    column_8 DATE NULL,
    column_9 TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB ;

-- 2.11 dim_employee_2  (SCD Type 2)  --------------------------------------------
CREATE TABLE dim_employee_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(30) NOT NULL,
    column_3 VARCHAR(60) NULL,
    column_4 VARCHAR(60) NULL,
    column_5 VARCHAR(120) NULL,
    column_6 VARCHAR(80) NULL,
    column_7 VARCHAR(80) NULL,
    column_8 VARCHAR(60) NULL,
    column_9 INT NULL,
    column_10 INT NULL,
    column_11 VARCHAR(120) NULL,
    column_12 VARCHAR(30) NULL,
    column_13 DATE NULL,
    column_14 DATE NULL,
    column_15 TINYINT(1) NOT NULL DEFAULT 1,
    -- SCD Type 2
    column_16 DATE NOT NULL DEFAULT (CURRENT_DATE),
    column_17 DATE NOT NULL DEFAULT '9999-12-31',
    column_18 TINYINT(1) NOT NULL DEFAULT 1,
    column_19 INT NOT NULL DEFAULT 1
) ENGINE=InnoDB ;

-- 2.12 dim_customer_2  (SCD Type 2)  --------------------------------------------
CREATE TABLE dim_customer_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(30) NOT NULL,
    column_3 VARCHAR(20) NOT NULL,
    column_4 VARCHAR(60) NULL,
    column_5 VARCHAR(60) NULL,
    column_6 VARCHAR(120) NULL,
    column_7 VARCHAR(150) NULL,
    column_8 DATE NULL,
    column_9 VARCHAR(10) NULL,
    column_10 VARCHAR(20) NULL,
    column_11 VARCHAR(20) NULL,
    column_12 VARCHAR(20) NULL,
    column_13 VARCHAR(120) NULL,
    column_14 VARCHAR(30) NULL,
    column_15 VARCHAR(30) NULL,
    column_16 VARCHAR(80) NULL,
    column_17 VARCHAR(30) NULL,
    column_18 VARCHAR(40) NULL,
    column_19 VARCHAR(50) NULL,
    column_20 INT NULL,
    column_21 INT NULL,
    column_22 VARCHAR(20) NULL,
    column_23 VARCHAR(20) NULL,
    column_24 DATE NULL,
    column_25 VARCHAR(30) NULL,
    column_26 VARCHAR(20) NULL,
    column_27 TINYINT(1) NOT NULL DEFAULT 0,
    column_28 TINYINT(1) NOT NULL DEFAULT 1,
    -- SCD Type 2
    column_29 DATE NOT NULL DEFAULT (CURRENT_DATE),
    column_30 DATE NOT NULL DEFAULT '9999-12-31',
    column_31 TINYINT(1) NOT NULL DEFAULT 1,
    column_32 INT NOT NULL DEFAULT 1
) ENGINE=InnoDB ;

-- 2.13 dim_account_2  (SCD Type 2)  ---------------------------------------------
CREATE TABLE dim_account_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(30) NOT NULL,
    column_3 VARCHAR(40) NULL,
    column_4 VARCHAR(34) NULL,
    column_5 VARCHAR(120) NULL,
    column_6 INT NULL,
    column_7 INT NULL,
    column_8 INT NULL,
    column_9 INT NULL,
    column_10 DATE NULL,
    column_11 DATE NULL,
    column_12 DECIMAL(7,4) NULL,
    column_13 DECIMAL(18,2) NULL,
    column_14 DECIMAL(18,2) NULL,
    column_15 TINYINT(1) NOT NULL DEFAULT 0,
    -- SCD Type 2
    column_16 DATE NOT NULL DEFAULT (CURRENT_DATE),
    column_17 DATE NOT NULL DEFAULT '9999-12-31',
    column_18 TINYINT(1) NOT NULL DEFAULT 1,
    column_19 INT NOT NULL DEFAULT 1
) ENGINE=InnoDB ;

-- 2.14 dim_campaign_2  ----------------------------------------------------------
CREATE TABLE dim_campaign_2 (
    column_1 INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(30) NOT NULL,
    column_3 VARCHAR(120) NOT NULL,
    column_4 VARCHAR(40) NULL,
    column_5 INT NULL,
    column_6 INT NULL,
    column_7 VARCHAR(50) NULL,
    column_8 VARCHAR(120) NULL,
    column_9 DECIMAL(18,2) NULL,
    column_10 DATE NULL,
    column_11 DATE NULL,
    column_12 TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB ;


-- =============================================================================
-- 3. FACT TABLES
-- =============================================================================

-- 3.1  fact_transaction_2  (transactional grain: 1 γραμμή / συναλλαγή)  ---------
CREATE TABLE fact_transaction_2 (
    column_1 BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(40) NOT NULL,
    column_3 INT NOT NULL,
    column_4 INT NOT NULL,
    column_5 INT NOT NULL,
    column_6 INT NOT NULL,
    column_7 INT NOT NULL,
    column_8 INT NULL,
    column_9 INT NOT NULL,
    column_10 VARCHAR(40) NULL,
    -- measures
    column_11 DECIMAL(18,2) NOT NULL,
    column_12 DECIMAL(18,2) NULL,
    column_13 DECIMAL(12,2) NULL DEFAULT 0,
    column_14 DECIMAL(14,6) NULL,
    column_15 DECIMAL(18,2) NULL,
    column_16 DATETIME NULL
) ENGINE=InnoDB ;

-- 3.2  fact_account_balance_2  (periodic snapshot: 1 γραμμή / λογ. / περίοδο)  --
CREATE TABLE fact_account_balance_2 (
    column_1 BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 INT NOT NULL,
    column_3 INT NOT NULL,
    column_4 INT NOT NULL,
    column_5 INT NULL,
    column_6 INT NULL,
    column_7 INT NOT NULL,
    -- measures
    column_8 DECIMAL(18,2) NULL,
    column_9 DECIMAL(18,2) NULL,
    column_10 DECIMAL(18,2) NULL,
    column_11 DECIMAL(18,2) NULL,
    column_12 DECIMAL(18,2) NULL,
    column_13 DECIMAL(18,2) NULL DEFAULT 0,
    column_14 DECIMAL(18,2) NULL DEFAULT 0,
    column_15 INT NULL DEFAULT 0,
    column_16 DECIMAL(18,2) NULL DEFAULT 0,
    column_17 DECIMAL(18,2) NULL
) ENGINE=InnoDB ;

-- 3.3  fact_customer_account_relationship_2  (σχέσεις πελάτη <-> λογαριασμού) ---
--      Factless fact / bridge table
CREATE TABLE fact_customer_account_relationship_2 (
    column_1 BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 INT NOT NULL,
    column_3 INT NOT NULL,
    column_4 INT NOT NULL,
    column_5 INT NOT NULL,
    column_6 INT NULL,
    column_7 DECIMAL(5,2) NULL,
    column_8 TINYINT(1) NOT NULL DEFAULT 0,
    column_9 TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB ;

-- 3.4  fact_customer_interaction_2  (επαφές / αλληλεπιδράσεις CRM)  -------------
CREATE TABLE fact_customer_interaction_2 (
    column_1 BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 VARCHAR(40) NOT NULL,
    column_3 INT NOT NULL,
    column_4 INT NOT NULL,
    column_5 INT NULL,
    column_6 INT NOT NULL,
    column_7 INT NULL,
    column_8 INT NULL,
    column_9 VARCHAR(40) NULL,
    column_10 VARCHAR(150) NULL,
    column_11 VARCHAR(80) NULL,
    -- measures
    column_12 DECIMAL(8,2) NULL,
    column_13 SMALLINT NULL,
    column_14 TINYINT(1) NULL DEFAULT 0,
    column_15 DATETIME NULL
) ENGINE=InnoDB ;

-- 3.5  fact_campaign_response_2  (αποκρίσεις σε καμπάνιες)  ---------------------
CREATE TABLE fact_campaign_response_2 (
    column_1 BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 INT NOT NULL,
    column_3 INT NOT NULL,
    column_4 INT NOT NULL,
    column_5 INT NULL,
    column_6 INT NULL,
    column_7 VARCHAR(40) NULL,
    -- measures
    column_8 SMALLINT NULL DEFAULT 0,
    column_9 SMALLINT NULL DEFAULT 0,
    column_10 DECIMAL(18,2) NULL DEFAULT 0,
    column_11 DECIMAL(18,2) NULL DEFAULT 0
) ENGINE=InnoDB ;

-- 3.6  fact_loan_payment_2  (αποπληρωμές δανείων)  -----------------------------
CREATE TABLE fact_loan_payment_2 (
    column_1 BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    column_2 INT NOT NULL,
    column_3 INT NOT NULL,
    column_4 INT NOT NULL,
    column_5 INT NULL,
    column_6 INT NULL,
    column_7 INT NULL,
    -- measures
    column_8 DECIMAL(18,2) NULL,
    column_9 DECIMAL(18,2) NULL,
    column_10 DECIMAL(18,2) NULL,
    column_11 DECIMAL(18,2) NULL,
    column_12 TINYINT(1) NULL DEFAULT 0,
    column_13 INT NULL DEFAULT 0
) ENGINE=InnoDB ;

-- =============================================================================
-- END OF SCHEMA
-- =============================================================================