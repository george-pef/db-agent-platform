# Database Documentation

## Overview

The schema is structured to support a comprehensive data warehouse for CRM purposes, incorporating various dimensions and facts to facilitate detailed reporting and analytics. The database schema is designed for a customer relationship management data warehouse, organizing data into fact and dimension tables that support analytical reporting and decision-making processes. The structure includes various customer, account, and financial transaction dimensions, with clearly defined measures to track performance metrics. The 'crm_dw' database schema is designed to support a data warehouse environment with clear separations between different types of data, including dimensions for transaction types, channels, branches, and currencies. Each table is structured to facilitate analytical queries with well-defined relationships and attributes. The 'crm_dw' database contains a structured design for managing customer relationship data, encompassing various dimensions and facts relevant to banking products, employees, campaigns, and account statuses. It is equipped for efficient reporting and analysis, facilitating insights into customer interactions and product performance. The database schema is designed to efficiently manage customer relationships with accounts, providing insights into various aspects of customer interactions, account ownership, and geographic data. The inclusion of detailed dimensions and fact tables indicates a strong foundation for analytical reporting and decision-making. The warehouse also covers debt recovery: legal processes taken on customers or on their accounts (fact_process, with status, outcome, deadline, assignee, law firm and cost) and the steps of each process (fact_process_step).

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `fact_transaction` | `date_key` | `dim_date` | `date_key` | Transaction Fact references Date Dimension | 🔗 DB Foreign Key |
| `fact_transaction` | `account_key` | `dim_account` | `account_key` | Transaction Fact references Account | 🔗 DB Foreign Key |
| `fact_transaction` | `customer_key` | `dim_customer` | `customer_key` | Transaction Fact references Customer | 🔗 DB Foreign Key |
| `fact_transaction` | `transaction_type_key` | `dim_transaction_type` | `transaction_type_key` | Transaction Fact references Transaction Type | 🔗 DB Foreign Key |
| `fact_transaction` | `channel_key` | `dim_channel` | `channel_key` | Transaction Fact references Channel | 🔗 DB Foreign Key |
| `fact_transaction` | `branch_key` | `dim_branch` | `branch_key` | Transaction Fact references Branch | 🔗 DB Foreign Key |
| `fact_transaction` | `currency_key` | `dim_currency` | `currency_key` | Transaction Fact references Currency | 🔗 DB Foreign Key |
| `fact_account_balance` | `date_key` | `dim_date` | `date_key` | Account Balance Fact references Date Dimension | 🔗 DB Foreign Key |
| `fact_account_balance` | `account_key` | `dim_account` | `account_key` | Account Balance Fact references Account | 🔗 DB Foreign Key |
| `fact_account_balance` | `customer_key` | `dim_customer` | `customer_key` | Account Balance Fact references Customer | 🔗 DB Foreign Key |
| `fact_account_balance` | `product_key` | `dim_product` | `product_key` | Account Balance Fact references Product | 🔗 DB Foreign Key |
| `fact_account_balance` | `currency_key` | `dim_currency` | `currency_key` | Account Balance Fact references Currency | 🔗 DB Foreign Key |
| `fact_customer_account_relationship` | `customer_key` | `dim_customer` | `customer_key` | Customer Account Relationship references Customer | 🔗 DB Foreign Key |
| `fact_customer_account_relationship` | `account_key` | `dim_account` | `account_key` | Customer Account Relationship references Account | 🔗 DB Foreign Key |
| `fact_customer_account_relationship` | `start_date_key` | `dim_date` | `date_key` | Customer Account Relationship references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_interaction` | `date_key` | `dim_date` | `date_key` | Customer Interaction Fact references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_interaction` | `branch_key` | `dim_branch` | `branch_key` | Customer Interaction Fact references Branch | 🔗 DB Foreign Key |
| `fact_customer_interaction` | `employee_key` | `dim_employee` | `employee_key` | Customer Interaction Fact references Employee | 🔗 DB Foreign Key |
| `fact_customer_interaction` | `customer_key` | `dim_customer` | `customer_key` | Customer Interaction Fact references Customer | 🔗 DB Foreign Key |
| `fact_customer_interaction` | `campaign_key` | `dim_campaign` | `campaign_key` | Customer Interaction Fact references Campaign | 🔗 DB Foreign Key |
| `fact_customer_interaction` | `channel_key` | `dim_channel` | `channel_key` | Customer Interaction Fact references Channel | 🔗 DB Foreign Key |
| `fact_campaign_response` | `date_key` | `dim_date` | `date_key` | Campaign Response references Date Dimension | 🔗 DB Foreign Key |
| `fact_campaign_response` | `customer_key` | `dim_customer` | `customer_key` | Campaign Response references Customer | 🔗 DB Foreign Key |
| `fact_campaign_response` | `campaign_key` | `dim_campaign` | `campaign_key` | Campaign Response references Campaign | 🔗 DB Foreign Key |
| `fact_campaign_response` | `channel_key` | `dim_channel` | `channel_key` | Campaign Response references Channel | 🔗 DB Foreign Key |
| `fact_campaign_response` | `product_key` | `dim_product` | `product_key` | Campaign Response references Product | 🔗 DB Foreign Key |
| `fact_loan_payment` | `date_key` | `dim_date` | `date_key` | Loan Payment references Date Dimension | 🔗 DB Foreign Key |
| `fact_loan_payment` | `customer_key` | `dim_customer` | `customer_key` | Loan Payment references Customer | 🔗 DB Foreign Key |
| `fact_loan_payment` | `account_key` | `dim_account` | `account_key` | Loan Payment references Account | 🔗 DB Foreign Key |
| `fact_loan_payment` | `currency_key` | `dim_currency` | `currency_key` | Loan Payment references Currency | 🔗 DB Foreign Key |
| `fact_loan_payment` | `product_key` | `dim_product` | `product_key` | Loan Payment references Product | 🔗 DB Foreign Key |
| `dim_branch` | `geography_key` | `dim_geography` | `geography_key` | Branch references Geography | 🔗 DB Foreign Key |
| `dim_customer` | `geography_key` | `dim_geography` | `geography_key` | Customer references Geography | 🔗 DB Foreign Key |
| `dim_customer` | `segment_key` | `dim_customer_segment` | `segment_key` | Customer references Customer Segment | 🔗 DB Foreign Key |
| `dim_account` | `product_key` | `dim_product` | `product_key` | Account references Product | 🔗 DB Foreign Key |
| `dim_account` | `branch_key` | `dim_branch` | `branch_key` | Account references Branch | 🔗 DB Foreign Key |
| `dim_account` | `currency_key` | `dim_currency` | `currency_key` | Account references Currency | 🔗 DB Foreign Key |
| `dim_account` | `status_key` | `dim_account_status` | `status_key` | Account references Account Status | 🔗 DB Foreign Key |
| `dim_employee` | `branch_key` | `dim_branch` | `branch_key` | Employee references Branch | 🔗 DB Foreign Key |
| `dim_employee` | `manager_employee_key` | `dim_employee` | `employee_key` | Employee manages Employee | 🔗 DB Foreign Key |
| `dim_campaign` | `channel_key` | `dim_channel` | `channel_key` | Campaign references Channel | 🔗 DB Foreign Key |
| `dim_campaign` | `product_key` | `dim_product` | `product_key` | Campaign references Product | 🔗 DB Foreign Key |
| `fact_account_balance` | `branch_key` | `dim_branch` | `branch_key` | Account Balance Fact references Branch | 🔗 DB Foreign Key |
| `fact_customer_account_relationship` | `relationship_type_key` | `dim_relationship_type` | `relationship_type_key` | Customer Account Relationship references Relationship Type | 🔗 DB Foreign Key |
| `fact_customer_account_relationship` | `end_date_key` | `dim_date` | `date_key` | Customer Account Relationship references Date Dimension | 🔗 DB Foreign Key |
| `fact_process` | `customer_key` | `dim_customer` | `customer_key` | Legal Process references Customer | 🔗 DB Foreign Key |
| `fact_process` | `account_key` | `dim_account` | `account_key` | Legal Process references Account | 🔗 DB Foreign Key |
| `fact_process` | `legal_action_key` | `dim_legal_action` | `legal_action_key` | Legal Process references Legal Action Type | 🔗 DB Foreign Key |
| `fact_process` | `initiated_date_key` | `dim_date` | `date_key` | Legal Process references Date Dimension (initiated) | 🔗 DB Foreign Key |
| `fact_process` | `completed_date_key` | `dim_date` | `date_key` | Legal Process references Date Dimension (completed) | 🔗 DB Foreign Key |
| `fact_process` | `deadline_date_key` | `dim_date` | `date_key` | Legal Process references Date Dimension (deadline) | 🔗 DB Foreign Key |
| `fact_process` | `assignee_employee_key` | `dim_employee` | `employee_key` | Legal Process references Employee (assignee) | 🔗 DB Foreign Key |
| `fact_process` | `law_firm_key` | `dim_law_firm` | `law_firm_key` | Legal Process references Law Firm | 🔗 DB Foreign Key |
| `fact_process_step` | `process_key` | `fact_process` | `process_key` | Process Step references Legal Process | 🔗 DB Foreign Key |
| `fact_process_step` | `step_date_key` | `dim_date` | `date_key` | Process Step references Date Dimension | 🔗 DB Foreign Key |

