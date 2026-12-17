# Database Documentation

## Overview

The database schema is designed to support a comprehensive analysis of customer interactions, financial transactions, and account management within a business context. It features a structured arrangement of dimension and fact tables that capture essential data about customers, transactions, campaigns, and related entities, such as geography and product types. The dimension tables provide descriptive attributes that enhance the understanding of the transactional data stored in the fact tables, while also accommodating historical changes through Slowly Changing Dimensions. This schema facilitates detailed reporting and analytics, enabling the business to gain insights into customer behavior and financial performance.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `fact_transaction_2` | `column_3` | `dim_date_2` | `column_1` | Transaction references Date Dimension | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_8` | `dim_branch_2` | `column_1` | Transaction references Branch | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_5` | `dim_customer_2` | `column_1` | Transaction references Customer | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_4` | `dim_account_2` | `column_1` | Transaction references Account | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_9` | `dim_currency_2` | `column_1` | Transaction references Currency | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_7` | `dim_channel_2` | `column_1` | Transaction references Channel | 🔗 DB Foreign Key |
| `fact_transaction_2` | `column_6` | `dim_transaction_type_2` | `column_1` | Transaction references Transaction Type | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_2` | `dim_date_2` | `column_1` | Account Balance Snapshot references Date Dimension | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_6` | `dim_branch_2` | `column_1` | Account Balance Snapshot references Branch | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_4` | `dim_customer_2` | `column_1` | Account Balance Snapshot references Customer | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_3` | `dim_account_2` | `column_1` | Account Balance Snapshot references Account | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_7` | `dim_currency_2` | `column_1` | Account Balance Snapshot references Currency | 🔗 DB Foreign Key |
| `fact_account_balance_2` | `column_5` | `dim_product_2` | `column_1` | Account Balance Snapshot references Product | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_2` | `dim_customer_2` | `column_1` | Customer Account Relationship references Customer | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_3` | `dim_account_2` | `column_1` | Customer Account Relationship references Account | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_6` | `dim_date_2` | `column_1` | Customer Account Relationship references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_5` | `dim_date_2` | `column_1` | Customer Account Relationship references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_account_relationship_2` | `column_4` | `dim_relationship_type_2` | `column_1` | Customer Account Relationship references Relationship Type | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_3` | `dim_date_2` | `column_1` | Customer Interaction references Date Dimension | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_4` | `dim_customer_2` | `column_1` | Customer Interaction references Customer | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_5` | `dim_employee_2` | `column_1` | Customer Interaction references Employee | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_6` | `dim_channel_2` | `column_1` | Customer Interaction references Channel | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_7` | `dim_branch_2` | `column_1` | Customer Interaction references Branch | 🔗 DB Foreign Key |
| `fact_customer_interaction_2` | `column_8` | `dim_campaign_2` | `column_1` | Customer Interaction references Campaign | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_2` | `dim_date_2` | `column_1` | Campaign Response references Date Dimension | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_3` | `dim_customer_2` | `column_1` | Campaign Response references Customer | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_4` | `dim_campaign_2` | `column_1` | Campaign Response references Campaign | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_5` | `dim_channel_2` | `column_1` | Campaign Response references Channel | 🔗 DB Foreign Key |
| `fact_campaign_response_2` | `column_6` | `dim_product_2` | `column_1` | Campaign Response references Product | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_2` | `dim_date_2` | `column_1` | Loan Payment references Date Dimension | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_3` | `dim_account_2` | `column_1` | Loan Payment references Account | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_4` | `dim_customer_2` | `column_1` | Loan Payment references Customer | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_5` | `dim_product_2` | `column_1` | Loan Payment references Product | 🔗 DB Foreign Key |
| `fact_loan_payment_2` | `column_6` | `dim_currency_2` | `column_1` | Loan Payment references Currency | 🔗 DB Foreign Key |
| `dim_branch_2` | `column_6` | `dim_geography_2` | `column_1` | Branch references Geography | 🔗 DB Foreign Key |
| `dim_customer_2` | `column_21` | `dim_geography_2` | `column_1` | Customer references Geography | 🔗 DB Foreign Key |
| `dim_customer_2` | `column_20` | `dim_customer_segment_2` | `column_1` | Customer references Customer Segment | 🔗 DB Foreign Key |
| `dim_account_2` | `column_6` | `dim_product_2` | `column_1` | Account references Product | 🔗 DB Foreign Key |
| `dim_account_2` | `column_7` | `dim_branch_2` | `column_1` | Account references Branch | 🔗 DB Foreign Key |
| `dim_account_2` | `column_8` | `dim_currency_2` | `column_1` | Account references Currency | 🔗 DB Foreign Key |
| `dim_account_2` | `column_9` | `dim_account_status_2` | `column_1` | Account references Account Status | 🔗 DB Foreign Key |
| `dim_employee_2` | `column_10` | `dim_employee_2` | `column_1` | Employee manages Employee | 🔗 DB Foreign Key |
| `dim_employee_2` | `column_9` | `dim_branch_2` | `column_1` | Employee assigned to Branch | 🔗 DB Foreign Key |
| `dim_campaign_2` | `column_5` | `dim_channel_2` | `column_1` | Campaign references Channel | 🔗 DB Foreign Key |
| `dim_campaign_2` | `column_6` | `dim_product_2` | `column_1` | Campaign references Product | 🔗 DB Foreign Key |

