# Database Documentation

## Overview

The database schema is designed to support the banking and financial services domain by capturing and analyzing various aspects of customer interactions, transactions, and account management. It comprises a structured set of dimension and fact tables, where dimension tables provide descriptive attributes related to customers, accounts, products, and campaigns, while fact tables record quantitative transactional data and account snapshots. This architecture enables effective historical tracking of changes, comprehensive reporting, and in-depth analysis of customer behavior and business performance, facilitating informed decision-making and strategic planning within the organization.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `fact_transaction_2` | `column_3` | `dim_date_2` | `column_1` | Transaction references Date Dimension | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_8` | `dim_branch_2` | `column_1` | Transaction references Branch Dimension | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_5` | `dim_customer_2` | `column_1` | Transaction references Customer Dimension | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_4` | `dim_account_2` | `column_1` | Transaction references Account Dimension | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_9` | `dim_currency_2` | `column_1` | Transaction references Currency Dimension | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_7` | `dim_channel_2` | `column_1` | Transaction references Channel Dimension | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_6` | `dim_transaction_type_2` | `column_1` | Transaction references Transaction Type Dimension | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_2` | `dim_date_2` | `column_1` | Account Balance Snapshot references Date Dimension | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_6` | `dim_branch_2` | `column_1` | Account Balance Snapshot references Branch Dimension | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_4` | `dim_customer_2` | `column_1` | Account Balance Snapshot references Customer Dimension | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_3` | `dim_account_2` | `column_1` | Account Balance Snapshot references Account Dimension | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_7` | `dim_currency_2` | `column_1` | Account Balance Snapshot references Currency Dimension | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_5` | `dim_product_2` | `column_1` | Account Balance Snapshot references Product Dimension | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_2` | `dim_customer_2` | `column_1` | Customer Account Relationship references Customer Dimension | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_3` | `dim_account_2` | `column_1` | Customer Account Relationship references Account Dimension | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_6` | `dim_date_2` | `column_1` | Customer Account Relationship references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_5` | `dim_date_2` | `column_1` | Customer Account Relationship references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_4` | `dim_relationship_type_2` | `column_1` | Customer Account Relationship references Relationship Type Dimension | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_3` | `dim_date_2` | `column_1` | Customer Interaction references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_7` | `dim_branch_2` | `column_1` | Customer Interaction references Branch | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_5` | `dim_employee_2` | `column_1` | Customer Interaction references Employee | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_4` | `dim_customer_2` | `column_1` | Customer Interaction references Customer | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_8` | `dim_campaign_2` | `column_1` | Customer Interaction references Campaign | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_6` | `dim_channel_2` | `column_1` | Customer Interaction references Channel | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_2` | `dim_date_2` | `column_1` | Campaign Response references Date Dimension | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_3` | `dim_customer_2` | `column_1` | Campaign Response references Customer | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_4` | `dim_campaign_2` | `column_1` | Campaign Response references Campaign | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_5` | `dim_channel_2` | `column_1` | Campaign Response references Channel | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_6` | `dim_product_2` | `column_1` | Campaign Response references Product | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_2` | `dim_date_2` | `column_1` | Loan Payment references Date Dimension | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_4` | `dim_customer_2` | `column_1` | Loan Payment references Customer | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_3` | `dim_account_2` | `column_1` | Loan Payment references Account | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_6` | `dim_currency_2` | `column_1` | Loan Payment references Currency | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_5` | `dim_product_2` | `column_1` | Loan Payment references Product | 🔗 DB Foreign Key |
| `dim_branch_2` | `column_6` | `dim_geography_2` | `column_1` | Branch references Geography | 🔗 DB Foreign Key |
| `dim_customer_2` | `column_21` | `dim_geography_2` | `column_1` | Customer references Geography | 🔗 DB Foreign Key |
| `dim_customer_2` | `column_20` | `dim_customer_segment_2` | `column_1` | Customer references Customer Segment | 🔗 DB Foreign Key |
| `dim_account_2` | `column_7` | `dim_branch_2` | `column_1` | Account references Branch | 🔗 DB Foreign Key |
| `dim_account_2` | `column_8` | `dim_currency_2` | `column_1` | Account references Currency | 🔗 DB Foreign Key |
| `dim_account_2` | `column_9` | `dim_account_status_2` | `column_1` | Account references Account Status | 🔗 DB Foreign Key |
| `dim_account_2` | `column_6` | `dim_product_2` | `column_1` | Account references Product | 🔗 DB Foreign Key |
| `dim_employee_2` | `column_10` | `dim_employee_2` | `column_1` | Employee supervises Employee | 🔗 DB Foreign Key |
| `dim_employee_2` | `column_9` | `dim_branch_2` | `column_1` | Employee works at Branch | 🔗 DB Foreign Key |
| `dim_campaign_2` | `column_5` | `dim_channel_2` | `column_1` | Campaign references Channel | 🔗 DB Foreign Key |
| `dim_campaign_2` | `column_6` | `dim_product_2` | `column_1` | Campaign references Product | 🔗 DB Foreign Key |

## Table: `dim_date_2`

**Business Entity:** Date Dimension

This table stores various date-related attributes, including day of the week, month, year, and special events.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | date | INT | 20180101, 20180102, 20180103 | A date in YYYYMMDD format. |
| `column_2` | date_range | DATE | — | Range of dates available in the dimension, from 2018 to 2026. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_3` | day_of_week | SMALLINT | 1, 2, 3 | Numeric representation of the day of the week (1=Monday, 7=Sunday). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_4` | day_name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | Name of the day in Greek. |
| `column_5` | day_of_month | SMALLINT | 1, 2, 3 | Numeric representation of the day of the month. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_6` | day_of_year | SMALLINT | 1, 2, 3 | Numeric representation of the day of the year (1-366). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_7` | week_of_year | SMALLINT | 1, 2, 3 | Numeric representation of the week of the year (1-53). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | month_number | SMALLINT | 1, 2, 3 | Numeric representation of the month (1=January, 12=December). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | month_name | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | Name of the month in Greek. |
| `column_10` | quarter_number | SMALLINT | 1, 2, 3 | The quarter of the year (1-4). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | quarter_name | VARCHAR(2) | Q1, Q2, Q3 | Name of the quarter (e.g., Q1, Q2). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | year | SMALLINT | 2018, 2019, 2020 | The year in YYYY format. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | is_holiday | TINYINT(1) | 0, 1 | Indicator if the date is a holiday (0=False, 1=True). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | is_weekend | TINYINT(1) | 1, 0 | Indicator if the date falls on a weekend (0=False, 1=True). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | holiday_name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | The name of the holiday (in Greek) if the date is a holiday. |
| `column_16` | event_year | SMALLINT | 2018, 2019, 2020 | Year of the special event in YYYY format. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | event_id | SMALLINT | 1, 2, 3 | Identifier for special events on the date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_transaction_2`