## Table: `dim_date`

**Business Entity:** Date Dimension

This table provides detailed information about dates, including various formats and categorizations for analytical purposes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `date_key` | Date Key | INT | 20180101, 20180102, 20180103 | A unique key representing each date. |
| `day_name` | Day Name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | Name of the day in Greek. |
| `day_of_month` | Day of Month | SMALLINT | 1, 2, 3 | The numeric representation of the day within the month. |
| `day_of_week` | Day of Week | SMALLINT | 1, 2, 3 | Numeric representation of the day in the week (1 for Monday, 7 for Sunday). |
| `day_of_year` | Day of Year | SMALLINT | 1, 2, 3 | The numeric representation of the day within the year. |
| `fiscal_quarter` | Fiscal Quarter | SMALLINT | 1, 2, 3 | The fiscal quarter to which the date belongs. |
| `fiscal_year` | Fiscal Year | SMALLINT | 2018, 2019, 2020 | The fiscal year to which the date belongs. |
| `full_date` | Full Date | DATE | — | The complete date in a standard format. |
| `holiday_name` | Holiday Name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | Name of the holiday in Greek, if applicable. |
| `is_holiday` | Is Holiday | TINYINT(1) | — | Indicates if the date is a holiday (1 for Yes, 0 for No). |
| `is_weekend` | Is Weekend | TINYINT(1) | 0, 1 | Indicates if the date falls on a weekend (1 for Yes, 0 for No). |
| `month_name` | Month Name | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | Name of the month in Greek. |
| `month_number` | Month Number | SMALLINT | 1, 2, 3 | Numeric representation of the month (1 for January, 12 for December). |
| `quarter` | Quarter | SMALLINT | 1, 2, 3 | Numeric representation of the quarter of the year. |
| `quarter_name` | Quarter Name | VARCHAR(2) | Q1, Q2, Q3 | Abbreviation of the quarter name. |
| `week_of_year` | Week of Year | SMALLINT | 1, 2, 3 | The week number of the year. |
| `year` | Year | SMALLINT | 2018, 2019, 2020 | The year represented as a numeric value. |

## Table: `fact_transaction`

**Business Entity:** Transaction Fact

