# Database Documentation

## Overview

The database schema is designed to support comprehensive reporting and analysis within the financial services domain, focusing on customer interactions, transactions, and account management. It comprises a variety of dimension tables that capture detailed attributes related to customers, accounts, products, and campaigns, alongside fact tables that record transactional data and account balances. The inclusion of Slowly Changing Dimensions allows for the historical tracking of changes in customer and account information, ensuring that the schema can effectively manage evolving relationships and data over time. Overall, this structured approach facilitates efficient data retrieval and enhances the ability to analyze key business processes.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `fact_transaction_2` | `column_3` | `dim_date_2` | `column_1` | Transaction references Date Dimension. | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_4` | `dim_account_2` | `column_1` | Transaction references Account. | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_5` | `dim_customer_2` | `column_1` | Transaction references Customer. | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_6` | `dim_transaction_type_2` | `column_1` | Transaction references Transaction Type. | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_7` | `dim_channel_2` | `column_1` | Transaction references Channel. | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_8` | `dim_branch_2` | `column_1` | Transaction references Branch. | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_9` | `dim_currency_2` | `column_1` | Transaction references Currency. | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_2` | `dim_date_2` | `column_1` | Account Balance Snapshot references Date Dimension. | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_3` | `dim_account_2` | `column_1` | Account Balance Snapshot references Account. | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_4` | `dim_customer_2` | `column_1` | Account Balance Snapshot references Customer. | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_5` | `dim_product_2` | `column_1` | Account Balance Snapshot references Product. | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_6` | `dim_branch_2` | `column_1` | Account Balance Snapshot references Branch. | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_7` | `dim_currency_2` | `column_1` | Account Balance Snapshot references Currency. | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_2` | `dim_customer_2` | `column_1` | Customer Account Relationship references Customer. | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_3` | `dim_account_2` | `column_1` | Customer Account Relationship references Account. | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_4` | `dim_relationship_type_2` | `column_1` | Customer Account Relationship references Relationship Type. | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_5` | `dim_date_2` | `column_1` | Customer Account Relationship references Date Dimension. | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_6` | `dim_date_2` | `column_1` | Customer Account Relationship references Date Dimension. | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_3` | `dim_date_2` | `column_1` | Customer Interaction references Date Dimension. | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_4` | `dim_customer_2` | `column_1` | Customer Interaction references Customer. | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_5` | `dim_employee_2` | `column_1` | Customer Interaction references Employee. | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_6` | `dim_channel_2` | `column_1` | Customer Interaction references Channel. | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_7` | `dim_branch_2` | `column_1` | Customer Interaction references Branch. | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_8` | `dim_campaign_2` | `column_1` | Customer Interaction references Campaign. | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_2` | `dim_date_2` | `column_1` | Campaign Response references Date Dimension. | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_3` | `dim_customer_2` | `column_1` | Campaign Response references Customer. | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_4` | `dim_campaign_2` | `column_1` | Campaign Response references Campaign. | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_5` | `dim_channel_2` | `column_1` | Campaign Response references Channel. | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_6` | `dim_product_2` | `column_1` | Campaign Response references Product. | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_2` | `dim_date_2` | `column_1` | Loan Payment references Date Dimension. | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_3` | `dim_account_2` | `column_1` | Loan Payment references Account. | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_4` | `dim_customer_2` | `column_1` | Loan Payment references Customer. | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_5` | `dim_product_2` | `column_1` | Loan Payment references Product. | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_6` | `dim_currency_2` | `column_1` | Loan Payment references Currency. | 🔗 DB Foreign Key |
| `dim_branch_2` | `column_6` | `dim_geography_2` | `column_1` | Branch references Geography. | 🔗 DB Foreign Key |
| `dim_customer_2` | `column_21` | `dim_geography_2` | `column_1` | Customer references Geography | 🔗 DB Foreign Key |
| `dim_customer_2` | `column_20` | `dim_customer_segment_2` | `column_1` | Customer references Customer Segment | 🔗 DB Foreign Key |
| `dim_account_2` | `column_7` | `dim_branch_2` | `column_1` | Account references Branch | 🔗 DB Foreign Key |
| `dim_account_2` | `column_8` | `dim_currency_2` | `column_1` | Account references Currency | 🔗 DB Foreign Key |
| `dim_account_2` | `column_9` | `dim_account_status_2` | `column_1` | Account references Account Status | 🔗 DB Foreign Key |
| `dim_account_2` | `column_6` | `dim_product_2` | `column_1` | Account references Product | 🔗 DB Foreign Key |
| `dim_employee_2` | `column_9` | `dim_branch_2` | `column_1` | Employee belongs to Branch | 🔗 DB Foreign Key |
| `dim_employee_2` | `column_10` | `dim_employee_2` | `column_1` | Employee manages Employee | 🔗 DB Foreign Key |
| `dim_campaign_2` | `column_5` | `dim_channel_2` | `column_1` | Campaign references Channel | 🔗 DB Foreign Key |
| `dim_campaign_2` | `column_6` | `dim_product_2` | `column_1` | Campaign references Product | 🔗 DB Foreign Key |

## Table: `dim_date_2`

**Business Entity:** Date Dimension

Stores various attributes related to dates, including day, month, year, and special events. This dimension helps in analyzing data over time.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | date | INT | 20180101, 20180102, 20180103 | Represents the date in YYYYMMDD format. |
| `column_2` | date_range | DATE | — | Range of dates from the available data. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_3` | day_of_week | SMALLINT | 1, 2, 3 | Represents the day of the week (1=Monday, 7=Sunday). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_4` | day_name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | Name of the day in Greek. |
| `column_5` | day_of_month | SMALLINT | 1, 2, 3 | Represents the day of the month (1-31). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_6` | day_of_year | SMALLINT | 1, 2, 3 | Represents the ordinal day of the year (1-366). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_7` | week_of_year | SMALLINT | 1, 2, 3 | Represents the week number of the year (1-53). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | month_number | SMALLINT | 1, 2, 3 | Represents the month number of the year (1=January, 12=December). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | month_name | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | Name of the month in Greek. |
| `column_10` | quarter | SMALLINT | 1, 2, 3 | Represents the quarter of the year (1-4). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | quarter_name | VARCHAR(2) | Q1, Q2, Q3 | Name of the quarter (Q1, Q2, etc.). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | year | SMALLINT | 2018, 2019, 2020 | Represents the year in four digits (YYYY). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | is_holiday | TINYINT(1) | 0, 1 | Boolean indicator of whether the date is a holiday. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | is_special_event | TINYINT(1) | 1, 0 | Boolean indicator of whether the date is a special event. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | special_event_name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | Name of the special event in Greek. |
| `column_16` | event_year | SMALLINT | 2018, 2019, 2020 | Represents the year associated with the special event (YYYY). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | Day of Quarter | SMALLINT | 1, 2, 3 | Numeric representation of the day within the quarter. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_transaction_2`