## Table: `dim_date_2`

**Business Entity:** Date Dimension

This table stores date-related information, including various attributes about the date such as the day of the week, month, quarter, and year.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Date | INT | 20180101, 20180102, 20180103 | The date in YYYYMMDD format. |
| `column_2` | Date Range | DATE | — | The range of dates available in this dimension. |
| `column_3` | Day of Week | SMALLINT | 1, 2, 3 | The day of the week represented as an integer (1=Monday, 7=Sunday). |
| `column_4` | Day Name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | Name of the day in Greek. |
| `column_5` | Day of Month | SMALLINT | 1, 2, 3 | The day of the month (1-31). |
| `column_6` | Day of Year | SMALLINT | 1, 2, 3 | The day of the year (1-366). |
| `column_7` | Week of Year | SMALLINT | 1, 2, 3 | The week of the year (1-53). |
| `column_8` | Month Number | SMALLINT | 1, 2, 3 | Numeric representation of the month (1-12). |
| `column_9` | Month Name | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | The name of the month in Greek. |
| `column_10` | Quarter Number | SMALLINT | 1, 2, 3 | Numeric representation of the quarter (1-4). |
| `column_11` | Quarter Name | VARCHAR(2) | Q1, Q2, Q3 | The name of the quarter (e.g., Q1, Q2). |
| `column_12` | Year | SMALLINT | 2018, 2019, 2020 | The year represented as a four-digit integer. |
| `column_13` | Is Holiday | TINYINT(1) | 0, 1 | Flag indicating whether the date is a holiday (1 = yes, 0 = no). |
| `column_14` | Weekend Flag | TINYINT(1) | 1, 0 | Indicates if the date falls on a weekend (1=True, 0=False). |
| `column_15` | Holiday Name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | The name of the holiday if the date is a holiday. |
| `column_16` | Year (Short) | SMALLINT | 2018, 2019, 2020 | Short representation of the year (last two digits). |
| `column_17` | Fiscal Quarter | SMALLINT | 1, 2, 3 | The fiscal quarter associated with the date. |

## Table: `fact_transaction_2`

**Business Entity:** Transaction

This fact table stores transactional data, including measures and foreign key references to related dimensions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Transaction ID | BIGINT | 357, 2842, 3601 | Unique identifier for each transaction. |
| `column_2` | Transaction Number | VARCHAR(40) | TXN00000001, TXN00000002, TXN00000003 | The transaction number assigned to each transaction. |
| `column_3` | Transaction Date ID | INT | — | Foreign key referencing the date of the transaction. |
| `column_4` | Account ID | INT | — | Foreign key referencing the account associated with the transaction. |
| `column_5` | Customer ID | INT | — | Foreign key referencing the customer associated with the transaction. |
| `column_6` | Transaction Type ID | INT | — | Foreign key referencing the type of transaction. |
| `column_7` | Channel ID | INT | — | Foreign key referencing the sales channel associated with the transaction. |
| `column_8` | Branch ID | INT | — | Foreign key referencing the branch where the transaction occurred. |
| `column_9` | Currency ID | INT | — | Foreign key referencing the currency used in the transaction. |
| `column_10` | IBAN | VARCHAR(40) | GR63311970423580, GR31424496070374, GR31137823725001 | International Bank Account Number involved in the transaction. |
| `column_11` | Transaction Amount | DECIMAL(18,2) | — | The amount of the transaction. |
| `column_12` | Transaction Fee | DECIMAL(18,2) | — | The fee associated with the transaction. |
| `column_13` | Discount | DECIMAL(12,2) | — | The discount applied to the transaction, if any. |
| `column_14` | Tax Amount | DECIMAL(14,6) | — | The tax amount applied to the transaction. |
| `column_15` | Total Amount | DECIMAL(18,2) | — | The total amount of the transaction including fees and taxes. |
| `column_16` | Transaction Timestamp | DATETIME | — | The timestamp when the transaction occurred. |