**Business Entity:** Transaction

Stores transactional data, capturing details of each transaction made by customers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | transaction_id | BIGINT | 357, 2842, 3601 | Unique identifier for each transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | transaction_code | VARCHAR(40) | TXN99999999, TXN99999999, TXN99999999 | A unique code assigned to the transaction. |
| `column_3` | transaction_date_id | INT | — | Foreign key referencing the date of the transaction. |
| `column_4` | account_id | INT | — | Foreign key referencing the account involved in the transaction. |
| `column_5` | customer_id | INT | — | Foreign key referencing the customer involved in the transaction. |
| `column_6` | transaction_type_id | INT | — | Foreign key referencing the type of transaction. |
| `column_7` | channel_id | INT | — | Foreign key referencing the channel through which the transaction occurred. |
| `column_8` | branch_id | INT | — | Foreign key referencing the branch associated with the transaction. |
| `column_9` | currency_id | INT | — | Foreign key referencing the currency used in the transaction. |
| `column_10` | transaction_amount | VARCHAR(40) | — | The total amount of the transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | fee_amount | DECIMAL(18,2) | — | The fee associated with the transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | discount_amount | DECIMAL(18,2) | — | The discount applied to the transaction, if any. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | tax_amount | DECIMAL(12,2) | — | The tax amount applied to the transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | total_amount | DECIMAL(14,6) | — | Total amount after applying fees and discounts. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | transaction_timestamp | DECIMAL(18,2) | — | The exact date and time when the transaction occurred. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | transaction_end_date | DATETIME | — | The date when the transaction is no longer valid. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_account_balance_2`

**Business Entity:** Account Balance Snapshot

This fact table stores periodic snapshots of account balances for various accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | snapshot_id | BIGINT | 1, 2, 3 | Unique identifier for the account balance snapshot. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | snapshot_date_id | INT | — | Foreign key referencing the date of the balance snapshot. |
| `column_3` | account_id | INT | — | Foreign key referencing the account for which the balance is recorded. |
| `column_4` | customer_id | INT | — | Foreign key referencing the customer associated with the account. |
| `column_5` | product_id | INT | — | Foreign key referencing the product associated with the account. |
| `column_6` | branch_id | INT | — | Foreign key referencing the branch associated with the account. |
| `column_7` | currency_id | INT | — | Foreign key referencing the currency of the balance snapshot. |
| `column_8` | balance_amount | DECIMAL(18,2) | — | The recorded balance amount for the account at the snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | previous_balance | DECIMAL(18,2) | — | The previous balance of the account before the snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | minimum_balance | DECIMAL(18,2) | — | The minimum balance recorded for the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | maximum_balance | DECIMAL(18,2) | — | The maximum balance recorded for the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | average_balance | DECIMAL(18,2) | — | The average balance of the account over the period. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | outstanding_balance | DECIMAL(18,2) | — | The outstanding balance of the account at the snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | credit_limit | DECIMAL(18,2) | — | The credit limit set for the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | transaction_count | INT | 7, 18, 31 | The number of transactions associated with the account during the period. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | average_transaction_amount | DECIMAL(18,2) | — | The average amount of transactions associated with the account during the period. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | balance_snapshot_amount | DECIMAL(18,2) | — | The amount of the balance snapshot recorded. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_customer_account_relationship_2`