**Business Entity:** Transaction Fact Table

Records transactional data including sales transactions, accounts involved, and associated metadata.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | transaction_id | BIGINT | 357, 2842, 3601 | Unique identifier for each transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | masked_account_number | VARCHAR(40) | AAA99999999, AAA99999999, AAA99999999 | Masked account number associated with the transaction. |
| `column_3` | transaction_date_id | INT | — | Foreign key referencing the date of the transaction. |
| `column_4` | account_id | INT | — | Foreign key referencing the account involved in the transaction. |
| `column_5` | customer_id | INT | — | Foreign key referencing the customer associated with the transaction. |
| `column_6` | transaction_type_id | INT | — | Foreign key referencing the type of transaction. |
| `column_7` | channel_id | INT | — | Foreign key referencing the channel through which the transaction occurred. |
| `column_8` | branch_id | INT | — | Foreign key referencing the branch where the transaction was conducted. |
| `column_9` | currency_id | INT | — | Foreign key referencing the currency used in the transaction. |
| `column_10` | transaction_amount | VARCHAR(40) | AA99999999999999, AA99999999999999, AA99999999999999 | The monetary amount of the transaction. |
| `column_11` | transaction_fee | DECIMAL(18,2) | — | Fee charged for the transaction, if applicable. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | discount_amount | DECIMAL(18,2) | — | Amount of any discount applied to the transaction. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | tax_amount | DECIMAL(12,2) | — | Tax applied to the transaction amount. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | total_transaction_value | DECIMAL(14,6) | — | Total value of the transaction after any fees and discounts. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | transaction_timestamp | DECIMAL(18,2) | — | Timestamp of when the transaction took place. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | transaction_status | DATETIME | — | Current status of the transaction (e.g., completed, pending). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_account_balance_2`

**Business Entity:** Account Balance Snapshot

Records periodic snapshots of account balances for analysis over time.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | balance_snapshot_id | BIGINT | 1, 2, 3 | Unique identifier for each balance snapshot. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | snapshot_date_id | INT | — | Foreign key referencing the date of the balance snapshot. |
| `column_3` | account_id | INT | — | Foreign key referencing the account whose balance is recorded. |
| `column_4` | customer_id | INT | — | Foreign key referencing the customer associated with the account. |
| `column_5` | product_id | INT | — | Foreign key referencing the product associated with the account. |
| `column_6` | branch_id | INT | — | Foreign key referencing the branch where the account is held. |
| `column_7` | currency_id | INT | — | Foreign key referencing the currency of the account balance. |
| `column_8` | account_balance_amount | DECIMAL(18,2) | — | The total balance amount of the account at the snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | previous_balance_amount | DECIMAL(18,2) | — | The balance amount from the previous snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | next_balance_amount | DECIMAL(18,2) | — | The expected balance amount for the next snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | minimum_balance_amount | DECIMAL(18,2) | — | The minimum balance recorded for the account in the snapshot period. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | maximum_balance_amount | DECIMAL(18,2) | — | The maximum balance recorded for the account in the snapshot period. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | current_balance_amount | DECIMAL(18,2) | — | The current balance amount of the account as of the snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | previous_snapshot_balance_amount | DECIMAL(18,2) | — | The balance amount from the previous snapshot recorded. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | snapshot_week_number | INT | 7, 18, 31 | Represents the week number of the year for the balance snapshot. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | expected_balance_amount | DECIMAL(18,2) | — | The expected balance amount for the next snapshot date. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | last_balance_amount | DECIMAL(18,2) | — | The last balance recorded for the account prior to the snapshot. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_customer_account_relationship_2`