## Table: `fact_account_balance_2`

**Business Entity:** Account Balance Snapshot

This fact table stores periodic snapshots of account balances, linked to various dimensions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Balance Snapshot ID | BIGINT | 1, 2, 3 | Unique identifier for each balance snapshot. |
| `column_2` | Date ID | INT | — | Foreign key referencing the date of the balance snapshot. |
| `column_3` | Account ID | INT | — | Foreign key referencing the account for which the balance is recorded. |
| `column_4` | Customer ID | INT | — | Foreign key referencing the customer associated with the account balance. |
| `column_5` | Product ID | INT | — | Foreign key referencing the product associated with the account balance. |
| `column_6` | Branch ID | INT | — | Foreign key referencing the branch associated with the account balance. |
| `column_7` | Currency ID | INT | — | Foreign key referencing the currency associated with the account balance. |
| `column_8` | Balance Amount | DECIMAL(18,2) | — | Amount representing the account balance. |
| `column_9` | Previous Balance Amount | DECIMAL(18,2) | — | Amount representing the previous balance. |
| `column_10` | Minimum Balance | DECIMAL(18,2) | — | The minimum balance recorded during the period. |
| `column_11` | Maximum Balance | DECIMAL(18,2) | — | The maximum balance recorded during the period. |
| `column_12` | Minimum Balance Amount | DECIMAL(18,2) | — | Minimum balance recorded in the snapshot. |
| `column_13` | Overdraft Amount | DECIMAL(18,2) | — | The overdraft amount if applicable. |
| `column_14` | Fees Amount | DECIMAL(18,2) | — | The total fees charged on the account during the period. |
| `column_15` | Number of Transactions | INT | 7, 18, 31 | The number of transactions processed for the account during the period. |
| `column_16` | Currency Exchange Rate | DECIMAL(18,2) | — | Exchange rate of the currency at the time of the snapshot. |
| `column_17` | Previous Currency Balance | DECIMAL(18,2) | — | The previous balance amount converted to the current currency if applicable. |

## Table: `fact_customer_account_relationship_2`

**Business Entity:** Customer Account Relationship

This factless fact table captures relationships between customers and accounts, including timestamps and relationship types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Relationship ID | BIGINT | 1, 3, 4 | Unique identifier for each customer-account relationship. |
| `column_2` | Customer ID | INT | — | Foreign key referencing the customer in the relationship. |
| `column_3` | Account ID | INT | — | Foreign key referencing the account in the relationship. |
| `column_4` | Relationship Type ID | INT | — | Foreign key referencing the type of relationship between customer and account. |
| `column_5` | Start Date ID | INT | — | Foreign key referencing the start date of the relationship. |
| `column_6` | End Date ID | INT | — | Foreign key referencing the end date of the relationship. |
| `column_7` | Relationship Duration | DECIMAL(5,2) | — | The duration of the relationship in days or months, depending on context. |
| `column_8` | Is Active | TINYINT(1) | 1, 0 | Flag indicating whether the relationship is currently active (1 = yes, 0 = no). |
| `column_9` | Relationship Count | TINYINT(1) | 1 | Count of the number of relationships for the customer-account pair. |

## Table: `fact_customer_interaction_2`

**Business Entity:** Customer Interaction

Stores data related to interactions between customers and the business, including feedback and inquiries.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Interaction ID | BIGINT | 429, 618, 742 | Unique identifier for each customer interaction record. |
| `column_2` | Interaction Number | VARCHAR(40) | INT0000001, INT0000002, INT0000003 | A unique identifier or reference code for the interaction. |
| `column_3` | Interaction Date ID | INT | — | Foreign key referencing the date of the interaction. |
| `column_4` | Customer ID | INT | — | Foreign key referencing the customer involved in the interaction. |
| `column_5` | Employee ID | INT | — | Foreign key referencing the employee who handled the interaction. |
| `column_6` | Channel ID | INT | — | Foreign key referencing the channel used for the interaction (e.g., email, phone). |
| `column_7` | Branch ID | INT | — | Foreign key referencing the branch where the interaction occurred. |
| `column_8` | Campaign ID | INT | — | Foreign key referencing the marketing campaign associated with the interaction. |
| `column_9` | Feedback Type | VARCHAR(40) | General Feedback, Account Update, Inquiry | Type of feedback provided during the interaction. |
| `column_10` | Feedback (Foreign Language) | VARCHAR(150) | Αναφορά ύποπτης συναλλαγής, Ερώτημα για επιτόκια, Αίτημα νέας κάρτας | Feedback provided in a foreign language during the interaction. |
| `column_11` | Interaction Status | VARCHAR(80) | Pending, Closed - No Action, Resolved | Current status of the interaction (e.g., resolved, pending). |
| `column_12` | Duration (Minutes) | DECIMAL(8,2) | — | Duration of the interaction measured in minutes. |
| `column_13` | Feedback Score | SMALLINT | 4, 5, 9 | Score rating given to the interaction by the customer, typically on a scale. |
| `column_14` | Is Resolved | TINYINT(1) | 1, 0 | Flag indicating whether the interaction has been resolved (1 = yes, 0 = no). |
| `column_15` | Interaction Timestamp | DATETIME | — | Timestamp when the interaction took place. |