This table records all transactions that occur, capturing details for analytical reporting.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_key` | Account Key | INT | 1, 2, 3 | Reference to the account involved in the transaction. |
| `amount` | Transaction Amount | DECIMAL(18,2) | — | The amount of money involved in the transaction. |
| `amount_base_currency` | Amount in Base Currency | DECIMAL(18,2) | — | The amount of money in the base currency after conversion, if applicable. |
| `balance_after` | Balance After Transaction | DECIMAL(18,2) | — | The account balance following the transaction. |
| `branch_key` | Branch Key | INT | 55, 57, 21 | Reference to the branch where the transaction took place. |
| `channel_key` | Channel Key | INT | 6, 2, 1 | Reference to the channel through which the transaction was made. |
| `counterparty_account` | Counterparty Account | VARCHAR(40) | GR63311970423580, GR31424496070374, GR31137823725001 | Account number of the counterparty involved in the transaction. |
| `currency_key` | Currency Key | INT | 1, 3, 2 | Reference to the currency used in the transaction. |
| `customer_key` | Customer Key | INT | 1, 2, 3 | Reference to the customer who made the transaction. |
| `date_key` | Date Key | INT | 20250826, 20240716, 20260216 | Reference to the date when the transaction occurred. |
| `exchange_rate` | Exchange Rate | DECIMAL(14,6) | — | The exchange rate applied during the transaction, if applicable. |
| `fee_amount` | Fee Amount | DECIMAL(12,2) | — | The fee charged for the transaction, if applicable. |
| `transaction_id` | Transaction ID | VARCHAR(40) | TXN00000001, TXN00000002, TXN00000003 | A unique identifier for the transaction. |
| `transaction_key` | Transaction Key | BIGINT | 1, 2, 3 | A unique key representing each transaction. |
| `transaction_timestamp` | Transaction Timestamp | DATETIME | — | The date and time when the transaction occurred. |
| `transaction_type_key` | Transaction Type Key | INT | 8, 1, 2 | Reference to the type of transaction (e.g., deposit, withdrawal). |

## Table: `fact_account_balance`

**Business Entity:** Account Balance Fact

This table captures the balance details of accounts over time for reporting and analysis purposes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_key` | Account Key | INT | 1, 2, 3 | Reference to the account for which the balance is recorded. |
| `average_balance` | Average Balance | DECIMAL(18,2) | — | The average balance in the account over the period. |
| `balance_key` | Balance Key | BIGINT | 1, 2, 3 | A unique key representing each balance record. |
| `branch_key` | Branch Key | INT | 55, 57, 21 | Reference to the branch where the account is held. |
| `closing_balance` | Closing Balance | DECIMAL(18,2) | — | The balance in the account at the end of the period. |
| `closing_balance_base` | Closing Balance in Base Currency | DECIMAL(18,2) | — | The closing balance converted to base currency, if applicable. |
| `currency_key` | Currency Key | INT | 1, 3, 2 | Reference to the currency in which the balance is denominated. |
| `customer_key` | Customer Key | INT | 1, 2, 3 | Reference to the customer associated with the account. |
| `date_key` | Date Key | INT | 20240701, 20240801, 20240901 | Reference to the date of the balance record. |
| `interest_accrued` | Interest Accrued | DECIMAL(18,2) | — | The interest accrued on the account balance during the period. |
| `max_balance` | Maximum Balance | DECIMAL(18,2) | — | The maximum balance recorded during the period. |
| `min_balance` | Minimum Balance | DECIMAL(18,2) | — | The minimum balance recorded during the period. |
| `opening_balance` | Opening Balance | DECIMAL(18,2) | — | The balance in the account at the start of the period. |
| `product_key` | Product Key | INT | 1, 5, 13 | Reference to the product associated with the account. |
| `total_credits` | Total Credits | DECIMAL(18,2) | — | The total amount of credits to the account during the period. |
| `total_debits` | Total Debits | DECIMAL(18,2) | — | The total amount of debits from the account during the period. |
| `transaction_count` | Transaction Count | INT | — | The number of transactions recorded for the account during the period. |

## Table: `fact_customer_interaction`

**Business Entity:** Customer Interaction Fact

This table captures interactions with customers, including feedback and inquiries.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `branch_key` | Branch Key | INT | 34, 10, 48 | Foreign key linking to the branch dimension. |
| `campaign_key` | Campaign Key | INT | 71, 74, 29 | Foreign key linking to the campaign dimension. |
| `channel_key` | Channel Key | INT | 1, 2, 6 | Foreign key linking to the channel dimension. |
| `customer_key` | Customer Key | INT | 8399, 7451, 7442 | Foreign key linking to the customer dimension. |
| `date_key` | Date Key | INT | 20250711, 20260413, 20250612 | Foreign key linking to the date dimension. |
| `duration_minutes` | Duration in Minutes | DECIMAL(8,2) | — | Duration of the interaction in minutes. ⚠️ *needs feedback* |
| `employee_key` | Employee Key | INT | 293, 380, 131 | Foreign key linking to the employee dimension. |
| `interaction_id` | Interaction ID | VARCHAR(40) | INT0000001, INT0000002, INT0000003 | Unique identifier for the interaction. |
| `interaction_key` | Interaction Key | BIGINT | 1, 2, 3 | Unique identifier for each customer interaction. |
| `interaction_outcome` | Interaction Outcome | VARCHAR(80) | — | The outcome of the interaction (e.g., resolved, pending). |
| `interaction_subject` | Interaction Subject | VARCHAR(150) | — | The subject of the interaction. |
| `interaction_timestamp` | Interaction Timestamp | DATETIME | — | Timestamp of when the interaction occurred. |
| `interaction_type` | Interaction Type | VARCHAR(40) | — | Type of interaction (e.g., feedback, inquiry). |
| `is_resolved` | Is Resolved | TINYINT(1) | — | Indicates whether the interaction was resolved. |
| `satisfaction_score` | Satisfaction Score | SMALLINT | — | Score reflecting customer satisfaction with the interaction. |

## Table: `fact_campaign_response`

**Business Entity:** Campaign Response