**Business Entity:** Customer Account Relationship

Captures relationships between customers and accounts, including relevant dates and relationship types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | relationship_id | BIGINT | 1, 3, 4 | Unique identifier for each customer-account relationship. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | customer_id | INT | — | Foreign key referencing the customer involved in the relationship. |
| `column_3` | account_id | INT | — | Foreign key referencing the account involved in the relationship. |
| `column_4` | relationship_type_id | INT | — | Foreign key referencing the type of relationship between the customer and account. |
| `column_5` | relationship_start_date_id | INT | — | Foreign key referencing the start date of the relationship. |
| `column_6` | relationship_end_date_id | INT | — | Foreign key referencing the end date of the relationship, if applicable. |
| `column_7` | relationship_strength | DECIMAL(5,2) | — | Numeric value representing the strength of the relationship between customer and account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | is_primary_relationship | TINYINT(1) | 1, 0 | Boolean indicator of whether this is the primary relationship for the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | relationship_duration | TINYINT(1) | 1 | Duration of the relationship in months. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_customer_interaction_2`

**Business Entity:** Customer Interaction

Stores data related to interactions between customers and the organization, including feedback and inquiries.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | interaction_id | BIGINT | 429, 618, 742 | Unique identifier for each customer interaction record. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | masked_account_number | VARCHAR(40) | AAA9999999, AAA9999999, AAA9999999 | Masked account number associated with the interaction. |
| `column_3` | interaction_date_id | INT | — | Foreign key referencing the date of the interaction. |
| `column_4` | customer_id | INT | — | Foreign key referencing the customer involved in the interaction. |
| `column_5` | employee_id | INT | — | Foreign key referencing the employee handling the interaction. |
| `column_6` | channel_id | INT | — | Foreign key referencing the channel through which the interaction occurred. |
| `column_7` | branch_id | INT | — | Foreign key referencing the branch related to the interaction. |
| `column_8` | campaign_id | INT | — | Foreign key referencing the campaign associated with the interaction. |
| `column_9` | feedback_type | VARCHAR(40) | General Feedback, Account Update, Inquiry | Type of feedback provided by the customer during the interaction. |
| `column_10` | feedback_type_translated | VARCHAR(150) | Αναφορά ύποπτης συναλλαγής, Ερώτημα για επιτόκια, Αίτημα νέας κάρτας | Translated type of feedback provided by the customer. |
| `column_11` | status | VARCHAR(80) | Pending, Closed - No Action, Resolved | Current status of the interaction. |
| `column_12` | interaction_duration | DECIMAL(8,2) | — | Duration of the customer interaction in minutes. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | interaction_rating | SMALLINT | 4, 5, 9 | Rating given by the customer for the interaction, on a scale of 1 to 10. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | is_follow_up_required | TINYINT(1) | 1, 0 | Indicates whether a follow-up is required for this interaction. 1 = Yes, 0 = No. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | interaction_timestamp | DATETIME | — | Timestamp when the interaction took place. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_campaign_response_2`