**Business Entity:** Customer Account Relationship

This fact table captures the relationships between customers and their accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | relationship_id | BIGINT | 1, 3, 4 | Unique identifier for each customer-account relationship. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | customer_id | INT | — | Foreign key referencing the customer involved in the relationship. |
| `column_3` | account_id | INT | — | Foreign key referencing the account involved in the relationship. |
| `column_4` | relationship_type_id | INT | — | Foreign key referencing the type of relationship between the customer and the account. |
| `column_5` | start_date_id | INT | — | Foreign key referencing the start date of the relationship. |
| `column_6` | end_date_id | INT | — | Foreign key referencing the end date of the relationship (if applicable). |
| `column_7` | relationship_strength | DECIMAL(5,2) | — | A score representing the strength of the customer-account relationship. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | is_active | TINYINT(1) | 1, 0 | Indicator if the relationship is currently active (0=False, 1=True). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | relationship_version | TINYINT(1) | 1 | Version of the relationship record for historical tracking. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_branch_2`

**Business Entity:** Branch

This table stores information about different branches of the organization, including their identifiers and locations.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | branch_id | INT | 29, 33, 60 | Unique identifier for each branch. |
| `column_2` | branch_code | VARCHAR(30) | BR9999, BR9999, BR9999 | Unique code assigned to each branch. |
| `column_3` | branch_alternative_code | VARCHAR(30) | B-9999, B-9999, B-9999 | Alternative code for the branch used in other contexts. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_4` | branch_name | VARCHAR(100) | Κατάστημα Aaaaa 9, Κατάστημα Aaaaaaaa 9, Κατάστημα Aaaaaaaaaaa 9 | The name of the branch, usually indicating its location or function. |
| `column_5` | branch_type | VARCHAR(30) | Digital, Sub, Main | Type of the branch (e.g., Digital, Sub-branch, Main branch). |
| `column_6` | geography_id | INT | — | Foreign key to the geography dimension indicating the location of the branch. |
| `column_7` | contact_number | VARCHAR(30) | +999999999999, 9999999999, 9999999999 | Contact phone number of the branch. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | established_date | DATE | 1995-10-06, 2022-11-02 | The date when the branch was established. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | is_active | TINYINT(1) | 1 | Indicates if the branch is currently active (1 for yes, 0 for no). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_customer_interaction_2`

**Business Entity:** Customer Interaction

Stores interactions with customers, including feedback and updates related to their accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | interaction_id | BIGINT | 429, 618, 742 | Unique identifier for each customer interaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | customer_id | VARCHAR(40) | INT9999999, INT9999999, INT9999999 | Identifier for the customer involved in the interaction. |
| `column_3` | interaction_date_id | INT | — | Date of the customer interaction, referencing the Date Dimension. |
| `column_4` | customer_id | INT | — | Identifier for the customer, referencing the Customer Dimension. |
| `column_5` | employee_id | INT | — | Identifier for the employee handling the interaction, referencing the Employee Dimension. |
| `column_6` | channel_id | INT | — | Identifier for the channel of interaction, referencing the Channel Dimension. |
| `column_7` | interaction_type | INT | — | Type of interaction recorded |
| `column_8` | campaign_id | INT | General Feedback, Account Update, Inquiry | Foreign key linking to the associated campaign, if any |
| `column_9` | interaction_notes | VARCHAR(40) | Αναφορά ύποπτης συναλλαγής, Ερώτημα για επιτόκια, Αίτημα νέας κάρτας | Notes or details regarding the interaction. |
| `column_10` | interaction_status | VARCHAR(150) | Pending, Closed - No Action, Resolved | Status of the interaction, indicating its resolution state. |
| `column_11` | interaction_duration | VARCHAR(80) | — | Duration of the interaction in minutes. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | interaction_rating | DECIMAL(8,2) | 4, 5, 9 | Rating given to the interaction by the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | is_follow_up_required | SMALLINT | 1, 0 | Indicator of whether a follow-up is required after the interaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | interaction_timestamp | TINYINT(1) | — | Timestamp marking when the interaction occurred. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | interaction_timestamp | DATETIME | — | Timestamp of when the interaction occurred. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_campaign_response_2`