One row per campaign CONTACT of a customer (sent, opened, clicked, converted, unsubscribed). COUNT(*) = number of contacts, not of responses.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `campaign_key` | Campaign Identifier | INT | 1, 2, 3 | Identifier for the campaign that prompted the response, linked to the campaign dimension. |
| `channel_key` | Channel Identifier | INT | 3, 1, 2 | Identifier for the channel through which the response was received, linked to the channel dimension. |
| `converted` | Conversion Status | SMALLINT | 0, 1 | Indicates whether the response resulted in a conversion (1) or not (0). |
| `cost` | Campaign Cost | DECIMAL(18,2) | — | The cost incurred for the campaign associated with the response. |
| `customer_key` | Customer Identifier | INT | 5701, 5519, 7345 | Identifier for the customer who responded to the campaign, linked to the customer dimension. |
| `date_key` | Response Date | INT | 20260401, 20250819, 20250503 | The date when the response was recorded, linked to the date dimension. |
| `product_key` | Product Identifier | INT | 4, 1, 13 | Identifier for the product associated with the campaign response, linked to the product dimension. |
| `responded` | Response Status | SMALLINT | 1, 0 | 1 = the customer responded to the contact, 0 = no response. Number of responses = SUM(responded); response rate = AVG(responded). |
| `response_key` | Response Identifier | BIGINT | 1, 2, 3 | Primary key: one row per campaign contact of a customer. COUNT(*) = number of contacts; the number of responses is SUM(responded). |
| `response_type` | Response Type | VARCHAR(40) | Clicked, Sent, Opened | Outcome of the contact: 'Sent' (no reaction), 'Opened', 'Clicked', 'Converted', 'Unsubscribed'. |
| `revenue_generated` | Revenue Generated | DECIMAL(18,2) | — | The amount of revenue generated from the response, if applicable. |

## Table: `fact_loan_payment`

**Business Entity:** Loan Payment

This table captures details of payments made on loans, including amounts and payment status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_key` | Account Identifier | INT | 6, 17, 21 | Identifier for the account associated with the loan payment, linked to the account dimension. |
| `currency_key` | Currency Identifier | INT | 1, 2, 3 | Identifier for the currency in which the payment was made, linked to the currency dimension. |
| `customer_key` | Customer Identifier | INT | 3, 8, 11 | Identifier for the customer making the loan payment, linked to the customer dimension. |
| `date_key` | Payment Date | INT | 20241201, 20250201, 20260601 | The date when the payment was made, linked to the date dimension. |
| `days_late` | Days Late | INT | 0, 17, 12 | Number of days the payment is late, if applicable. |
| `interest_amount` | Interest Amount | DECIMAL(18,2) | — | The part of the payment that goes towards paying the interest on the loan. |
| `is_late` | Late Payment Indicator | TINYINT(1) | 0, 1 | Indicates whether the payment was made late (1) or on time (0). |
| `loan_payment_key` | Loan Payment Identifier | BIGINT | 1, 2, 3 | Unique identifier for each loan payment entry. |
| `outstanding_balance` | Outstanding Balance | DECIMAL(18,2) | — | The remaining balance on the loan after this payment is made. |
| `payment_amount` | Payment Amount | DECIMAL(18,2) | — | The total amount paid in this transaction. |
| `payment_number` | Payment Number | INT | 1, 2, 3 | Sequence number of the loan payment, indicating the order of payments. |
| `principal_amount` | Principal Amount | DECIMAL(18,2) | — | The part of the payment that goes towards reducing the principal of the loan. |
| `product_key` | Product Identifier | INT | 7, 9, 25 | Identifier for the product associated with the loan payment, linked to the product dimension. |

## Table: `dim_account`

**Business Entity:** Account

This table stores information about accounts, including identifiers and financial details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_close_date` | Account Close Date | DATE | — | The date the account was closed, if applicable. |
| `account_id` | Account ID | VARCHAR(30) | ACC0000001, ACC0000002, ACC0000003 | The unique ID assigned to the account. |
| `account_key` | Account Identifier | INT | 1, 2, 3 | Unique identifier for each account entry. |
| `account_name` | Account Name | VARCHAR(120) | — | The name associated with the account. ⚠️ *needs feedback* |
| `account_number` | Account Number | VARCHAR(40) | GR894044264842936751, GR482878447161081219, GR677335295693789711 | The official number of the account used for transactions. |
| `account_open_date` | Account Open Date | DATE | — | The date the account was opened. |
| `branch_key` | Branch Identifier | INT | 55, 57, 21 | Identifier for the branch where the account is held, linked to the branch dimension. |
| `credit_limit` | Credit Limit | DECIMAL(18,2) | — | The credit limit assigned to the account, if applicable. |
| `currency_key` | Currency Identifier | INT | 1, 3, 2 | Identifier for the currency in which the account is denominated, linked to the currency dimension. |
| `iban` | IBAN | VARCHAR(34) | GR2636173050973545565, GR3497466814309063552, GR1836133584464021701 | International Bank Account Number for the account. |
| `interest_rate` | Interest Rate | DECIMAL(7,4) | — | The interest rate applicable to the account. |
| `is_joint_account` | Joint Account Indicator | TINYINT(1) | 0, 1 | Indicates whether the account is a joint account (1) or individual (0). |
| `overdraft_limit` | Overdraft Limit | DECIMAL(18,2) | — | The overdraft limit for the account, if applicable. |
| `product_key` | Product Identifier | INT | 1, 5, 13 | Identifier for the product associated with the account, linked to the product dimension. |
| `scd_effective_date` | Effective Date | DATE | — | The date when the current record became effective for SCD purposes. |
| `scd_end_date` | End Date | DATE | — | The date when the current record was superseded for SCD purposes. |
| `scd_is_current` | Current Record Indicator | TINYINT(1) | 1 | Indicates whether this record is the current version in SCD management. |
| `scd_version` | SCD Version | INT | 1 | Version number for the SCD record. |
| `status_key` | Account Status Identifier | INT | 1, 4, 2 | Identifier for the current status of the account, linked to the account status dimension. |

## Table: `dim_customer`

**Business Entity:** Customer