**Business Entity:** Campaign Response

Stores data about customer responses to various marketing campaigns, including interaction metrics and performance indicators.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | response_id | BIGINT | 733, 1097, 1691 | Unique identifier for each campaign response record. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | response_date_id | INT | — | Foreign key referencing the date of the campaign response. |
| `column_3` | customer_id | INT | — | Foreign key referencing the customer who responded to the campaign. |
| `column_4` | campaign_id | INT | — | Foreign key referencing the campaign associated with the response. |
| `column_5` | channel_id | INT | — | Foreign key referencing the channel through which the response was made. |
| `column_6` | product_id | INT | — | Foreign key referencing the product associated with the response. |
| `column_7` | response_type | VARCHAR(40) | Clicked, Sent, Opened | Type of response given by the customer to the campaign. |
| `column_8` | is_successful | SMALLINT | 1, 0 | Indicates whether the campaign response was successful. 1 = Yes, 0 = No. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | is_clicked | SMALLINT | 0, 1 | Indicates whether the response involved a click action. 1 = Yes, 0 = No. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | response_amount | DECIMAL(18,2) | — | Monetary amount associated with the campaign response, if applicable. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | response_duration | DECIMAL(18,2) | — | Duration of the response in minutes, if applicable. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `fact_loan_payment_2`

**Business Entity:** Loan Payment

Stores data about payments made towards loans, including amounts and related customer and product information.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | payment_id | BIGINT | 5, 38, 40 | Unique identifier for each loan payment record. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_2` | payment_date_id | INT | — | Foreign key referencing the date of the loan payment. |
| `column_3` | account_id | INT | — | Foreign key referencing the account from which the loan payment is made. |
| `column_4` | customer_id | INT | — | Foreign key referencing the customer making the loan payment. |
| `column_5` | product_id | INT | — | Foreign key referencing the product associated with the loan. |
| `column_6` | currency_id | INT | — | Foreign key referencing the currency used for the payment. |
| `column_7` | payment_number | INT | 1, 2, 3 | Indicates the sequential number of the payment in relation to the loan. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | payment_amount | DECIMAL(18,2) | — | Amount paid towards the loan. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | outstanding_balance | DECIMAL(18,2) | — | The outstanding balance of the loan after the payment is made. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | interest_amount | DECIMAL(18,2) | — | Interest amount included in the payment. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | total_paid | DECIMAL(18,2) | — | Total amount paid towards the loan including principal and interest. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | is_late | TINYINT(1) | 0, 1 | Indicates whether the loan payment was late. 1 = Yes, 0 = No. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | payment_sequence | INT | 0, 17, 12 | Sequence number of the payment in the loan repayment schedule. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_branch_2`

**Business Entity:** Branch