## Table: `fact_campaign_response_2`

**Business Entity:** Campaign Response

Stores responses to marketing campaigns from customers, including interaction metrics and outcomes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Response ID | BIGINT | 733, 1097, 1691 | Unique identifier for each campaign response record. |
| `column_2` | Response Date ID | INT | — | Foreign key referencing the date the response was recorded. |
| `column_3` | Customer ID | INT | — | Foreign key referencing the customer who responded to the campaign. |
| `column_4` | Campaign ID | INT | — | Foreign key referencing the campaign associated with the response. |
| `column_5` | Channel ID | INT | — | Foreign key referencing the channel used for the response (e.g., email, social media). |
| `column_6` | Product ID | INT | — | Foreign key referencing the product related to the campaign response. |
| `column_7` | Response Type | VARCHAR(40) | Clicked, Sent, Opened | Type of response made by the customer regarding the campaign (e.g., clicked on an ad). |
| `column_8` | Is Successful | SMALLINT | 1, 0 | Flag indicating whether the response was successful (1 = yes, 0 = no). |
| `column_9` | Is Converted | SMALLINT | 0, 1 | Flag indicating whether the customer converted as a result of the campaign (1 = yes, 0 = no). |
| `column_10` | Response Amount | DECIMAL(18,2) | — | Monetary amount associated with the response, if applicable. |
| `column_11` | Response Cost | DECIMAL(18,2) | — | Cost associated with the campaign response, if applicable. |

## Table: `fact_loan_payment_2`

**Business Entity:** Loan Payment

Stores data related to payments made on loans, including amounts and dates.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Payment ID | BIGINT | 5, 38, 40 | Unique identifier for each loan payment record. |
| `column_2` | Payment Date ID | INT | — | Foreign key referencing the date of the loan payment. |
| `column_3` | Account ID | INT | — | Foreign key referencing the account associated with the loan payment. |
| `column_4` | Customer ID | INT | — | Foreign key referencing the customer making the loan payment. |
| `column_5` | Product ID | INT | — | Foreign key referencing the loan product for which the payment is made. |
| `column_6` | Currency ID | INT | — | Foreign key referencing the currency used for the loan payment. |
| `column_7` | Payment Number | INT | — | Number of the payment in the series of payment transactions for the loan. |
| `column_8` | Payment Amount | DECIMAL(18,2) | — | Total amount paid in this loan payment transaction. |
| `column_9` | Principal Amount | DECIMAL(18,2) | — | Amount of principal paid in this loan payment transaction. |
| `column_10` | Interest Amount | DECIMAL(18,2) | — | Amount of interest paid in this loan payment transaction. |
| `column_11` | Fees Amount | DECIMAL(18,2) | — | Any fees associated with this loan payment transaction. |
| `column_12` | Is Late | TINYINT(1) | 0, 1 | Flag indicating whether the loan payment was made late (1 = yes, 0 = no). |
| `column_13` | Late Days | INT | — | Number of days the payment was late, if applicable. |

## Table: `dim_customer_2`

**Business Entity:** Customer Information