This table contains customer details, including personal and demographic information.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `company_name` | Company Name | VARCHAR(150) | Παπατρέχας-Νικολάου, Ξηροδήμα, Μπαλλή και Μακαριάδης, Κουτσουλής-Φωτογλίδης | The name of the company for corporate customers. |
| `customer_id` | Customer ID | VARCHAR(30) | CUST000001, CUST000002, CUST000003 | The unique ID assigned to the customer. |
| `customer_key` | Customer Identifier | INT | 1, 2, 3 | Unique identifier for each customer entry. |
| `customer_type` | Customer Type | VARCHAR(20) | Individual, Corporate | Type of customer (e.g., Individual, Corporate). |
| `date_of_birth` | Date of Birth | DATE | — | The date of birth of the customer. |
| `education_level` | Education Level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | The highest level of education attained by the customer. |
| `email` | Email Address | VARCHAR(120) | agathi.charisiadis@example.com, zfountzoulas@example.com, platon94@example.org | The email address of the customer. |
| `first_name` | First Name | VARCHAR(60) | Ευαγγελία, Βάγια, Τριαντάφυλλος | The customer's first name. |
| `full_name` | Full Name | VARCHAR(120) | Ευαγγελία Ευταξιάς, Βάγια Ντότης, Τριαντάφυλλος Πετσιά | The full name of the customer, combining first and last names. |
| `gender` | Gender | VARCHAR(10) | F, M | The gender of the customer. |
| `geography_key` | Geography Identifier | INT | 134, 4149, 573 | Identifier for the geographical location of the customer, linked to the geography dimension. |
| `income_bracket` | Income Bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | The income bracket of the customer. |
| `is_active` | Active Status | TINYINT(1) | 1 | Indicates whether the customer is currently active. |
| `kyc_status` | KYC Status | VARCHAR(20) | Verified, Expired, Pending | The status of the customer's Know Your Customer (KYC) verification. |
| `last_name` | Last Name | VARCHAR(60) | Ευταξιάς, Ντότης, Πετσιά | The customer's last name. |
| `marital_status` | Marital Status | VARCHAR(20) | Married, Single, Widowed | The marital status of the customer. |
| `marketing_consent` | Marketing Consent | TINYINT(1) | 0, 1 | Indicates whether the customer has consented to receive marketing communications. |
| `mobile` | Mobile Number | VARCHAR(30) | (+30) 6988 619045, 2660 357209, 6937 692 390 | The mobile phone number of the customer. |
| `national_id` | National ID | VARCHAR(20) | 801543651, 731689620, 635496173 | The national identification number of the customer. |
| `nationality` | Nationality | VARCHAR(50) | Ελληνική | The nationality of the customer. |
| `occupation` | Occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | The occupation of the customer. |
| `onboarding_date` | Onboarding Date | DATE | — | The date the customer was onboarded. |
| `phone` | Phone Number | VARCHAR(30) | 2040352731, (+30) 2819 474473, 2922061611 | The phone number of the customer. |
| `preferred_channel` | Preferred Channel | VARCHAR(30) | WEB, CALL, RM | The channel preferred by the customer for interactions. |
| `preferred_language` | Preferred Language | VARCHAR(20) | el | The language preferred by the customer for communications. |
| `risk_profile` | Risk Profile | VARCHAR(20) | Low, High, Medium | The risk profile category assigned to the customer. |
| `scd_effective_date` | Effective Date | DATE | — | The date when the current record became effective for SCD purposes. |
| `scd_end_date` | End Date | DATE | — | The date when the current record was superseded for SCD purposes. |
| `scd_is_current` | Current Record Indicator | TINYINT(1) | 1 | Indicates whether this record is the current version in SCD management. |
| `scd_version` | SCD Version | INT | 1 | Version number for the SCD record. |
| `segment_key` | Segment Identifier | INT | 4, 3, 2 | Identifier for the customer segment to which the customer belongs, linked to the customer segment dimension. |
| `tax_id` | Tax ID | VARCHAR(20) | 537296784, 234228320, 126729712 | The tax identification number of the customer. |

## Table: `dim_transaction_type`

**Business Entity:** Transaction Type

This table stores different types of financial transactions that can occur within the system.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `description` | Transaction Description | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | A detailed description of the transaction type in Greek. |
| `transaction_category` | Transaction Category | VARCHAR(10) | Credit, Debit | The category indicating whether the transaction is a credit or debit. |
| `transaction_type_code` | Transaction Type Code | VARCHAR(20) | DEP, WD, TRF_IN | A short code representing the transaction type (e.g., deposit, withdrawal, transfer in). |
| `transaction_type_key` | Transaction Type Key | INT | 1, 2, 3 | A unique identifier for each transaction type. |
| `transaction_type_name` | Transaction Type Name | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | The full name for the transaction type in Greek. |

## Table: `dim_channel`

**Business Entity:** Channel

This table contains information about different channels through which transactions can be conducted.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `channel_category` | Channel Category | VARCHAR(30) | Physical, Digital, Assisted | The category of the channel indicating its type (e.g., physical, digital, assisted). |
| `channel_code` | Channel Code | VARCHAR(20) | BR, ATM, MOBILE | A short code representing the channel (e.g., BR for branch, ATM, MOBILE) |
| `channel_key` | Channel Key | INT | 1, 2, 3 | A unique identifier for each channel. |
| `channel_name` | Channel Name | VARCHAR(50) | Κατάστημα, ATM, Mobile App | The full name of the channel in Greek. |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates whether the channel is currently active (1) or not (0). |

## Table: `dim_branch`

**Business Entity:** Branch