Stores data about branches, including location and operational details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | branch_id | INT | 29, 33, 60 | Unique identifier for each branch. |
| `column_2` | branch_code | VARCHAR(30) | AA9999, AA9999, AA9999 | Code representing the branch, typically used for identification purposes. |
| `column_3` | branch_name | VARCHAR(30) | A-9999, A-9999, A-9999 | Name of the branch. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_4` | branch_address | VARCHAR(100) | Aaaaaaaaa Aaaaa 9, Aaaaaaaaa Aaaaaaaa 9, Aaaaaaaaa Aaaaaaaaaaa 9 | Address of the branch. |
| `column_5` | branch_type | VARCHAR(30) | Digital, Sub, Main | Type of branch (e.g., Digital, Sub-branch, Main branch). |
| `column_6` | geography_id | INT | — | Foreign key referencing the geographical location of the branch. |
| `column_7` | branch_phone_number | VARCHAR(30) | +999999999999, 9999999999, 9999999999 | Phone number for the branch. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_8` | opening_date | DATE | — | Date when the branch was opened. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | is_active | TINYINT(1) | 1 | Indicates whether the branch is currently active. 1 = Yes, 0 = No. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_customer_2`

**Business Entity:** Customer

This table stores detailed information about customers, including personal identification, contact details, and demographic attributes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Customer ID | INT | 6, 7, 8 | Unique identifier for each customer. |
| `column_2` | Masked Account Number | VARCHAR(30) | AAAA999999, AAAA999999, AAAA999999 | A masked version of the customer's account number for privacy. |
| `column_3` | Customer Type | VARCHAR(20) | Individual, Corporate | Indicates whether the customer is an individual or a corporate entity. |
| `column_4` | First Name | VARCHAR(60) | Aaaaaaaaa, Aaaaa, Aaaaaaaaaaaaa | The first name of the customer. |
| `column_5` | Last Name | VARCHAR(60) | Aaaaaaaa, Aaaaaa, Aaaaaa | The last name of the customer. |
| `column_6` | Full Name | VARCHAR(120) | Aaaaaaaaa Aaaaaaaa, Aaaaa Aaaaaa, Aaaaaaaaaaaaa Aaaaaa | The full name of the customer combining first and last name. |
| `column_7` | Email | VARCHAR(150) | Aaaaaaaaaa-Aaaaaaaa, Aaaaaaaa, Aaaaaa aaa Aaaaaaaaa…, Aaaaaaaaaa-Aaaaaaaaaa | The email address of the customer. ⚠️ *needs feedback* |
| `column_8` | Date of Birth | DATE | — | The birth date of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | Gender | VARCHAR(10) | F, M | Gender of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | Marital Status | VARCHAR(20) | Married, Single, Widowed | Current marital status of the customer. |
| `column_11` | Phone Number | VARCHAR(20) | 999999999, 999999999, 999999999 | Customer's phone number, masked for privacy. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | Secondary Phone Number | VARCHAR(20) | 999999999, 999999999, 999999999 | Secondary contact number for the customer, masked for privacy. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | Email Address | VARCHAR(120) | aaaaaa.aaaaaaaaaaa@aaaaaaa.aaa, aaaaaaaaaaaa@aaaaaaa.aaa, aaaaaa99@aaaaaaa.aaa | The email address of the customer. |
| `column_14` | Outstanding Balance | VARCHAR(30) | 9999999999, (+99) 9999 999999, 9999999999 | The outstanding balance of the customer's account, masked for privacy. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | Contact Phone | VARCHAR(30) | (+99) 9999 999999, 9999 999999, 9999 999 999 | Primary contact phone for the customer, masked for privacy. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | Occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | Occupation of the customer. |
| `column_17` | Income Bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | The income bracket of the customer. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_18` | Education Level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | Highest education level achieved by the customer. |
| `column_19` | Nationality | VARCHAR(50) | Ελληνική | Customer's nationality. |
| `column_20` | Customer Segment ID | INT | — | Foreign key referencing the customer segment. |
| `column_21` | Geography ID | INT | — | Foreign key referencing the geography dimension. |
| `column_22` | Risk Level | VARCHAR(20) | Low, High, Medium | Risk level assigned to the customer. |
| `column_23` | Verification Status | VARCHAR(20) | Verified, Expired, Pending | Indicates the verification status of the customer. |
| `column_24` | Last Verified Date | DATE | — | The date when the customer's information was last verified. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_25` | Channel ID | VARCHAR(30) | WEB, CALL, RM | Channel through which the customer was acquired or interacts. |
| `column_26` | Language Preference | VARCHAR(20) | el | Preferred language of the customer. |
| `column_27` | Is Active | TINYINT(1) | 0, 1 | Flag indicating if the customer account is active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_28` | Is Deleted | TINYINT(1) | 1 | Flag indicating if the customer account is marked as deleted. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_29` | Creation Date | DATE | — | The date when the customer was created in the system. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_30` | End Date | DATE | — | The end date for the customer record, typically marking the end of their active status. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_31` | Scd Is Current | TINYINT(1) | 1 | Flag indicating if this is the current version of the record. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_32` | Scd Version | INT | 1 | Version number for Slowly Changing Dimension tracking. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_account_2`