This table stores detailed information about customers, including personal details, segmentation, and contact information.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Customer ID | INT | 6, 7, 8 | Unique identifier for each customer. |
| `column_2` | Customer Number | VARCHAR(30) | CUST000001, CUST000002, CUST000003 | A unique number assigned to each customer for identification purposes. |
| `column_3` | Customer Type | VARCHAR(20) | Individual, Corporate | Indicates whether the customer is an individual or a corporate entity. |
| `column_4` | First Name | VARCHAR(60) | Ευαγγελία, Βάγια, Τριαντάφυλλος | First name of the customer. |
| `column_5` | Last Name | VARCHAR(60) | Ευταξιάς, Ντότης, Πετσιά | Last name of the customer. |
| `column_6` | Full Name | VARCHAR(120) | Ευαγγελία Ευταξιάς, Βάγια Ντότης, Τριαντάφυλλος Πετσιά | Full name of the customer combining first and last names. |
| `column_7` | Legal Representative | VARCHAR(150) | Παπατρέχας-Νικολάου, Ξηροδήμα, Μπαλλή και Μακαριάδης, Κουτσουλής-Φωτογλίδης | Name of the legal representative for corporate customers. |
| `column_8` | Date of Birth | DATE | — | Date of birth of the customer. |
| `column_9` | Gender | VARCHAR(10) | F, M | Gender of the customer. |
| `column_10` | Marital Status | VARCHAR(20) | Married, Single, Widowed | Marital status of the customer. |
| `column_11` | Social Security Number | VARCHAR(20) | 537296784, 234228320, 126729712 | Social security number of the customer. |
| `column_12` | Tax Number | VARCHAR(20) | 801543651, 731689620, 635496173 | Tax identification number of the customer. |
| `column_13` | Email Address | VARCHAR(120) | agathi.charisiadis@example.com, zfountzoulas@example.com, platon94@example.org | Email address of the customer. |
| `column_14` | Phone Number | VARCHAR(30) | 2040352731, (+30) 2819 474473, 2922061611 | Primary phone number of the customer. |
| `column_15` | Mobile Number | VARCHAR(30) | (+30) 6988 619045, 2660 357209, 6937 692 390 | Mobile phone number of the customer. |
| `column_16` | Occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | Occupation of the customer. |
| `column_17` | Income Bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | Income level of the customer. |
| `column_18` | Education Level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | Highest level of education attained by the customer. |
| `column_19` | Nationality | VARCHAR(50) | Ελληνική | Nationality of the customer. |
| `column_20` | Customer Segment ID | INT | — | Foreign key to the customer segment dimension table. |
| `column_21` | Geography ID | INT | — | Foreign key to the geography dimension table. |
| `column_22` | Risk Level | VARCHAR(20) | Low, High, Medium | Indicates the risk level associated with the customer. |
| `column_23` | Validation Status | VARCHAR(20) | Verified, Expired, Pending | Status of the customer’s information validation. |
| `column_24` | Registration Date | DATE | — | Date when the customer was registered. |
| `column_25` | Channel of Registration | VARCHAR(30) | WEB, CALL, RM | Channel through which the customer was registered. |
| `column_26` | Language Preference | VARCHAR(20) | el | Preferred language of communication for the customer. |
| `column_27` | Is Active | TINYINT(1) | 0, 1 | Indicates whether the customer account is active (1 = Yes, 0 = No). |
| `column_28` | Is Deleted | TINYINT(1) | 1 | Indicates whether the customer account has been marked as deleted. |
| `column_29` | Last Updated Date | DATE | — | Date when the customer information was last updated. |
| `column_30` | End Date | DATE | — | Indicates the end date for the customer record, typically a sentinel value for active records. |
| `column_31` | Current Version | TINYINT(1) | 1 | Indicates the current version of the customer record. |
| `column_32` | Is Current | INT | 1 | Boolean flag indicating whether this is the current version of the record (1 = Yes). |

## Table: `dim_account_2`

**Business Entity:** Account Information