This table contains information about the branches of the organization.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `branch_code` | Branch Code | VARCHAR(30) | B-2001, B-2002, B-2003 | A code assigned to each branch for internal identification. |
| `branch_id` | Branch ID | VARCHAR(30) | BR0001, BR0002, BR0003 | A unique identifier for the branch, used in business operations. |
| `branch_key` | Branch Key | INT | 1, 2, 3 | A unique identifier for each branch. |
| `branch_name` | Branch Name | VARCHAR(100) | Κατάστημα Αθήνα 1, Κατάστημα Ηράκλειο 2, Κατάστημα Θεσσαλονίκη 3 | The full name of the branch in Greek. |
| `branch_type` | Branch Type | VARCHAR(30) | Digital, Sub, Main | The type of branch, indicating its category (e.g., main, sub, digital). |
| `geography_key` | Geography Key | INT | 34, 57, 104 | A foreign key referencing the geographical location of the branch. |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates whether the branch is currently active (1) or not (0). |
| `opening_date` | Opening Date | DATE | — | The date when the branch was opened. |
| `phone` | Phone Number | VARCHAR(30) | +302862584202, 2420442299, 2107244014 | The contact phone number for the branch. |

## Table: `dim_currency`

**Business Entity:** Currency

This table holds information about various currencies used in transactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `currency_code` | Currency Code | CHAR(3) | EUR, USD, GBP | The three-letter code representing the currency. |
| `currency_key` | Currency Key | INT | 1, 2, 3 | A unique identifier for each currency. |
| `currency_name` | Currency Name | VARCHAR(50) | Ευρώ, Δολάριο ΗΠΑ, Λίρα Αγγλίας | The full name of the currency in Greek. |
| `currency_symbol` | Currency Symbol | VARCHAR(5) | €, $, £ | The symbol representing the currency (e.g., €, $, £). |
| `is_base_currency` | Is Base Currency | TINYINT(1) | 1, 0 | Indicates whether this currency is the base currency (1) or not (0). |

## Table: `dim_product`

**Business Entity:** Product

This table contains detailed information about various products offered by the organization.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `annual_fee` | Annual Fee | DECIMAL(12,2) | — | The annual fee charged for maintaining the account. |
| `base_interest_rate` | Base Interest Rate | DECIMAL(7,4) | — | The base interest rate applicable to the product. |
| `description` | Description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the product. |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates whether the product is currently active. |
| `launch_date` | Launch Date | DATE | — | The date when the product was launched. |
| `min_balance` | Minimum Balance | DECIMAL(18,2) | — | The minimum balance required to maintain the account. |
| `monthly_fee` | Monthly Fee | DECIMAL(12,2) | — | The monthly fee charged for maintaining the account. |
| `product_category` | Product Category | VARCHAR(50) | Deposit, Loan, Card | Category to which the product belongs. |
| `product_code` | Product Code | VARCHAR(30) | P-1001, P-1002, P-1003 | Code used to represent the product. |
| `product_id` | Product ID | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | Identifier for the product used in external systems. |
| `product_key` | Product Key | INT | 1, 2, 3 | Unique identifier for each product. |
| `product_name` | Product Name | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | The name of the product. |
| `product_subcategory` | Product Subcategory | VARCHAR(50) | Savings, Current, Term Deposit | Subcategory within the product category. |
| `product_type` | Product Type | VARCHAR(50) | Savings Account, Current Account, Term Deposit | The specific type of product. |

## Table: `dim_employee`

**Business Entity:** Employee

This table stores information about employees within the organization.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `branch_key` | Branch Key | INT | 36, 23, 60 | Identifier for the branch where the employee works. |
| `department` | Department | VARCHAR(80) | Private Banking, Retail Banking, Credit | Department in which the employee works. |
| `email` | Email | VARCHAR(120) | ipapaeuaggelou@example.org, rousianos.zampeta@example.com, zidianakis.polyvios@example.com | Email address of the employee. |
| `employee_id` | Employee ID | VARCHAR(30) | EMP00001, EMP00002, EMP00003 | Identifier for the employee used in external systems. |
| `employee_key` | Employee Key | INT | 1, 2, 3 | Unique identifier for each employee. |
| `first_name` | First Name | VARCHAR(60) | Άννα, Λογοθέτης, Σωφρονία | First name of the employee. |
| `full_name` | Full Name | VARCHAR(120) | Άννα Καρανίκας, Λογοθέτης Σαουλίδης, Σωφρονία Ψυχιάς | Full name of the employee. |
| `hire_date` | Hire Date | DATE | — | The date the employee was hired. |
| `is_active` | Is Active | TINYINT(1) | 1, 0 | Indicates whether the employee is currently active. |
| `job_title` | Job Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | The job title of the employee. |
| `last_name` | Last Name | VARCHAR(60) | Καρανίκας, Σαουλίδης, Ψυχιάς | Last name of the employee. |
| `manager_employee_key` | Manager Employee Key | INT | 194, 343, 169 | Identifier for the employee's manager. |
| `phone` | Phone | VARCHAR(30) | +30 6992 753481, 2550 025 717, 210 1445696 | Phone number of the employee. |
| `role` | Role | VARCHAR(60) | Private Banker, Relationship Manager, Loan Officer | Role of the employee within the organization. |
| `scd_effective_date` | SCD Effective Date | DATE | — | The date from which the current employee record is effective. |
| `scd_end_date` | SCD End Date | DATE | — | The date until which the current employee record is valid. |
| `scd_is_current` | SCD Is Current | TINYINT(1) | 1 | Indicates if this is the current employee record. |
| `scd_version` | SCD Version | INT | 1 | Version number of the slowly changing dimension record. |
| `termination_date` | Termination Date | DATE | — | The date the employee was terminated. |

## Table: `dim_campaign`

**Business Entity:** Campaign