**Business Entity:** Account

This dimension stores information about accounts, including account status and type.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Account ID | INT | 1, 15, 36 | Unique identifier for each account. |
| `column_2` | Account Number | VARCHAR(30) | AAA9999999, AAA9999999, AAA9999999 | The unique account number assigned to the account, masked for privacy. |
| `column_3` | Account Holder ID | VARCHAR(40) | AA999999999999999999, AA999999999999999999, AA999999999999999999 | The unique identifier for the account holder, typically a customer ID. |
| `column_4` | Account Type ID | VARCHAR(34) | AA9999999999999999999, AA9999999999999999999, AA9999999999999999999 | Identifier for the type of account, masked for privacy. |
| `column_5` | Creation Date | VARCHAR(120) | — | The date when the account was created. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_6` | Product ID | INT | — | Foreign key referencing the product associated with the account. |
| `column_7` | Branch ID | INT | — | Foreign key referencing the branch associated with the account. |
| `column_8` | Currency ID | INT | — | Foreign key referencing the currency used in the account. |
| `column_9` | Account Status ID | INT | — | Foreign key referencing the status of the account. |
| `column_10` | Account Open Date | DATE | — | The date when the account was opened. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | Last Updated Date | DATE | — | The date when the account was last updated. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | Balance | DECIMAL(7,4) | — | The current balance of the account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | Outstanding Amount | DECIMAL(18,2) | — | The outstanding amount on the account, indicating debts or pending payments. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | Pending Amount | DECIMAL(18,2) | — | The pending amount on the account, indicating expected transactions. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | Is Active | TINYINT(1) | 0, 1 | Flag indicating if the account is active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | Scd End Date | DATE | — | The date when the current version of the account is no longer valid. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | Scd Is Current | DATE | 1 | Flag indicating if this is the current version of the account record. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_18` | Scd Version | TINYINT(1) | 1 | Version number for Slowly Changing Dimension tracking. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_19` | Version | INT | 1 | The version indicator for slowly changing dimensions. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_currency_2`

**Business Entity:** Currency

This table stores information regarding different currencies used in transactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Currency ID | INT | 1, 2, 3 | Unique identifier for each currency. |
| `column_2` | Currency Code | CHAR(3) | EUR, USD, GBP | The three-letter currency code as per ISO standards. |
| `column_3` | Currency Name | VARCHAR(50) | Ευρώ, Δολάριο ΗΠΑ, Λίρα Αγγλίας | The full name of the currency. |
| `column_4` | Currency Symbol | VARCHAR(5) | €, $, £ | Symbol representing the currency. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_5` | Is Active | TINYINT(1) | 1, 0 | Flag indicating if the currency is currently active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_channel_2`

**Business Entity:** Channel

