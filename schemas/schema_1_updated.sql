-- 1. SCHEMA ===================================================================
DROP DATABASE IF EXISTS crm_dw;
CREATE DATABASE crm_dw
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE crm_dw;


-- =============================================================================
-- 2. DIMENSION TABLES
-- =============================================================================

-- 2.1  Dim_Date  --------------------------------------------------------------
CREATE TABLE dim_date (
    date_key INT NOT NULL PRIMARY KEY, -- μορφή YYYYMMDD
    full_date DATE NOT NULL,
    day_of_week SMALLINT NOT NULL, -- 1 = Δευτέρα
    day_name VARCHAR(15) NOT NULL,
    day_of_month SMALLINT NOT NULL,
    day_of_year SMALLINT NOT NULL,
    week_of_year SMALLINT NOT NULL,
    month_number SMALLINT NOT NULL,
    month_name VARCHAR(15) NOT NULL,
    quarter SMALLINT NOT NULL,
    quarter_name VARCHAR(2) NOT NULL, -- π.χ. Q1
    year SMALLINT NOT NULL,
    is_weekend TINYINT(1) NOT NULL DEFAULT 0,
    is_holiday TINYINT(1) NOT NULL DEFAULT 0,
    holiday_name VARCHAR(50) NULL,
    fiscal_year SMALLINT NULL,
    fiscal_quarter SMALLINT NULL
) ENGINE=InnoDB COMMENT='Ημερολογιακή dimension (μία γραμμή ανά ημέρα).';

-- 2.2  Dim_Geography  ---------------------------------------------------------
CREATE TABLE dim_geography (
    geography_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    address_line VARCHAR(150) NULL,
    postal_code VARCHAR(15) NULL,
    city VARCHAR(80) NULL,
    region VARCHAR(80) NULL, -- περιφέρεια / νομός
    country VARCHAR(80) NULL,
    country_code CHAR(2) NULL, -- ISO 3166-1 alpha-2
    continent VARCHAR(30) NULL,
    latitude DECIMAL(9,6) NULL,
    longitude DECIMAL(9,6) NULL
) ENGINE=InnoDB COMMENT='Γεωγραφικές τοποθεσίες / διευθύνσεις.';