**Business Entity:** Campaign Response

Stores responses to campaigns, including metrics on engagement and associated customer details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | response_id | BIGINT | 733, 1097, 1691 | Unique identifier for each campaign response. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | response_date_id | INT | — | Date of the response, referencing the Date Dimension. |
| `column_3` | customer_id | INT | — | Identifier for the customer providing the response, referencing the Customer Dimension. |
| `column_4` | campaign_id | INT | — | Identifier for the campaign associated with the response, referencing the Campaign Dimension. |
| `column_5` | channel_id | INT | — | Identifier for the channel through which the response was made, referencing the Channel Dimension. |
| `column_6` | product_id | INT | — | Identifier for the product related to the response, referencing the Product Dimension. |
| `column_7` | response_type | VARCHAR(40) | Clicked, Sent, Opened | Type of response received from the customer regarding the campaign. |
| `column_8` | is_successful | SMALLINT | 1, 0 | Flag indicating whether the response was successful (1 = yes, 0 = no) (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | is_follow_up_required | SMALLINT | 0, 1 | Indicator of whether a follow-up is required after the response. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | response_value | DECIMAL(18,2) | — | Value associated with the response, possibly monetary or a score of engagement. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | response_duration | DECIMAL(18,2) | — | Duration of the response process in seconds. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_loan_payment_2`

**Business Entity:** Loan Payment

Stores information related to loan payments, including payment details and associated accounts and customers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | payment_id | BIGINT | 5, 38, 40 | Unique identifier for each loan payment. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | payment_date_id | INT | — | Date of the payment, referencing the Date Dimension. |
| `column_3` | account_id | INT | — | Identifier for the account from which the payment is made, referencing the Account Dimension. |
| `column_4` | customer_id | INT | — | Identifier for the customer making the payment, referencing the Customer Dimension. |
| `column_5` | product_id | INT | — | Identifier for the product associated with the loan, referencing the Product Dimension. |
| `column_6` | currency_id | INT | — | Identifier for the currency used in the payment, referencing the Currency Dimension. |
| `column_7` | payment_amount | INT | — | Amount paid in the loan payment transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | interest_paid | DECIMAL(18,2) | — | Amount of interest paid in the loan payment transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | principal_paid | DECIMAL(18,2) | — | Amount of principal paid in the loan payment transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | total_payment | DECIMAL(18,2) | — | Total amount paid including principal and interest. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | is_late | DECIMAL(18,2) | 0, 1 | Indicator of whether the payment is late (1) or on time (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | payment_period | TINYINT(1) | 0, 17, 12 | Indicates the payment period (e.g., month number of the payment) (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | (unresolved) | INT | 0, 17, 12 | The agents did not document this column. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_customer_2`

**Business Entity:** Customer

This table stores information about customers, including their unique identifiers, demographic details, and contact information, along with segmentation and geographical data.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | customer_id | INT | 6, 7, 8 | Unique identifier for each customer. |
| `column_2` | customer_code | VARCHAR(30) | CUST999999, CUST999999, CUST999999 | Unique code assigned to each customer, starting with 'CUST'. |
| `column_3` | customer_type | VARCHAR(20) | Individual, Corporate | Indicates whether the customer is an individual or a corporate entity. |
| `column_4` | customer_name | VARCHAR(60) | Aaaaaaaaa, Aaaaa, Aaaaaaaaaaaaa | The name of the customer. |
| `column_5` | customer_surname | VARCHAR(60) | Aaaaaaaa, Aaaaaa, Aaaaaa | The surname of the customer. |
| `column_6` | customer_full_name | VARCHAR(120) | Aaaaaaaaa Aaaaaaaa, Aaaaa Aaaaaa, Aaaaaaaaaaaaa Aaaaaa | Full name of the customer, combining first and last names. |
| `column_7` | customer_address | VARCHAR(150) | Aaaaaaaaaa-Aaaaaaaa, Aaaaaaaa, Aaaaaa aaa Aaaaaaaaa…, Aaaaaaaaaa-Aaaaaaaaaa | The customer's address. |
| `column_8` | date_of_birth | DATE | — | The date of birth of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | gender | VARCHAR(10) | F, M | Gender of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | marital_status | VARCHAR(20) | Married, Single, Widowed | Marital status of the customer. |
| `column_11` | tax_number | VARCHAR(20) | 999999999, 999999999, 999999999 | Tax or VAT number of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | social_security_number | VARCHAR(20) | 999999999, 999999999, 999999999 | Social security number of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | email_address | VARCHAR(120) | aaaaaa.aaaaaaaaaaa@aaaaaaa.aaa, aaaaaaaaaaaa@aaaaaaa.aaa, aaaaaa99@aaaaaaa.aaa | Email address of the customer. |
| `column_14` | phone_number_home | VARCHAR(30) | 9999999999, (+99) 9999 999999, 9999999999 | Home phone number of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | phone_number_mobile | VARCHAR(30) | (+99) 9999 999999, 9999 999999, 9999 999 999 | Mobile phone number of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | Occupation of the customer. |
| `column_17` | income_bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | Income classification of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_18` | education_level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | Education level of the customer. |
| `column_19` | nationality | VARCHAR(50) | Ελληνική | Nationality of the customer. |
| `column_20` | customer_segment_id | INT | — | Foreign key to the customer segment dimension table. |
| `column_21` | geography_id | INT | — | Foreign key to the geography dimension table. |
| `column_22` | risk_level | VARCHAR(20) | Low, High, Medium | Risk level classification for the customer. |
| `column_23` | verification_status | VARCHAR(20) | Verified, Expired, Pending | Indicates the verification status of the customer. |
| `column_24` | registration_date | DATE | — | The date when the customer registered. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_25` | interaction_channel | VARCHAR(30) | WEB, CALL, RM | The channel through which the customer interacts. |
| `column_26` | country_code | VARCHAR(20) | el | Country code of the customer. |
| `column_27` | is_active | TINYINT(1) | 0, 1 | Indicates if the customer account is active (1) or inactive (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_28` | is_verified | TINYINT(1) | 1 | Indicates if the customer is verified (1). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_29` | last_update_date | DATE | — | The date when the customer information was last updated. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_30` | scd_end_date | DATE | — | The date when the customer record is no longer active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_31` | scd_is_current | TINYINT(1) | 1 | Indicates if this is the current version of the customer record. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_32` | scd_version | INT | 1 | The version number of the customer record for SCD tracking. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_account_2`

**Business Entity:** Account

This table stores information about accounts, including identifiers, account types, and status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | account_id | INT | 1, 15, 36 | Unique identifier for each account. |
| `column_2` | account_code | VARCHAR(30) | ACC9999999, ACC9999999, ACC9999999 | Unique code assigned to each account, starting with 'ACC'. |
| `column_3` | iban | VARCHAR(40) | GR999999999999999999, GR999999999999999999, GR999999999999999999 | International Bank Account Number (IBAN) for the account. |
| `column_4` | iban_check_digit | VARCHAR(34) | GR9999999999999999999, GR9999999999999999999, GR9999999999999999999 | Check digit for the IBAN. |
| `column_5` | outstanding_balance | VARCHAR(120) | — | The outstanding balance of the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_6` | product_id | INT | — | Foreign key to the product dimension table. |
| `column_7` | branch_id | INT | — | Foreign key to the branch dimension table. |
| `column_8` | currency_id | INT | — | Foreign key to the currency dimension table. |
| `column_9` | account_status_id | INT | — | Foreign key to the account status dimension table. |
| `column_10` | creation_date | DATE | — | The date when the account was created. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | last_update_date | DATE | — | The date when the account was last updated. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | minimum_balance | DECIMAL(7,4) | — | The minimum balance required for the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | maximum_balance | DECIMAL(18,2) | — | The maximum balance allowed for the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | average_balance | DECIMAL(18,2) | — | The average balance of the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | is_active | TINYINT(1) | 0, 1 | Indicates if the account is active (1) or inactive (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | scd_end_date | DATE | — | The date when the account record is no longer active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | scd_is_current | DATE | 1 | Indicates if this is the current version of the account record. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_18` | scd_version | TINYINT(1) | 1 | The version number of the account record for SCD tracking. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_19` | scd_version | INT | 1 | Version number of the account record for SCD purposes. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_currency_2`

**Business Entity:** Currency

This table stores information about different currencies, including their codes and symbols.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | currency_id | INT | 1, 2, 3 | Unique identifier for each currency. |
| `column_2` | currency_code | CHAR(3) | EUR, USD, GBP | The currency code (ISO 4217). |
| `column_3` | currency_name | VARCHAR(50) | Ευρώ, Δολάριο ΗΠΑ, Λίρα Αγγλίας | Full name of the currency in the native language. |
| `column_4` | currency_symbol | VARCHAR(5) | €, $, £ | Symbol used for the currency. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_5` | is_active | TINYINT(1) | 1, 0 | Indicates if the currency is currently active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_channel_2`

**Business Entity:** Channel

This table stores information about various channels through which transactions occur, including sales and service channels.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | channel_id | INT | 1, 2, 3 | Unique identifier for each channel. |
| `column_2` | channel_code | VARCHAR(20) | BR, ATM, MOBILE | Code representing the channel (e.g., BR for Branch, ATM for ATM, MOBILE for Mobile App). |
| `column_3` | channel_name | VARCHAR(50) | Κατάστημα, ATM, Mobile App | Name of the channel in the local language. |
| `column_4` | channel_type | VARCHAR(30) | Physical, Digital, Assisted | Type of the channel (e.g., Physical, Digital, Assisted). |
| `column_5` | is_active | TINYINT(1) | 1 | Indicates if the channel is active (1). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_transaction_type_2`

**Business Entity:** Transaction Type

Stores various types of transactions that can occur within the system, categorized by their nature and functionality.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | transaction_type_id | INT | 1, 2, 3 | Unique identifier for each transaction type. |
| `column_2` | transaction_code | VARCHAR(20) | DEP, WD, TRF_IN | Code representing the type of transaction (e.g., Deposit, Withdrawal, Transfer In). |
| `column_3` | transaction_type_name | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | Name of the transaction type in Greek (e.g., Cash Deposit, Cash Withdrawal, Incoming Transfer). |
| `column_4` | transaction_category | VARCHAR(10) | Credit, Debit | Indicates whether the transaction is a credit or debit. |
| `column_5` | transaction_description | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | Description of the transaction type in Greek (e.g., Cash deposit to account, Cash withdrawal from account, Transfer from another account). |

## Table: `dim_product_2`

**Business Entity:** Product

Stores detailed information about various financial products offered by the institution.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | product_id | INT | 1, 2, 3 | Unique identifier for each product. |
| `column_2` | product_code | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | Code assigned to each product for identification purposes. |
| `column_3` | product_reference_code | VARCHAR(30) | P-1001, P-1002, P-1003 | Reference code for the product, potentially used in internal systems. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_4` | product_name | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | Name of the product in Greek (e.g., Savings Account, Current Account, 3-Month Term Deposit). |
| `column_5` | product_type | VARCHAR(50) | Deposit, Loan, Card | Type of product (e.g., Deposit account, Loan, Credit Card). |
| `column_6` | product_category | VARCHAR(50) | Savings, Current, Term Deposit | Category of the product indicating its primary function. |
| `column_7` | product_full_name | VARCHAR(50) | Savings Account, Current Account, Term Deposit | Full descriptive name of the product. |
| `column_8` | interest_rate | DECIMAL(7,4) | — | Interest rate applicable to the product, represented as a decimal. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | max_balance | DECIMAL(18,2) | — | Maximum balance allowed for the product, expressed in decimal amounts. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | max_transactions_per_month | DECIMAL(12,2) | — | Maximum number of transactions allowed per month for the product. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | monthly_fee | DECIMAL(12,2) | — | Monthly fee associated with maintaining the product. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | product_creation_date | DATE | — | Date when the product was created. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | is_active | TINYINT(1) | 1 | Flag indicating whether the product is currently active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | product_description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the product category in Greek. |

## Table: `dim_relationship_type_2`

**Business Entity:** Relationship Type

Defines the various types of relationships that can exist between customers and accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | relationship_type_id | INT | 1, 2, 3 | Unique identifier for each relationship type. |
| `column_2` | relationship_code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | Code representing the type of relationship (e.g., Primary, Joint, Authorized). |
| `column_3` | relationship_name | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | Name of the relationship type in Greek (e.g., Main Beneficiary, Joint Account Holder, Authorized Person). |
| `column_4` | relationship_description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | Description of the relationship type in Greek. |

## Table: `dim_employee_2`

**Business Entity:** Employee

Stores detailed information about employees, including their roles and contact information.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | employee_id | INT | 119, 146, 150 | Unique identifier for each employee. |
| `column_2` | employee_code | VARCHAR(30) | EMP99999, EMP99999, EMP99999 | Code assigned to each employee for identification purposes. |
| `column_3` | first_name | VARCHAR(60) | Aaaa, Aaaaaaaaa, Aaaaaaaa | First name of the employee. |
| `column_4` | last_name | VARCHAR(60) | Aaaaaaaaa, Aaaaaaaaa, Aaaaaa | Last name of the employee. |
| `column_5` | full_name | VARCHAR(120) | Aaaa Aaaaaaaaa, Aaaaaaaaa Aaaaaaaaa, Aaaaaaaa Aaaaaa | Full name of the employee, combining first and last names. |
| `column_6` | job_title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | Job title of the employee. |
| `column_7` | department | VARCHAR(80) | Private Banking, Retail Banking, Credit | Department in which the employee works. |
| `column_8` | role | VARCHAR(60) | Private Banker, Relationship Manager, Loan Officer | Role of the employee within the organization. |
| `column_9` | branch_id | INT | — | Identifier for the branch where the employee works, referencing the Branch Dimension. |
| `column_10` | manager_id | INT | — | Identifier for the employee's manager, referencing the Employee Dimension. |
| `column_11` | email | VARCHAR(120) | aaaaaaaaaaaaaa@aaaaaaa.aaa, aaaaaaaaa.aaaaaaa@aaaaaaa.aaa, aaaaaaaaaa.aaaaaaaa@aaaaaaa.aa… | Email address of the employee. |
| `column_12` | phone_number | VARCHAR(30) | +99 9999 999999, 9999 999 999, 999 9999999 | Phone number of the employee. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | hire_date | DATE | — | Date when the employee was hired. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | termination_date | DATE | — | Date when the employee was terminated (if applicable). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | is_active | TINYINT(1) | 1, 0 | Flag indicating whether the employee is currently active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | last_review_date | DATE | — | Date of the last performance review for the employee. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | scd_end_date | DATE | — | End date for the SCD record, indicating it is not current. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_18` | scd_version | TINYINT(1) | 1 | Version number for the employee record, used for Slowly Changing Dimensions tracking. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_19` | scd_is_current | INT | 1 | Flag indicating whether this is the current version of the employee record (1) or not (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_campaign_2`

**Business Entity:** Campaign

This table stores information about marketing campaigns, including their identifiers, types, and objectives. It helps in analyzing the effectiveness of various campaigns.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | campaign_id | INT | 2, 5, 6 | Unique identifier for each campaign. |
| `column_2` | campaign_code | VARCHAR(30) | CMP9999, CMP9999, CMP9999 | A unique code assigned to each campaign. |
| `column_3` | campaign_name | VARCHAR(120) | Καμπάνια Aaaaaaaa aaaa aaaaaaa…, Καμπάνια Aaaaaaaa aaaaaaaaaa a…, Καμπάνια Aaaaaaaa aaaaaaaaaaa … | The name of the campaign, which may include descriptive text. |
| `column_4` | campaign_type | VARCHAR(40) | Email, Outbound Call, Direct Mail | The type of communication method used in the campaign. |
| `column_5` | channel_id | INT | — | Foreign key referencing the channel related to the campaign. |
| `column_6` | product_id | INT | — | Foreign key referencing the product associated with the campaign. |
| `column_7` | customer_segment_code | VARCHAR(50) | MASS_AFF, AFFLUENT, MASS | Code representing the customer segment targeted by the campaign. |
| `column_8` | campaign_objective | VARCHAR(120) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | The main objective or goal of the campaign. |
| `column_9` | budget | DECIMAL(18,2) | — | The allocated budget for the campaign. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | start_date | DATE | — | The date when the campaign starts. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | end_date | DATE | — | The date when the campaign ends. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | is_active | TINYINT(1) | 0, 1 | Indicator of whether the campaign is currently active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_geography_2`

**Business Entity:** Geography

This table contains geographical information including regions, postal codes, and other location-based attributes. It is used to analyze data geographically.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | geography_id | INT | 1, 2, 3 | Unique identifier for each geography entry. |
| `column_2` | geography_name | VARCHAR(150) | Aaaaaaaa Aaaaaa Aaaaa 99, Aaa. Aaaaaaaaaa 999, Aaaaaaaaaaaa 9 | Name of the geographical area. |
| `column_3` | postal_code | VARCHAR(15) | 999 99, ΤΚ 999 99, 99999 | Postal code associated with the geographical location. |
| `column_4` | city | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | City name associated with the geography. |
| `column_5` | region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | Region name associated with the geography. |
| `column_6` | country | VARCHAR(80) | Ελλάδα | Country of the geographical location. |
| `column_7` | country_code | CHAR(2) | GR | ISO country code for the geographical location. |
| `column_8` | continent | VARCHAR(30) | Europe | Continent name associated with the geographical location. |
| `column_9` | latitude | DECIMAL(9,6) | — | Latitude coordinate of the geographical location. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | longitude | DECIMAL(9,6) | — | Longitude coordinate of the geographical location. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_customer_segment_2`

**Business Entity:** Customer Segment

This table categorizes customers into different segments based on their characteristics and behaviors. It is used for targeted marketing and analysis.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | segment_id | INT | 1, 2, 3 | Unique identifier for each customer segment. |
| `column_2` | segment_code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | Code representing the customer segment. |
| `column_3` | segment_name | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | The name of the customer segment. |
| `column_4` | segment_description | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | Description of the characteristics of the customer segment. |
| `column_5` | segment_rank | SMALLINT | 1, 2, 3 | Ranking of the customer segment based on certain criteria (e.g., profitability). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_6` | min_balance | DECIMAL(18,2) | — | Minimum balance required for the customer segment. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_7` | max_balance | DECIMAL(18,2) | — | Maximum balance allowed for the customer segment. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_account_status_2`

**Business Entity:** Account Status

This table contains information about the status of accounts, indicating whether they are active, dormant, or frozen. It is used for monitoring and managing account statuses.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | status_id | INT | 1, 2, 3 | Unique identifier for each account status. |
| `column_2` | status_code | VARCHAR(20) | ACT, DORM, FROZEN | Code representing the account status. |
| `column_3` | status_name | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | Human-readable name of the account status. |
| `column_4` | status_description | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | Description of the account status and its implications. |
| `column_5` | is_active | TINYINT(1) | 1, 0 | Indicator of whether the account status is currently active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