This table stores detailed information about accounts, including account identifiers and related attributes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Account ID | INT | 1, 15, 36 | Unique identifier for each account. |
| `column_2` | Account Number | VARCHAR(30) | ACC0000001, ACC0000002, ACC0000003 | A unique number assigned to each account for identification purposes. |
| `column_3` | IBAN | VARCHAR(40) | GR894044264842936751, GR482878447161081219, GR677335295693789711 | International Bank Account Number associated with the account. |
| `column_4` | Account Number (Secondary) | VARCHAR(34) | GR2636173050973545565, GR3497466814309063552, GR1836133584464021701 | A secondary account number for identification purposes. ⚠️ *needs feedback* |
| `column_5` | Account Type | VARCHAR(120) | — | Type of the account (e.g., savings, checking). ⚠️ *needs feedback* |
| `column_6` | Product ID | INT | — | Foreign key to the product dimension table. |
| `column_7` | Branch ID | INT | — | Foreign key to the branch dimension table. |
| `column_8` | Currency ID | INT | — | Foreign key to the currency dimension table. |
| `column_9` | Account Status ID | INT | — | Foreign key to the account status dimension table. |
| `column_10` | Open Date | DATE | — | Date when the account was opened. |
| `column_11` | Last Transaction Date | DATE | — | Date of the last transaction performed on this account. |
| `column_12` | Overdraft Limit | DECIMAL(7,4) | — | Maximum overdraft limit allowed for the account. |
| `column_13` | Balance | DECIMAL(18,2) | — | Current balance of the account. |
| `column_14` | Interest Rate | DECIMAL(18,2) | — | Interest rate applied to the account. |
| `column_15` | Is Closed | TINYINT(1) | 0, 1 | Indicates whether the account has been closed (1 = Yes, 0 = No). |
| `column_16` | Close Date | DATE | — | Date when the account was closed, if applicable. |
| `column_17` | Current Version | DATE | 1 | Indicates the current version of the account record. |
| `column_18` | Is Current | TINYINT(1) | 1 | Boolean flag indicating whether this is the current version of the record (1 = Yes). |
| `column_19` | (unresolved) | INT | 1 | The agents did not document this column. ⚠️ *needs feedback* |

## Table: `dim_currency_2`

**Business Entity:** Currency Information

This table stores information about different currencies, including symbols and types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Currency ID | INT | 1, 2, 3 | Unique identifier for each currency. |
| `column_2` | Currency Code | CHAR(3) | EUR, USD, GBP | Code representing the currency (e.g., EUR for Euro). |
| `column_3` | Currency Name | VARCHAR(50) | Ευρώ, Δολάριο ΗΠΑ, Λίρα Αγγλίας | Full name of the currency. |
| `column_4` | Currency Symbol | VARCHAR(5) | €, $, £ | Symbol used to represent the currency. |
| `column_5` | Is Active | TINYINT(1) | 1, 0 | Indicates whether the currency is currently active (1 = Yes, 0 = No). |

## Table: `dim_channel_2`

**Business Entity:** Channel Information

This table stores information about different channels used for transactions or customer interactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Channel ID | INT | 1, 2, 3 | Unique identifier for each channel. |
| `column_2` | Channel Code | VARCHAR(20) | BR, ATM, MOBILE | Code representing the channel (e.g., BR for branch, ATM for automated teller machine). |
| `column_3` | Channel Name | VARCHAR(50) | Κατάστημα, ATM, Mobile App | Full name of the channel. |
| `column_4` | Channel Type | VARCHAR(30) | Physical, Digital, Assisted | Type of channel (e.g., physical, digital, assisted). |
| `column_5` | Is Active | TINYINT(1) | 1 | Indicates whether the channel is currently active (1 = Yes). |

## Table: `dim_transaction_type_2`

**Business Entity:** Transaction Type

This table stores different types of transactions that can occur in the system, providing a reference for transaction categorization.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Transaction Type ID | INT | 1, 2, 3 | Unique identifier for each transaction type. |
| `column_2` | Transaction Code | VARCHAR(20) | DEP, WD, TRF_IN | Short code representing the transaction type (e.g., Deposit, Withdrawal, Transfer In). |
| `column_3` | Transaction Type Name | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | Full name of the transaction type in Greek. |
| `column_4` | Transaction Type Category | VARCHAR(10) | Credit, Debit | Indicates whether the transaction type is a credit or debit. |
| `column_5` | Transaction Description | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | Detailed description of the transaction type in Greek. |

## Table: `dim_product_2`

**Business Entity:** Product Information

This dimension table contains information about financial products offered by the bank, such as savings accounts, loans, and cards. It categorizes products for reporting and analysis purposes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Product ID | INT | 1, 2, 3 | Unique identifier for each product. |
| `column_2` | Product Code | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | Unique code assigned to each product. |
| `column_3` | Product Reference Code | VARCHAR(30) | P-1001, P-1002, P-1003 | Reference code used for internal tracking of products. |
| `column_4` | Product Name | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | Name of the product in Greek. |
| `column_5` | Product Type | VARCHAR(50) | Deposit, Loan, Card | Type of product, categorizing it as a deposit, loan, or card. |
| `column_6` | Product Category | VARCHAR(50) | Savings, Current, Term Deposit | Category of the product, indicating its nature. |
| `column_7` | Product Description | VARCHAR(50) | Savings Account, Current Account, Term Deposit | A detailed description of the product. |
| `column_8` | Interest Rate | DECIMAL(7,4) | — | Interest rate applicable to the product. |
| `column_9` | Minimum Balance | DECIMAL(18,2) | — | Minimum balance required to maintain the product. |
| `column_10` | Maximum Withdrawal Limit | DECIMAL(12,2) | — | Maximum limit for withdrawals from this product. |
| `column_11` | Service Fee | DECIMAL(12,2) | — | Fee associated with maintaining the product. |
| `column_12` | Effective Date | DATE | — | Date when the product became available. |
| `column_13` | Is Active | TINYINT(1) | 1 | Indicates whether the product is currently active. |
| `column_14` | Product Category Description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the product's category in Greek. |