-- 2.3  Dim_Currency  ----------------------------------------------------------
CREATE TABLE dim_currency (
    currency_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    currency_code CHAR(3) NOT NULL, -- ISO 4217 (EUR, USD)
    currency_name VARCHAR(50) NOT NULL,
    currency_symbol VARCHAR(5) NULL,
    is_base_currency TINYINT(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB COMMENT='Νομίσματα (ISO 4217).';

-- 2.4  Dim_Channel  -----------------------------------------------------------
CREATE TABLE dim_channel (
    channel_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    channel_code VARCHAR(20) NOT NULL,
    channel_name VARCHAR(50) NOT NULL, -- Branch, ATM, Mobile App...
    channel_category VARCHAR(30) NULL, -- Physical / Digital / Assisted
    is_active TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Κανάλια αλληλεπίδρασης (Branch, ATM, Mobile κ.λπ.).';

-- 2.5  Dim_Customer_Segment  --------------------------------------------------
CREATE TABLE dim_customer_segment (
    segment_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    segment_code VARCHAR(20) NOT NULL,
    segment_name VARCHAR(50) NOT NULL, -- Mass, Affluent, Private...
    segment_description VARCHAR(255) NULL,
    tier_level SMALLINT NULL,
    min_relationship_value DECIMAL(18,2) NULL,
    max_relationship_value DECIMAL(18,2) NULL
) ENGINE=InnoDB COMMENT='Τμηματοποίηση πελατών (segments / tiers).';

-- 2.6  Dim_Account_Status  ----------------------------------------------------
CREATE TABLE dim_account_status (
    status_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    status_code VARCHAR(20) NOT NULL,
    status_name VARCHAR(50) NOT NULL, -- Active, Dormant, Frozen...
    status_description VARCHAR(255) NULL,
    is_active_status TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Καταστάσεις λογαριασμού (Active, Dormant κ.λπ.).';

-- 2.7  Dim_Transaction_Type  --------------------------------------------------
CREATE TABLE dim_transaction_type (
    transaction_type_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    transaction_type_code VARCHAR(20) NOT NULL,
    transaction_type_name VARCHAR(50) NOT NULL, -- Deposit, Withdrawal...
    transaction_category VARCHAR(10) NOT NULL, -- Credit / Debit
    description VARCHAR(255) NULL
) ENGINE=InnoDB COMMENT='Τύποι συναλλαγών.';

-- 2.8  Dim_Relationship_Type  -------------------------------------------------
CREATE TABLE dim_relationship_type (
    relationship_type_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    relationship_type_code VARCHAR(20) NOT NULL,
    relationship_type_name VARCHAR(50) NOT NULL, -- Primary Owner, Joint...
    description VARCHAR(255) NULL
) ENGINE=InnoDB COMMENT='Τύποι σχέσης πελάτη-λογαριασμού.';

-- 2.9  Dim_Product  -----------------------------------------------------------
CREATE TABLE dim_product (
    product_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    product_id VARCHAR(30) NOT NULL, -- business key
    product_code VARCHAR(30) NULL,
    product_name VARCHAR(100) NOT NULL,
    product_category VARCHAR(50) NULL, -- Deposit, Loan, Card...
    product_subcategory VARCHAR(50) NULL, -- Savings, Mortgage...
    product_type VARCHAR(50) NULL,
    base_interest_rate DECIMAL(7,4) NULL,
    min_balance DECIMAL(18,2) NULL,
    monthly_fee DECIMAL(12,2) NULL,
    annual_fee DECIMAL(12,2) NULL,
    launch_date DATE NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    description VARCHAR(255) NULL
) ENGINE=InnoDB COMMENT='Τραπεζικά προϊόντα (καταθέσεις, δάνεια, κάρτες κ.λπ.).';

-- 2.10 Dim_Branch  ------------------------------------------------------------
CREATE TABLE dim_branch (
    branch_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    branch_id VARCHAR(30) NOT NULL, -- business key
    branch_code VARCHAR(30) NULL,
    branch_name VARCHAR(100) NOT NULL,
    branch_type VARCHAR(30) NULL, -- Main, Sub, Digital...
    geography_key INT NULL,
    phone VARCHAR(30) NULL,
    opening_date DATE NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Καταστήματα / υποκαταστήματα.';

-- 2.11 Dim_Employee  (SCD Type 2)  --------------------------------------------
CREATE TABLE dim_employee (
    employee_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    employee_id VARCHAR(30) NOT NULL, -- business key
    first_name VARCHAR(60) NULL,
    last_name VARCHAR(60) NULL,
    full_name VARCHAR(120) NULL,
    job_title VARCHAR(80) NULL,
    department VARCHAR(80) NULL,
    role VARCHAR(60) NULL, -- Relationship Manager...
    branch_key INT NULL,
    manager_employee_key INT NULL, -- self-reference
    email VARCHAR(120) NULL,
    phone VARCHAR(30) NULL,
    hire_date DATE NULL,
    termination_date DATE NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    -- SCD Type 2
    scd_effective_date DATE NOT NULL DEFAULT (CURRENT_DATE),
    scd_end_date DATE NOT NULL DEFAULT '9999-12-31',
    scd_is_current TINYINT(1) NOT NULL DEFAULT 1,
    scd_version INT NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Υπάλληλοι / relationship managers — SCD Type 2.';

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

-- 2.14 Dim_Campaign  ----------------------------------------------------------
CREATE TABLE dim_campaign (
    campaign_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    campaign_id VARCHAR(30) NOT NULL, -- business key
    campaign_name VARCHAR(120) NOT NULL,
    campaign_type VARCHAR(40) NULL, -- Email, SMS, Call...
    channel_key INT NULL, -- FK -> dim_channel
    product_key INT NULL, -- FK -> dim_product (προωθούμενο)
    target_segment VARCHAR(50) NULL,
    objective VARCHAR(120) NULL,
    budget DECIMAL(18,2) NULL,
    start_date DATE NULL,
    end_date DATE NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB COMMENT='Καμπάνιες marketing.';


-- 2.15 Dim_Legal_Action  ------------------------------------------------------
CREATE TABLE dim_legal_action (
    legal_action_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    action_code VARCHAR(30) NOT NULL, -- business key, π.χ. PAYMENT_ORDER, AUCTION
    action_name VARCHAR(80) NOT NULL, -- π.χ. Διαταγή πληρωμής, Πλειστηριασμός
    action_category VARCHAR(40) NOT NULL, -- Εξωδικαστική / Δικαστική / Αναγκαστική εκτέλεση
    target_level VARCHAR(20) NOT NULL, -- Customer (σε πελάτη) / Account (σε λογαριασμό)
    typical_duration_days SMALLINT NOT NULL, -- συνήθης διάρκεια (ημέρες)
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    UNIQUE KEY ux_legal_action_code (action_code)
) ENGINE=InnoDB COMMENT='Κατάλογος νομικών ενεργειών (σε πελάτη ή λογαριασμό).';

-- 2.16 Dim_Law_Firm  ----------------------------------------------------------
CREATE TABLE dim_law_firm (
    law_firm_key INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    firm_code VARCHAR(20) NOT NULL, -- business key
    firm_name VARCHAR(120) NOT NULL,
    city VARCHAR(60) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    UNIQUE KEY ux_law_firm_code (firm_code)
) ENGINE=InnoDB COMMENT='Συνεργαζόμενα δικηγορικά γραφεία.';


-- =============================================================================
-- 3. FACT TABLES
-- =============================================================================

-- 3.1  Fact_Transaction  (transactional grain: 1 γραμμή / συναλλαγή)  ---------
CREATE TABLE fact_transaction (
    transaction_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    transaction_id VARCHAR(40) NOT NULL, -- degenerate dimension
    date_key INT NOT NULL,
    account_key INT NOT NULL,
    customer_key INT NOT NULL,
    transaction_type_key INT NOT NULL,
    channel_key INT NOT NULL,
    branch_key INT NULL,
    currency_key INT NOT NULL,
    counterparty_account VARCHAR(40) NULL, -- degenerate
    -- measures
    amount DECIMAL(18,2) NOT NULL,
    amount_base_currency DECIMAL(18,2) NULL,
    fee_amount DECIMAL(12,2) NULL DEFAULT 0,
    exchange_rate DECIMAL(14,6) NULL,
    balance_after DECIMAL(18,2) NULL,
    transaction_timestamp DATETIME NULL
) ENGINE=InnoDB COMMENT='Fact συναλλαγών (transactional grain).';

-- 3.2  Fact_Account_Balance  (periodic snapshot: 1 γραμμή / λογ. / περίοδο)  --
CREATE TABLE fact_account_balance (
    balance_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    date_key INT NOT NULL, -- ημ/νία snapshot
    account_key INT NOT NULL,
    customer_key INT NOT NULL,
    product_key INT NULL,
    branch_key INT NULL,
    currency_key INT NOT NULL,
    -- measures
    opening_balance DECIMAL(18,2) NULL,
    closing_balance DECIMAL(18,2) NULL,
    average_balance DECIMAL(18,2) NULL,
    min_balance DECIMAL(18,2) NULL,
    max_balance DECIMAL(18,2) NULL,
    total_credits DECIMAL(18,2) NULL DEFAULT 0,
    total_debits DECIMAL(18,2) NULL DEFAULT 0,
    transaction_count INT NULL DEFAULT 0,
    interest_accrued DECIMAL(18,2) NULL DEFAULT 0,
    closing_balance_base DECIMAL(18,2) NULL
) ENGINE=InnoDB COMMENT='Fact υπολοίπων (periodic snapshot).';

-- 3.3  Fact_Customer_Account_Relationship  (σχέσεις πελάτη <-> λογαριασμού) ---
--      Factless fact / bridge table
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

-- 3.4  Fact_Customer_Interaction  (επαφές / αλληλεπιδράσεις CRM)  -------------
CREATE TABLE fact_customer_interaction (
    interaction_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    interaction_id VARCHAR(40) NOT NULL, -- degenerate
    date_key INT NOT NULL,
    customer_key INT NOT NULL,
    employee_key INT NULL,
    channel_key INT NOT NULL,
    branch_key INT NULL,
    campaign_key INT NULL, -- nullable
    interaction_type VARCHAR(40) NULL, -- Complaint, Inquiry...
    interaction_subject VARCHAR(150) NULL,
    interaction_outcome VARCHAR(80) NULL,
    -- measures
    duration_minutes DECIMAL(8,2) NULL,
    satisfaction_score SMALLINT NULL, -- π.χ. 1-10
    is_resolved TINYINT(1) NULL DEFAULT 0,
    interaction_timestamp DATETIME NULL
) ENGINE=InnoDB COMMENT='Fact αλληλεπιδράσεων CRM.';

-- 3.5  Fact_Campaign_Response  (αποκρίσεις σε καμπάνιες)  ---------------------
CREATE TABLE fact_campaign_response (
    response_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    date_key INT NOT NULL,
    customer_key INT NOT NULL,
    campaign_key INT NOT NULL,
    channel_key INT NULL,
    product_key INT NULL,
    response_type VARCHAR(40) NULL, -- Opened, Clicked, Converted...
    -- measures
    responded SMALLINT NULL DEFAULT 0, -- 0/1
    converted SMALLINT NULL DEFAULT 0, -- 0/1
    revenue_generated DECIMAL(18,2) NULL DEFAULT 0,
    cost DECIMAL(18,2) NULL DEFAULT 0
) ENGINE=InnoDB COMMENT='Fact αποκρίσεων σε καμπάνιες.';

-- 3.6  Fact_Loan_Payment  (αποπληρωμές δανείων)  -----------------------------
CREATE TABLE fact_loan_payment (
    loan_payment_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    date_key INT NOT NULL,
    account_key INT NOT NULL, -- ο λογ. δανείου
    customer_key INT NOT NULL,
    product_key INT NULL,
    currency_key INT NULL,
    payment_number INT NULL, -- αρ. δόσης
    -- measures
    payment_amount DECIMAL(18,2) NULL,
    principal_amount DECIMAL(18,2) NULL,
    interest_amount DECIMAL(18,2) NULL,
    outstanding_balance DECIMAL(18,2) NULL,
    is_late TINYINT(1) NULL DEFAULT 0,
    days_late INT NULL DEFAULT 0
) ENGINE=InnoDB COMMENT='Fact αποπληρωμών δανείων.';


-- 3.7  Fact_Process  (νομικές ενέργειες: 1 γραμμή / ενέργεια)  ---------------
--      Η ενέργεια γίνεται σε πελάτη (π.χ. έρευνα ακίνητης περιουσίας, πλειστηριασμός)
--      ή σε λογαριασμό του (π.χ. διαταγή πληρωμής): ο πελάτης συμπληρώνεται ΠΑΝΤΑ,
--      ο λογαριασμός ΜΟΝΟ όταν η ενέργεια γίνεται σε λογαριασμό.
CREATE TABLE fact_process (
    process_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    process_id VARCHAR(20) NOT NULL, -- business key, π.χ. PRC-000123
    customer_key INT NOT NULL, -- FK -> dim_customer (πάντα)
    account_key INT NULL, -- FK -> dim_account (μόνο σε ενέργειες λογαριασμού)
    legal_action_key INT NOT NULL, -- FK -> dim_legal_action
    initiated_date_key INT NOT NULL, -- FK -> dim_date (πότε ξεκίνησε)
    completed_date_key INT NULL, -- FK -> dim_date (πότε υλοποιήθηκε, μόνο Closed)
    deadline_date_key INT NOT NULL, -- FK -> dim_date (προθεσμία)
    assignee_employee_key INT NULL, -- FK -> dim_employee (υπεύθυνος)
    law_firm_key INT NULL, -- FK -> dim_law_firm
    process_status VARCHAR(20) NOT NULL, -- Open / Closed / Cancelled
    process_outcome VARCHAR(80) NOT NULL, -- αποτέλεσμα, π.χ. Επιδόθηκε, Κατακυρώθηκε, Σε εξέλιξη
    -- measures
    cost_amount DECIMAL(12,2) NOT NULL DEFAULT 0, -- νομικό κόστος (EUR)
    UNIQUE KEY ux_process_id (process_id)
) ENGINE=InnoDB COMMENT='Fact νομικών ενεργειών (processes) σε πελάτες/λογαριασμούς.';

-- 3.8  Fact_Process_Step  (βήματα ενεργειών: 1 process -> N steps)  ----------
CREATE TABLE fact_process_step (
    step_key BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    process_key BIGINT NOT NULL, -- FK -> fact_process
    step_number SMALLINT NOT NULL, -- σειρά του βήματος μέσα στο process
    step_action VARCHAR(80) NOT NULL, -- π.χ. Κατάθεση στο δικαστήριο
    step_date_key INT NOT NULL, -- FK -> dim_date (πότε έγινε / προγραμματισμένο)
    is_completed TINYINT(1) NOT NULL DEFAULT 0 -- 1 = υλοποιήθηκε (χωρίς αποτέλεσμα)
) ENGINE=InnoDB COMMENT='Βήματα των νομικών ενεργειών (1 process : N steps).';


-- =============================================================================
-- 4. INDEXES (στα foreign keys των fact tables για ταχύτητα στα joins)
--    Σημείωση: η MySQL/InnoDB δημιουργεί ΗΔΗ αυτόματα index σε κάθε FK column.
--    Εδώ προστίθενται μόνο επιπλέον indexes πάνω σε business keys των
--    dimensions, χρήσιμα για lookups κατά το ETL.
-- =============================================================================

CREATE INDEX ix_dim_customer_id ON dim_customer(customer_id);
CREATE INDEX ix_dim_account_id ON dim_account(account_id);
CREATE INDEX ix_dim_employee_id ON dim_employee(employee_id);
CREATE INDEX ix_dim_product_id ON dim_product(product_id);
CREATE INDEX ix_dim_branch_id ON dim_branch(branch_id);

-- =============================================================================
-- 5. FOREIGN KEYS — νομικές ενέργειες (όπως υπάρχουν στη βάση crm_dw)
-- =============================================================================

ALTER TABLE fact_process
    ADD CONSTRAINT fk_fp_customer FOREIGN KEY (customer_key) REFERENCES dim_customer (customer_key),
    ADD CONSTRAINT fk_fp_account FOREIGN KEY (account_key) REFERENCES dim_account (account_key),
    ADD CONSTRAINT fk_fp_action FOREIGN KEY (legal_action_key) REFERENCES dim_legal_action (legal_action_key),
    ADD CONSTRAINT fk_fp_init_date FOREIGN KEY (initiated_date_key) REFERENCES dim_date (date_key),
    ADD CONSTRAINT fk_fp_done_date FOREIGN KEY (completed_date_key) REFERENCES dim_date (date_key),
    ADD CONSTRAINT fk_fp_deadline FOREIGN KEY (deadline_date_key) REFERENCES dim_date (date_key),
    ADD CONSTRAINT fk_fp_assignee FOREIGN KEY (assignee_employee_key) REFERENCES dim_employee (employee_key),
    ADD CONSTRAINT fk_fp_firm FOREIGN KEY (law_firm_key) REFERENCES dim_law_firm (law_firm_key);

ALTER TABLE fact_process_step
    ADD CONSTRAINT fk_fps_process FOREIGN KEY (process_key) REFERENCES fact_process (process_key),
    ADD CONSTRAINT fk_fps_date FOREIGN KEY (step_date_key) REFERENCES dim_date (date_key);

-- =============================================================================
-- END OF SCHEMA
-- =============================================================================