This table contains information about marketing campaigns conducted by the organization.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `budget` | Budget | DECIMAL(18,2) | — | Budget allocated for the campaign. |
| `campaign_id` | Campaign ID | VARCHAR(30) | CMP0001, CMP0002, CMP0003 | Identifier for the campaign used in external systems. |
| `campaign_key` | Campaign Key | INT | 1, 2, 3 | Unique identifier for each campaign. |
| `campaign_name` | Campaign Name | VARCHAR(120) | Καμπάνια Απόκτηση νέων πελατών #1, Καμπάνια Προώθηση πιστωτικών καρτών #2, Καμπάνια Προώθηση στεγαστικών δανείων #3 | The name of the campaign. |
| `campaign_type` | Campaign Type | VARCHAR(40) | Email, Outbound Call, Direct Mail | The type of campaign. |
| `channel_key` | Channel Key | INT | 3, 1, 2 | Identifier for the channel used in the campaign. |
| `end_date` | End Date | DATE | — | The end date of the campaign. |
| `is_active` | Is Active | TINYINT(1) | 0, 1 | Indicates whether the campaign is currently active. |
| `objective` | Objective | VARCHAR(120) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | The main objective of the campaign. |
| `product_key` | Product Key | INT | 4, 1, 13 | Identifier for the product promoted in the campaign. |
| `start_date` | Start Date | DATE | — | The start date of the campaign. |
| `target_segment` | Target Segment | VARCHAR(50) | MASS_AFF, AFFLUENT, MASS | Segment of customers targeted by the campaign. |

## Table: `dim_account_status`

**Business Entity:** Account Status

This table stores the status information for different accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `is_active_status` | Is Active Status | TINYINT(1) | 1, 0 | Indicates if the status is currently active. |
| `status_code` | Status Code | VARCHAR(20) | ACT, DORM, FROZEN | Code representing the status. |
| `status_description` | Status Description | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | Description of the status. |
| `status_key` | Status Key | INT | 1, 2, 3 | Unique identifier for each status. |
| `status_name` | Status Name | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | The name of the status. |

## Table: `fact_customer_account_relationship`

**Business Entity:** Customer Account Relationship