## Table: `dim_relationship_type_2`

**Business Entity:** Relationship Type

This table categorizes different types of relationships that can exist between customers and accounts or products.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Relationship Type ID | INT | 1, 2, 3 | Unique identifier for each relationship type. |
| `column_2` | Relationship Type Code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | Code representing the type of relationship (e.g., Primary, Joint, Authorized). |
| `column_3` | Relationship Type Name | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | Full name of the relationship type in Greek. |
| `column_4` | Relationship Type Description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | Description of the relationship type in Greek. |

## Table: `dim_employee_2`

**Business Entity:** Employee Information

This table contains records of employees, including their roles, contact information, and branch assignments.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Employee ID | INT | 119, 146, 150 | Unique identifier for each employee. |
| `column_2` | Employee Code | VARCHAR(30) | EMP00001, EMP00002, EMP00003 | Code associated with the employee, used for identification. |
| `column_3` | First Name | VARCHAR(60) | Άννα, Λογοθέτης, Σωφρονία | First name of the employee. |
| `column_4` | Last Name | VARCHAR(60) | Καρανίκας, Σαουλίδης, Ψυχιάς | Last name of the employee. |
| `column_5` | Full Name | VARCHAR(120) | Άννα Καρανίκας, Λογοθέτης Σαουλίδης, Σωφρονία Ψυχιάς | Full name of the employee, combining first and last names. |
| `column_6` | Job Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | Job title of the employee. |
| `column_7` | Department | VARCHAR(80) | Private Banking, Retail Banking, Credit | Department where the employee works. |
| `column_8` | Position | VARCHAR(60) | Private Banker, Relationship Manager, Loan Officer | Position held by the employee. |
| `column_9` | Branch ID | INT | — | Foreign key referencing the branch to which the employee belongs. |
| `column_10` | Manager ID | INT | — | Foreign key referencing the employee's manager. |
| `column_11` | Email | VARCHAR(120) | ipapaeuaggelou@example.org, rousianos.zampeta@example.com, zidianakis.polyvios@example.com | Email address of the employee. |
| `column_12` | Phone Number | VARCHAR(30) | +30 6992 753481, 2550 025 717, 210 1445696 | Phone number of the employee. |
| `column_13` | Hire Date | DATE | — | Date when the employee was hired. |
| `column_14` | Termination Date | DATE | — | Date when the employee's employment was terminated (if applicable). |
| `column_15` | Is Active | TINYINT(1) | 1, 0 | Indicates if the employee is currently active (1) or inactive (0). |
| `column_16` | SCD Effective Date | DATE | — | Date from which this version of the employee record is effective. |
| `column_17` | SCD End Date | DATE | — | Date on which this version of the employee record expires (NULL means still current). |
| `column_18` | SCD Version | TINYINT(1) | 1 | Version number of the employee record for Slowly Changing Dimensions. |
| `column_19` | SCD Is Current | INT | 1 | Indicates if this is the current active version of the employee record. |

## Table: `dim_campaign_2`

**Business Entity:** Campaign

This table stores information about marketing campaigns, including their types, channels, and objectives.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Campaign ID | INT | 2, 5, 6 | Unique identifier for each campaign. |
| `column_2` | Campaign Code | VARCHAR(30) | CMP0001, CMP0002, CMP0003 | Code representing the campaign. |
| `column_3` | Campaign Name | VARCHAR(120) | Καμπάνια Απόκτηση νέων πελατών #1, Καμπάνια Προώθηση πιστωτικών καρτών #2, Καμπάνια Προώθηση στεγαστικών δανείων #3 | Name of the campaign in Greek. |
| `column_4` | Campaign Channel | VARCHAR(40) | Email, Outbound Call, Direct Mail | The channel used for the campaign. |
| `column_5` | Channel ID | INT | — | Foreign key referencing the channel used for the campaign. |
| `column_6` | Product ID | INT | — | Foreign key referencing the product associated with the campaign. |
| `column_7` | Customer Segment | VARCHAR(50) | MASS_AFF, AFFLUENT, MASS | Segment of customers targeted by the campaign. |
| `column_8` | Campaign Objective | VARCHAR(120) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | Objective of the campaign in Greek. |
| `column_9` | Budget Allocation | DECIMAL(18,2) | — | Budget allocated for the campaign. |
| `column_10` | Start Date | DATE | — | Start date of the campaign. |
| `column_11` | End Date | DATE | — | End date of the campaign. |
| `column_12` | Is Active | TINYINT(1) | 0, 1 | Indicator if the campaign is currently active. |