This table stores information about different sales channels.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Channel ID | INT | 1, 2, 3 | Unique identifier for each channel. |
| `column_2` | Channel Code | VARCHAR(20) | BR, ATM, MOBILE | Code representing the type of channel. |
| `column_3` | Channel Name | VARCHAR(50) | Κατάστημα, ATM, Mobile App | The name of the channel in Greek. |
| `column_4` | Channel Type | VARCHAR(30) | Physical, Digital, Assisted | Type of channel indicating its mode of operation. |
| `column_5` | Is Active | TINYINT(1) | 1 | Flag indicating if the channel is currently active. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_transaction_type_2`

**Business Entity:** Transaction Type

This dimension stores various types of transactions such as deposits, withdrawals, and transfers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Transaction Type ID | INT | 1, 2, 3 | Unique identifier for the transaction type. |
| `column_2` | Transaction Code | VARCHAR(20) | DEP, WD, TRF_IN | Code representing the type of transaction (e.g., Deposit, Withdrawal, Transfer In). |
| `column_3` | Transaction Description | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | Description of the transaction type in Greek. |
| `column_4` | Transaction Type Category | VARCHAR(10) | Credit, Debit | Category of the transaction type, indicating whether it is a credit or debit transaction. |
| `column_5` | Transaction Type Full Description (Greek) | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | Full description of the transaction type in Greek. |

## Table: `dim_product_2`

**Business Entity:** Product

This dimension stores details about various banking products offered.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Product ID | INT | 1, 2, 3 | Unique identifier for the product. |
| `column_2` | Product Code | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | Code representing the product. |
| `column_3` | Product Reference | VARCHAR(30) | P-1001, P-1002, P-1003 | Reference code for the product. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_4` | Product Name | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | Name of the product in Greek. |
| `column_5` | Product Type | VARCHAR(50) | Deposit, Loan, Card | Type of product (e.g., Deposit, Loan, Card). |
| `column_6` | Product Category | VARCHAR(50) | Savings, Current, Term Deposit | Category of the product indicating the account type. |
| `column_7` | Product Description | VARCHAR(50) | Savings Account, Current Account, Term Deposit | Description of the product. |
| `column_8` | Interest Rate | DECIMAL(7,4) | — | Interest rate applicable to the product. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_9` | Minimum Balance | DECIMAL(18,2) | — | Minimum balance required for the product. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | Maximum Withdrawal Limit | DECIMAL(12,2) | — | Maximum allowed withdrawal limit for the product. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | Account Maintenance Fee | DECIMAL(12,2) | — | Fee charged for maintaining the product account. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | Product Launch Date | DATE | — | Date when the product was launched. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | Product Status | TINYINT(1) | 1 | Status indicating if the product is active or inactive. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | Product Category Description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the product category in Greek. |

## Table: `dim_relationship_type_2`

**Business Entity:** Relationship Type

This dimension stores types of relationships associated with accounts and customers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Relationship Type ID | INT | 1, 2, 3 | Unique identifier for the relationship type. |
| `column_2` | Relationship Type Code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | Abbreviation representing the type of relationship (e.g., Primary, Joint, Authorized). |
| `column_3` | Relationship Description | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | Description of the relationship type in Greek. |
| `column_4` | Relationship Type Description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | Detailed description of the relationship types in Greek. |

## Table: `dim_employee_2`

**Business Entity:** Employee

This dimension stores employee details, including roles and contact information, with support for historical changes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Employee ID | INT | 119, 146, 150 | Unique identifier for the employee. |
| `column_2` | Employee Code | VARCHAR(30) | AAA99999, AAA99999, AAA99999 | Code representing the employee. |
| `column_3` | First Name | VARCHAR(60) | Aaaa, Aaaaaaaaa, Aaaaaaaa | First name of the employee. |
| `column_4` | Last Name | VARCHAR(60) | Aaaaaaaaa, Aaaaaaaaa, Aaaaaa | Last name of the employee. |
| `column_5` | Full Name | VARCHAR(120) | Aaaa Aaaaaaaaa, Aaaaaaaaa Aaaaaaaaa, Aaaaaaaa Aaaaaa | Full name of the employee. |
| `column_6` | Job Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | Job title of the employee. |
| `column_7` | Department | VARCHAR(80) | Private Banking, Retail Banking, Credit | Department where the employee works. |
| `column_8` | Role | VARCHAR(60) | Private Banker, Relationship Manager, Loan Officer | Role of the employee within the organization. |
| `column_9` | Branch ID | INT | — | Foreign key to the branch where the employee works. |
| `column_10` | Manager ID | INT | — | Foreign key to the employee's manager. |
| `column_11` | Email | VARCHAR(120) | aaaaaaaaaaaaaa@aaaaaaa.aaa, aaaaaaaaa.aaaaaaa@aaaaaaa.aaa, aaaaaaaaaa.aaaaaaaa@aaaaaaa.aa… | Email address of the employee. |
| `column_12` | Phone Number | VARCHAR(30) | +99 9999 999999, 9999 999 999, 999 9999999 | Phone number of the employee. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_13` | Hire Date | DATE | — | Date when the employee was hired. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_14` | Termination Date | DATE | — | Date when the employee's employment ended (if applicable). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_15` | Is Active | TINYINT(1) | 1, 0 | Indicates if the employee is currently active (1) or not (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_16` | Start Date | DATE | — | Start date of the employee's current position. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_17` | Expiry Date | DATE | — | Date indicating when the current record expires (for SCD Type 2). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_18` | SCD Version | TINYINT(1) | 1 | Version number for Slowly Changing Dimensions tracking. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_19` | SCD Is Current | INT | 1 | Indicates if the current record is the active version (1) or not (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_campaign_2`

**Business Entity:** Campaign

This table stores information about marketing campaigns including their types, channels, and associated products.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Campaign ID | INT | 2, 5, 6 | Unique identifier for each campaign. |
| `column_2` | Campaign Code | VARCHAR(30) | AAA9999, AAA9999, AAA9999 | A unique code assigned to the campaign. |
| `column_3` | Campaign Name | VARCHAR(120) | Aaaaaaaa Aaaaaaaa aaaa aaaaaaa…, Aaaaaaaa Aaaaaaaa aaaaaaaaaa a…, Aaaaaaaa Aaaaaaaa aaaaaaaaaaa … | The name of the campaign. |
| `column_4` | Channel Type | VARCHAR(40) | Email, Outbound Call, Direct Mail | The type of channel used for the campaign. |
| `column_5` | Channel ID | INT | — | Foreign key referencing the channel associated with the campaign. |
| `column_6` | Product ID | INT | — | Foreign key referencing the product associated with the campaign. |
| `column_7` | Customer Segment Code | VARCHAR(50) | MASS_AFF, AFFLUENT, MASS | Code identifying the customer segment targeted by the campaign. |
| `column_8` | Campaign Objective | VARCHAR(120) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | The objective or goal of the campaign. |
| `column_9` | Budget Allocation | DECIMAL(18,2) | — | The budget allocated for the campaign. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | Start Date | DATE | — | The date when the campaign starts. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_11` | End Date | DATE | — | The date when the campaign ends. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_12` | Is Active | TINYINT(1) | 0, 1 | Indicates if the campaign is currently active (1) or not (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_geography_2`

**Business Entity:** Geography

This table stores geographical information related to various regions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Geography ID | INT | 1, 2, 3 | Unique identifier for each geography record. |
| `column_2` | Geography Name | VARCHAR(150) | Aaaaaaaa Aaaaaa Aaaaa 99, Aaa. Aaaaaaaaaa 999, Aaaaaaaaaaaa 9 | The name of the geographical region. |
| `column_3` | Postal Code | VARCHAR(15) | 999 99, AA 999 99, 99999 | Postal code for the geography. |
| `column_4` | City | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | The city name within the geographical region. |
| `column_5` | Region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | The region name associated with the geography. |
| `column_6` | Country | VARCHAR(80) | Ελλάδα | The country name related to the geographical entry. |
| `column_7` | Country Code | CHAR(2) | GR | ISO code for the country. |
| `column_8` | Continent | VARCHAR(30) | Europe | Continent associated with the geography. |
| `column_9` | Latitude | DECIMAL(9,6) | — | Latitude coordinates for the geography location. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_10` | Longitude | DECIMAL(9,6) | — | Longitude coordinates for the geography location. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_customer_segment_2`

**Business Entity:** Customer Segment

This table contains customer segmentation data, categorizing customers based on defined criteria.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Segment ID | INT | 1, 2, 3 | The unique identifier for each customer segment. |
| `column_2` | Segment Code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | Code representing each customer segment. |
| `column_3` | Segment Description | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | Descriptive name for the customer segment. |
| `column_4` | Segment Characteristics | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | Detailed characteristics of the customer segment. |
| `column_5` | Segment Rank | SMALLINT | 1, 2, 3 | Ranking of the segment based on certain criteria. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_6` | Average Income | DECIMAL(18,2) | — | Average income of customers in this segment. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
| `column_7` | Maximum Income | DECIMAL(18,2) | — | Maximum income level for customers in this segment. (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |

## Table: `dim_account_status_2`

**Business Entity:** Account Status

This table defines various statuses that an account can have in the system.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Status ID | INT | 1, 2, 3 | Unique identifier for each account status. |
| `column_2` | Status Code | VARCHAR(20) | ACT, DORM, FROZEN | Code representing the status of an account. |
| `column_3` | Status Description | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | Description of what each account status means. |
| `column_4` | Status Details | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | Detailed explanation of the account status. |
| `column_5` | Is Active | TINYINT(1) | 1, 0 | Indicates whether the account status is active (1) or inactive (0). (Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' reading awaits the data steward.) ⚠️ *needs feedback* |