This table captures the relationships between customers and their accounts, including ownership details and relationship types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_key` | Account Key | INT | 1, 2, 3 | Identifier linking to the account involved in the relationship. |
| `customer_key` | Customer Key | INT | 1, 5717, 2 | Identifier linking to the customer involved in the relationship. |
| `end_date_key` | End Date Key | INT | — | The date when the relationship ended, if applicable, stored as an integer in YYYYMMDD format. ⚠️ *needs feedback* |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates whether the relationship is currently active (1 = Yes, 0 = No). |
| `is_primary` | Is Primary | TINYINT(1) | 1, 0 | Indicates whether this relationship is the primary one for the customer (1 = Yes, 0 = No). |
| `ownership_percentage` | Ownership Percentage | DECIMAL(5,2) | — | The percentage of ownership the customer has in the account. |
| `relationship_key` | Relationship Key | BIGINT | 1, 2, 3 | Unique identifier for each customer-account relationship record. |
| `relationship_type_key` | Relationship Type Key | INT | 1, 2 | Identifier linking to the type of relationship (e.g., primary or joint). |
| `start_date_key` | Start Date Key | INT | 20210913, 20210502, 20180825 | The date when the relationship started, stored as an integer in YYYYMMDD format. |

## Table: `dim_customer_segment`

**Business Entity:** Customer Segment

This table categorizes customers into different segments based on their financial behavior and relationship values.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `max_relationship_value` | Maximum Relationship Value | DECIMAL(18,2) | — | The maximum value of the relationship for customers in this segment. |
| `min_relationship_value` | Minimum Relationship Value | DECIMAL(18,2) | — | The minimum value of the relationship required to be in this segment. |
| `segment_code` | Segment Code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | A code representing the segment category. |
| `segment_description` | Segment Description | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | A detailed description of what characterizes this customer segment. |
| `segment_key` | Segment Key | INT | 1, 2, 3 | Unique identifier for each customer segment. |
| `segment_name` | Segment Name | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | The human-readable name of the customer segment. |
| `tier_level` | Tier Level | SMALLINT | 1, 2, 3 | The tier level of the segment, indicating its rank or priority. |

## Table: `dim_geography`

**Business Entity:** Geography

This table holds geographical data about various locations, including addresses and geographical coordinates.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `address_line` | Address Line | VARCHAR(150) | Λεωφόρος Λάμπου Μύλων 32, Πάρ. Κερκυραίων 838, Μεσοποταμιάς 2 | The street address of the location. |
| `city` | City | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | The city where the geographical location is situated. |
| `continent` | Continent | VARCHAR(30) | Europe | The continent where the geographical location is situated. |
| `country` | Country | VARCHAR(80) | Ελλάδα | The country of the geographical location. |
| `country_code` | Country Code | CHAR(2) | GR | The ISO code for the country. |
| `geography_key` | Geography Key | INT | 1, 2, 3 | Unique identifier for each geographical record. |
| `latitude` | Latitude | DECIMAL(9,6) | — | The latitude coordinate of the geographical location. |
| `longitude` | Longitude | DECIMAL(9,6) | — | The longitude coordinate of the geographical location. |
| `postal_code` | Postal Code | VARCHAR(15) | 819 60, ΤΚ 379 40, 51161 | The postal code for the address provided. |
| `region` | Region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | The region where the geographical location is situated. |

## Table: `dim_relationship_type`

**Business Entity:** Relationship Type

This table defines various types of relationships that can exist between customers and accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `description` | Description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | A detailed description of the relationship type. |
| `relationship_type_code` | Relationship Type Code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | A code representing the type of relationship. |
| `relationship_type_key` | Relationship Type Key | INT | 1, 2, 3 | Unique identifier for each relationship type. |
| `relationship_type_name` | Relationship Type Name | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | The human-readable name of the relationship type. |

## Table: `dim_legal_action`

**Business Entity:** Legal Action Type

Catalogue of the legal actions the bank can take against a debtor, with the level each action applies to (the customer as a person/company, or one specific account) and its category.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `action_category` | Action Category | VARCHAR(40) | Εξωδικαστική, Δικαστική, Αναγκαστική εκτέλεση | Stage of the debt-recovery path: 'Εξωδικαστική' (out-of-court), 'Δικαστική' (court), 'Αναγκαστική εκτέλεση' (enforcement). |
| `action_code` | Action Code | VARCHAR(30) | AUCTION, CONTRACT_TERMINATION, EXTRAJUDICIAL_NOTICE | Short code of the legal action, e.g. PAYMENT_ORDER, AUCTION. |
| `action_name` | Legal Action Name | VARCHAR(80) | Εξώδικη όχληση, Καταγγελία σύμβασης, Διαταγή πληρωμής | Name of the legal action in Greek, e.g. 'Διαταγή πληρωμής' (payment order), 'Πλειστηριασμός' (auction), 'Έρευνα ακίνητης περιουσίας' (property search). Use it to group processes by action. |
| `is_active` | Is Active | TINYINT(1) | 1 | 1 = the action type is in use. All action types are active. |
| `legal_action_key` | Legal Action Key | INT | — | Unique identifier of the legal action type (primary key). |
| `target_level` | Target Level | VARCHAR(20) | Account, Customer | What the action is taken on: 'Customer' (the debtor, e.g. property search, auction) or 'Account' (one account of the debtor, e.g. payment order). Account-level processes carry an account key. |
| `typical_duration_days` | Typical Duration (days) | SMALLINT | 15, 20, 90 | Usual number of days from start to completion of this action; reference value, not a measure of a process. |

## Table: `dim_law_firm`

**Business Entity:** Law Firm

External law firms that run the bank's legal actions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `city` | Law Firm City | VARCHAR(60) | Αθήνα, Θεσσαλονίκη, Πάτρα | City where the law firm is based. |
| `firm_code` | Law Firm Code | VARCHAR(20) | LF01, LF02, LF03 | Short code of the law firm. |
| `firm_name` | Law Firm Name | VARCHAR(120) | Παπαδόπουλος & Συνεργάτες Δικηγορική Εταιρεία, Γεωργίου - Νικολάου Δικηγορική Εταιρεία, Κωνσταντίνου Legal | Name of the law firm that runs the process. |
| `is_active` | Is Active | TINYINT(1) | 1 | 1 = the firm currently works with the bank. All firms are active. |
| `law_firm_key` | Law Firm Key | INT | — | Unique identifier of the law firm (primary key). |

## Table: `fact_process`

**Business Entity:** Legal Process

One row per legal action (process) taken against a customer, or against one of the customer's accounts, with its status, outcome, dates, assignee, law firm and cost.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_key` | Account Key | INT | 402, 405, 488 | The account the process is taken on (FK to dim_account). Filled ONLY for account-level actions (dim_legal_action.target_level = 'Account'); NULL for actions taken on the customer. |
| `assignee_employee_key` | Assignee Employee Key | INT | 246, 218, 398 | Bank employee responsible for the process (FK to dim_employee). |
| `completed_date_key` | Completed Date | INT | 20251005, 20251105, 20250616 | Date the process was carried out / completed (FK to dim_date). Filled only when process_status = 'Closed'; NULL for open and cancelled processes. |
| `cost_amount` | Legal Cost (EUR) | DECIMAL(12,2) | 117.32, 52.18, 189.22 | Legal cost of the process in euros so far (lawyer fees, court and bailiff expenses). Additive: SUM for the total legal cost, AVG for the average cost per process. |
| `customer_key` | Customer Key | INT | 3423, 3471, 2736 | The customer the process concerns (FK to dim_customer). Always filled, for customer- and account-level actions. |
| `deadline_date_key` | Deadline Date | INT | 20260621, 20241210, 20250315 | Deadline of the process (FK to dim_date). A closed process is overdue when completed_date_key > deadline_date_key. |
| `initiated_date_key` | Initiated Date | INT | 20250618, 20241122, 20250227 | Date the process started (FK to dim_date, YYYYMMDD integer). Use it for trends of new processes. |
| `law_firm_key` | Law Firm Key | INT | — | Law firm that runs the process (FK to dim_law_firm). |
| `legal_action_key` | Legal Action Key | INT | — | The type of legal action (FK to dim_legal_action). |
| `process_id` | Process ID | VARCHAR(20) | PRC-000001, PRC-000002, PRC-000003 | Unique business code of the process, e.g. PRC-000123. |
| `process_key` | Process Key | BIGINT | — | Primary key — one row per legal process. COUNT(*) = number of legal processes. |
| `process_outcome` | Process Outcome | VARCHAR(80) | Επιδόθηκε, Ρύθμιση οφειλής, Δεν εντοπίστηκε περιουσία | Result of the process in Greek; every process has one, depending on the action and on what happened, e.g. 'Επιδόθηκε' (served), 'Εκδόθηκε' (order issued), 'Κατακυρώθηκε' (auction sold), 'Ρύθμιση οφειλής' (debt settled). Open processes have 'Σε εξέλιξη' (in progress); cancelled ones the cancellation reason. |
| `process_status` | Process Status | VARCHAR(20) | Closed, Cancelled, Open | State of the process: 'Open' (in progress), 'Closed' (completed), 'Cancelled'. |

## Table: `fact_process_step`

**Business Entity:** Legal Process Step

One row per step of a legal process; a process has several steps, a step belongs to one process.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `is_completed` | Is Step Completed | TINYINT(1) | 1, 0 | 1 = the step has been carried out, 0 = still pending. Steps carry no outcome; the outcome is on the process. |
| `process_key` | Process Key | BIGINT | — | The process the step belongs to (FK to fact_process). Use COUNT(DISTINCT process_key) to count processes. |
| `step_action` | Step Action | VARCHAR(80) | Σύνταξη εξωδίκου, Επίδοση με δικαστικό επιμελητή, Παρακολούθηση προθεσμίας | Name of the step in Greek, e.g. 'Κατάθεση στο δικαστήριο' (filing in court), 'Επίδοση στον οφειλέτη' (service on the debtor). |
| `step_date_key` | Step Date | INT | 20260621, 20251128, 20241122 | Date the step took place, or its planned date when it is not completed yet (FK to dim_date). |
| `step_key` | Step Key | BIGINT | — | Primary key — one row per step of a legal process. COUNT(*) = number of steps (not of processes). |
| `step_number` | Step Number | SMALLINT | 1, 2, 3 | Order of the step within its process, starting at 1. |