## Table: `dim_geography_2`

**Business Entity:** Geography

This table stores geographical information including locations and regions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Geography ID | INT | 1, 2, 3 | Unique identifier for each geographical entry. |
| `column_2` | Street Address | VARCHAR(150) | Λεωφόρος Λάμπου Μύλων 32, Πάρ. Κερκυραίων 838, Μεσοποταμιάς 2 | Street address of the geographical location in Greek. |
| `column_3` | Postal Code | VARCHAR(15) | 819 60, ΤΚ 379 40, 51161 | Postal code for the geographical location. |
| `column_4` | City | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | City name for the geographical location in Greek. |
| `column_5` | Region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | Region name for the geographical location in Greek. |
| `column_6` | Country | VARCHAR(80) | Ελλάδα | Country name for the geographical location in Greek. |
| `column_7` | Country Code | CHAR(2) | GR | Two-letter country code. |
| `column_8` | Continent | VARCHAR(30) | Europe | Continent name for the geographical location. |
| `column_9` | Latitude | DECIMAL(9,6) | — | Latitude coordinate of the geographical location. |
| `column_10` | Longitude | DECIMAL(9,6) | — | Longitude coordinate of the geographical location. |

## Table: `dim_customer_segment_2`

**Business Entity:** Customer Segment

This table provides information about different customer segments and their characteristics.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Customer Segment ID | INT | 1, 2, 3 | Unique identifier for each customer segment. |
| `column_2` | Segment Code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | Code representing the customer segment. |
| `column_3` | Segment Name | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | Name of the customer segment. |
| `column_4` | Segment Description | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | Description of the customer segment in Greek. |
| `column_5` | Ranking | SMALLINT | 1, 2, 3 | Ranking of the customer segment based on specific criteria. |
| `column_6` | Minimum Income | DECIMAL(18,2) | — | Minimum income level for the customer segment. |
| `column_7` | Maximum Income | DECIMAL(18,2) | — | Maximum income level for the customer segment. |

## Table: `dim_account_status_2`

**Business Entity:** Account Status

This table contains the status of accounts and their definitions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Account Status ID | INT | 1, 2, 3 | Unique identifier for each account status. |
| `column_2` | Account Status Code | VARCHAR(20) | ACT, DORM, FROZEN | Code representing the status of the account. |
| `column_3` | Account Status Name | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | Descriptive name of the account status in Greek. |
| `column_4` | Status Details | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | Details explaining the account status in Greek. |
| `column_5` | Is Active | TINYINT(1) | 1, 0 | Indicator if the account status is currently active. |

## Table: `dim_branch_2`

**Business Entity:** Unknown

Not documented by the agents — needs human feedback.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | (unresolved) | INT | 29, 33, 60 | The agents did not document this column. ⚠️ *needs feedback* |
| `column_2` | (unresolved) | VARCHAR(30) | BR0001, BR0002, BR0003 | The agents did not document this column. ⚠️ *needs feedback* |
| `column_3` | (unresolved) | VARCHAR(30) | B-2001, B-2002, B-2003 | The agents did not document this column. ⚠️ *needs feedback* |
| `column_4` | (unresolved) | VARCHAR(100) | Κατάστημα Αθήνα 1, Κατάστημα Ηράκλειο 2, Κατάστημα Θεσσαλονίκη 3 | The agents did not document this column. ⚠️ *needs feedback* |
| `column_5` | (unresolved) | VARCHAR(30) | Digital, Sub, Main | The agents did not document this column. ⚠️ *needs feedback* |
| `column_6` | (unresolved) | INT | 2, 6, 8 | The agents did not document this column. ⚠️ *needs feedback* |
| `column_7` | (unresolved) | VARCHAR(30) | +302862584202, 2420442299, 2107244014 | The agents did not document this column. ⚠️ *needs feedback* |
| `column_8` | (unresolved) | DATE | — | The agents did not document this column. ⚠️ *needs feedback* |
| `column_9` | (unresolved) | TINYINT(1) | 1 | The agents did not document this column. ⚠️ *needs feedback* |
