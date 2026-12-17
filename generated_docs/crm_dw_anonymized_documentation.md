# Database Documentation

## Overview

The database schema serves as a comprehensive transactional system designed to manage and analyze customer interactions, financial transactions, and marketing campaigns within a banking context. It comprises 20 tables, including 14 dimension tables that categorize key entities such as customers, accounts, and transactions, alongside 6 fact tables that capture relevant metrics and transactional data. The schema emphasizes relational integrity through well-defined foreign key relationships, enabling effective data retrieval and supporting robust reporting and analysis of customer relationships and financial activities. Overall, it facilitates streamlined customer account management and enhances insights into business processes.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `table_15` | `column_3` | `table_1` | `column_1` | Transaction references Calendar Event | 🔗 DB Foreign Key |
| `table_15` | `column_4` | `table_13` | `column_1` | Transaction references Customer | 🔗 DB Foreign Key |
| `table_15` | `column_5` | `table_12` | `column_1` | Transaction references Account | 🔗 DB Foreign Key |
| `table_15` | `column_6` | `table_7` | `column_1` | Transaction references Payment Method | 🔗 DB Foreign Key |
| `table_15` | `column_7` | `table_4` | `column_1` | Transaction references Location | 🔗 DB Foreign Key |
| `table_15` | `column_8` | `table_10` | `column_1` | Transaction references Transaction Type | 🔗 DB Foreign Key |
| `table_15` | `column_9` | `table_3` | `column_1` | Transaction references Product | 🔗 DB Foreign Key |
| `table_16` | `column_2` | `table_1` | `column_1` | Transaction Analysis references Calendar Event | 🔗 DB Foreign Key |
| `table_16` | `column_3` | `table_13` | `column_1` | Transaction Analysis references Customer | 🔗 DB Foreign Key |
| `table_16` | `column_4` | `table_12` | `column_1` | Transaction Analysis references Account | 🔗 DB Foreign Key |
| `table_16` | `column_5` | `table_9` | `column_1` | Transaction Analysis references Product | 🔗 DB Foreign Key |
| `table_16` | `column_7` | `table_3` | `column_1` | Transaction Analysis references Transaction Type | 🔗 DB Foreign Key |
| `table_17` | `column_2` | `table_12` | `column_1` | Transaction Status references Account | 🔗 DB Foreign Key |
| `table_17` | `column_3` | `table_13` | `column_1` | Transaction Status references Customer | 🔗 DB Foreign Key |
| `table_17` | `column_5` | `table_1` | `column_1` | Transaction Status references Calendar Event | 🔗 DB Foreign Key |
| `table_18` | `column_3` | `table_1` | `column_1` | Customer Interaction Record references Customer | 🔗 DB Foreign Key |
| `table_18` | `column_7` | `table_10` | `column_1` | Customer Interaction Record references Branch | 🔗 DB Foreign Key |
| `table_18` | `column_5` | `table_11` | `column_1` | Customer Interaction Record references Account | 🔗 DB Foreign Key |
| `table_18` | `column_4` | `table_12` | `column_1` | Customer Interaction Record references Campaign | 🔗 DB Foreign Key |
| `table_18` | `column_8` | `table_14` | `column_1` | Customer Interaction Record references Product | 🔗 DB Foreign Key |
| `table_18` | `column_6` | `table_4` | `column_1` | Customer Interaction Record references Branch | 🔗 DB Foreign Key |
| `table_19` | `column_2` | `table_1` | `column_1` | Campaign Response Record references Customer | 🔗 DB Foreign Key |
| `table_19` | `column_3` | `table_12` | `column_1` | Campaign Response Record references Campaign | 🔗 DB Foreign Key |
| `table_19` | `column_4` | `table_14` | `column_1` | Campaign Response Record references Product | 🔗 DB Foreign Key |
| `table_19` | `column_5` | `table_4` | `column_1` | Campaign Response Record references Branch | 🔗 DB Foreign Key |
| `table_19` | `column_6` | `table_9` | `column_1` | Campaign Response Record references Product | 🔗 DB Foreign Key |
| `table_20` | `column_2` | `table_1` | `column_1` | Transaction Record references Customer | 🔗 DB Foreign Key |
| `table_20` | `column_4` | `table_12` | `column_1` | Transaction Record references Campaign | 🔗 DB Foreign Key |
| `table_20` | `column_3` | `table_13` | `column_1` | Transaction Record references Transaction Type | 🔗 DB Foreign Key |
| `table_20` | `column_6` | `table_3` | `column_1` | Transaction Record references Product | 🔗 DB Foreign Key |
| `table_20` | `column_5` | `table_9` | `column_1` | Transaction Record references Product | 🔗 DB Foreign Key |
| `table_10` | `column_6` | `table_2` | `column_1` | Branch references Location | 🔗 DB Foreign Key |
| `table_12` | `column_21` | `table_2` | `column_1` | Customer Information references Contact Information | 🔗 DB Foreign Key |
| `table_12` | `column_20` | `table_5` | `column_1` | Customer Information references Account Information | 🔗 DB Foreign Key |
| `table_13` | `column_6` | `table_9` | `column_1` | Account Information references Customer | 🔗 DB Foreign Key |
| `table_13` | `column_7` | `table_10` | `column_1` | Account Information references Account Type | 🔗 DB Foreign Key |
| `table_13` | `column_8` | `table_3` | `column_1` | Account Information references Currency | 🔗 DB Foreign Key |
| `table_13` | `column_9` | `table_6` | `column_1` | Account Information references Bank | 🔗 DB Foreign Key |
| `table_11` | `column_9` | `table_10` | `column_1` | Employees reports to Branch | 🔗 DB Foreign Key |
| `table_11` | `column_10` | `table_11` | `column_1` | Employees manages Employees | 🔗 DB Foreign Key |
| `table_14` | `column_5` | `table_4` | `column_1` | Campaign references Campaign Type | 🔗 DB Foreign Key |
| `table_14` | `column_6` | `table_9` | `column_1` | Campaign references Target Segment | 🔗 DB Foreign Key |
| `table_16` | `column_6` | `table_10` | `column_1` | Sales references Payment Method | 🔗 DB Foreign Key |
| `table_17` | `column_4` | `table_8` | `column_1` | Sales references Branch | 🔗 DB Foreign Key |
| `table_17` | `column_6` | `table_1` | `column_1` | Sales references Date | 🔗 DB Foreign Key |

## Table: `table_1`

**Business Entity:** Date Dimension

This table holds various attributes related to dates, including identifiers, fiscal periods, and additional metadata.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | date_id | INT | 20180101, 20180102, 20180103 | Unique identifier for each date entry. |
| `column_2` | date | DATE | — | The actual date value. |
| `column_3` | fiscal_period | SMALLINT | 1, 2, 3 | Fiscal period number. |
| `column_4` | day_name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | The name of the day in Greek. |
| `column_5` | quarter | SMALLINT | 1, 2, 3 | Quarter of the year (1-4). |
| `column_6` | week_number | SMALLINT | 1, 2, 3 | The week number of the year. |
| `column_7` | day_of_month | SMALLINT | 1, 2, 3 | The day of the month. |
| `column_8` | day_of_week | SMALLINT | 1, 2, 3 | The day of the week (1=Monday). |
| `column_9` | month_name | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | The name of the month in Greek. |
| `column_10` | year | SMALLINT | 1, 2, 3 | The year of the date. |
| `column_11` | fiscal_quarter | VARCHAR(2) | Q1, Q2, Q3 | Fiscal quarter identifier. |
| `column_12` | calendar_year | SMALLINT | 2018, 2019, 2020 | The calendar year. |
| `column_13` | is_holiday | TINYINT(1) | 0, 1 | Flag indicating if the date is a holiday. |
| `column_14` | outstanding_balance | TINYINT(1) | 1, 0 | Outstanding balance status of an account. |
| `column_15` | holiday_name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | Name of the holiday on this date, if any. |
| `column_16` | fiscal_year | SMALLINT | 2018, 2019, 2020 | The fiscal year associated with this date. |
| `column_17` | day_of_year | SMALLINT | 1, 2, 3 | The day of the year (1-365). |

## Table: `table_15`

**Business Entity:** Transaction

This table records transaction details including identifiers, amounts, and foreign keys linking to various dimensions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | transaction_id | BIGINT | 357, 2842, 3601 | Unique identifier for each transaction. |
| `column_2` | transaction_number | VARCHAR(40) | TXN00000001, TXN00000002, TXN00000003 | Transaction reference number. |
| `column_3` | date_id | INT | — | Foreign key referencing the date dimension. |
| `column_4` | customer_id | INT | — | Foreign key referencing the customer dimension. |
| `column_5` | account_id | INT | — | Foreign key referencing the account dimension. |
| `column_6` | product_id | INT | — | Foreign key referencing the product dimension. |
| `column_7` | location_id | INT | — | Foreign key referencing the location dimension. |
| `column_8` | Payment Method ID | INT | — | Foreign key linking to the Payment Method dimension. |
| `column_9` | transaction_description | VARCHAR(40) | — | Description of the transaction. |
| `column_10` | amount | DECIMAL(18,2) | — | Total amount of the transaction. |
| `column_11` | discount_amount | DECIMAL(18,2) | — | Discount applied to the transaction. |
| `column_12` | tax_amount | DECIMAL(12,2) | — | Tax amount applied to the transaction. |
| `column_13` | shipping_amount | DECIMAL(14,6) | — | Shipping charges for the transaction. |
| `column_14` | net_amount | DECIMAL(18,2) | — | Net amount after discounts and taxes. |
| `column_15` | created_at | DATETIME | — | Timestamp when the transaction was created. |
| `column_16` | updated_at | DATETIME | — | Timestamp when the transaction was last updated. |

## Table: `table_16`

**Business Entity:** Sales Summary

This table summarizes sales data including various measures and foreign key references to dimensions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | sales_summary_id | BIGINT | 1, 2, 3 | Unique identifier for each sales summary record. |
| `column_2` | date_id | INT | — | Foreign key referencing the date dimension. |
| `column_3` | customer_id | INT | — | Foreign key referencing the customer dimension. |
| `column_4` | product_id | INT | — | Foreign key referencing the product dimension. |
| `column_5` | location_id | INT | — | Foreign key referencing the location dimension. |
| `column_6` | sales_person_id | INT | — | Foreign key referencing the sales person dimension. |
| `column_7` | quantity_sold | DECIMAL(18,2) | — | Total quantity of items sold. |
| `column_8` | sales_amount | DECIMAL(18,2) | — | Total sales amount. |
| `column_9` | discount_amount | DECIMAL(18,2) | — | Total discount amount applied. |
| `column_10` | tax_amount | DECIMAL(18,2) | — | Total tax amount applied. |
| `column_11` | net_sales_amount | DECIMAL(18,2) | — | Net sales amount after discounts and taxes. |
| `column_12` | return_amount | DECIMAL(18,2) | — | Total return amount for sales. |
| `column_13` | created_at | DATETIME | — | Timestamp when the sales summary was created. |
| `column_14` | updated_at | DATETIME | — | Timestamp when the sales summary was last updated. |
| `column_15` | status | TINYINT(1) | — | Status of the sales summary (active/inactive). |
| `column_16` | notes | VARCHAR(255) | — | Additional notes regarding the sales summary. |
| `column_17` | sales_channel | VARCHAR(50) | — | Sales channel through which the sale was made. |

## Table: `table_17`

**Business Entity:** Transaction Summary

This table summarizes key metrics related to transactions, including financial indicators and relationships to other entities.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | transaction_summary_id | BIGINT | 1, 3, 4 | Unique identifier for each transaction summary entry. |
| `column_2` | customer_id | INT | — | Foreign key linking to the customer associated with this transaction summary. |
| `column_3` | account_id | INT | — | Foreign key linking to the account associated with this transaction summary. |
| `column_4` | product_id | INT | — | Foreign key linking to the product associated with this transaction summary. |
| `column_5` | transaction_group_id | INT | — | Foreign key linking to the group of transactions associated with this summary. |
| `column_6` | accounting_period_id | INT | — | Foreign key linking to the accounting period for this transaction summary. |
| `column_7` | summary_amount | DECIMAL(5,2) | — | Summary amount for the transaction, possibly total or average. |
| `column_8` | is_active | TINYINT(1) | 1, 0 | Flag indicating if the transaction summary is currently active. |
| `column_9` | is_processed | TINYINT(1) | 1 | Flag indicating if the transaction summary has been processed. |

## Table: `table_18`

**Business Entity:** Customer Interaction

This table captures various interactions with customers, including inquiries and updates regarding their accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | id | BIGINT | 429, 618, 742 | Unique identifier for each interaction record. |
| `column_2` | interaction_code | VARCHAR(40) | INT0000001, INT0000002, INT0000003 | Code representing the type of interaction. |
| `column_3` | customer_id | INT | — | Foreign key reference to the customer involved in the interaction. |
| `column_4` | account_id | INT | — | Foreign key reference to the account related to the interaction. |
| `column_5` | agent_id | INT | — | Foreign key reference to the agent handling the interaction. |
| `column_6` | product_id | INT | — | Foreign key reference to the product related to the interaction. |
| `column_7` | branch_id | INT | — | Foreign key reference to the branch where the interaction took place. |
| `column_8` | interaction_description | VARCHAR(150) | General Feedback, Account Update, Inquiry | Description of the interaction. |
| `column_9` | additional_info | VARCHAR(255) | Αναφορά ύποπτης συναλλαγής, Ερώτημα για επιτόκια, Αίτημα νέας κάρτας | Additional information related to the interaction. |
| `column_10` | status | VARCHAR(50) | Pending, Closed - No Action, Resolved | Current status of the interaction. |
| `column_11` | priority_level | TINYINT(1) | 1, 0 | Priority level of the interaction (1=High, 0=Low). |
| `column_12` | interaction_date | DATETIME | — | Date and time when the interaction occurred. |
| `column_13` | duration_minutes | INT | 4, 5, 9 | Duration of the interaction in minutes. |
| `column_14` | follow_up_required | TINYINT(1) | 1, 0 | Indicator of whether follow-up is required (1=True, 0=False). |
| `column_15` | created_at | DATETIME | — | Timestamp of when the interaction record was created. |

## Table: `table_19`

**Business Entity:** Email Campaign Responses

This table captures responses to email campaigns, detailing how recipients interacted with the emails sent to them.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Response ID | BIGINT | 733, 1097, 1691 | Unique identifier for each email campaign response. |
| `column_2` | Campaign ID | INT | — | References the email campaign associated with the response. |
| `column_3` | Recipient ID | INT | — | References the recipient of the email campaign. |
| `column_4` | Status ID | INT | — | References the status of the response (e.g., opened, clicked). |
| `column_5` | Source ID | INT | — | References the source of the email campaign. |
| `column_6` | Email Template ID | INT | — | References the email template used in the campaign. |
| `column_7` | Opened | TINYINT(1) | Clicked, Sent, Opened | Indicates if the email was opened by the recipient. |
| `column_8` | Clicked | TINYINT(1) | 1, 0 | Indicates if the recipient clicked on a link within the email. |
| `column_9` | Replied | TINYINT(1) | 0, 1 | Indicates if the recipient replied to the email. |
| `column_10` | Open Rate | DECIMAL(18,2) | — | Rate at which the email was opened, expressed as a percentage. |
| `column_11` | Click Rate | DECIMAL(18,2) | — | Rate at which links in the email were clicked, expressed as a percentage. |

## Table: `table_20`

**Business Entity:** Customer Transactions

This table records transactions associated with customers, capturing various details about the transactions and the related accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Transaction ID | BIGINT | 5, 38, 40 | Unique identifier for each customer transaction. |
| `column_2` | Account ID | INT | — | References the account associated with the transaction. |
| `column_3` | Transaction Type ID | INT | — | References the type of transaction (e.g., deposit, withdrawal). |
| `column_4` | Source ID | INT | — | References the source of the transaction. |
| `column_5` | Branch ID | INT | — | References the branch where the transaction occurred. |
| `column_6` | Product ID | INT | — | References the product involved in the transaction. |
| `column_7` | Transaction Amount | DECIMAL(18,2) | — | The amount of money involved in the transaction. |
| `column_8` | Fee | DECIMAL(18,2) | — | Any fees associated with the transaction. |
| `column_9` | Discount | DECIMAL(18,2) | — | Any discounts applied to the transaction. |
| `column_10` | Total Amount | DECIMAL(18,2) | — | The total amount after fees and discounts are applied. |
| `column_11` | Status | TINYINT(1) | 0, 1 | Indicates the status of the transaction (e.g., completed, pending). |

## Table: `table_12`

**Business Entity:** Customer Information

This table contains detailed information about customers, including personal attributes, contact details, and account statuses.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | ID | INT | 6, 7, 8 | Unique identifier for each customer |
| `column_2` | Customer Code | VARCHAR(30) | CUST000001, CUST000002, CUST000003 | A unique code assigned to each customer |
| `column_3` | Customer Type | VARCHAR(15) | Individual, Corporate | Indicates whether the customer is an individual or a corporate entity |
| `column_4` | First Name | VARCHAR(50) | Ευαγγελία, Βάγια, Τριαντάφυλλος | First name of the customer |
| `column_5` | Last Name | VARCHAR(50) | Ευταξιάς, Ντότης, Πετσιά | Last name of the customer |
| `column_6` | Full Name | VARCHAR(50) | Ευαγγελία Ευταξιάς, Βάγια Ντότης, Τριαντάφυλλος Πετσιά | Full name comprising first and last name |
| `column_7` | Legal Representative | VARCHAR(50) | Παπατρέχας-Νικολάου, Ξηροδήμα, Μπαλλή και Μακαριάδης, Κουτσουλής-Φωτογλίδης | Name of the legal representative for corporate customers |
| `column_8` | Date of Birth | DATE | — | Date of birth of the customer |
| `column_9` | Gender | VARCHAR(1) | F, M | Gender of the customer |
| `column_10` | Marital Status | VARCHAR(15) | Married, Single, Widowed | Marital status of the customer |
| `column_11` | Tax Identification Number | VARCHAR(15) | 537296784, 234228320, 126729712 | Tax identification number of the customer |
| `column_12` | Social Security Number | VARCHAR(15) | 801543651, 731689620, 635496173 | Social security number of the customer |
| `column_13` | Email Address | VARCHAR(100) | agathi.charisiadis@example.com, zfountzoulas@example.com, platon94@example.org | Email address for contacting the customer |
| `column_14` | Phone Number | VARCHAR(15) | 2040352731, (+30) 2819 474473, 2922061611 | Primary phone number for the customer |
| `column_15` | Mobile Number | VARCHAR(15) | (+30) 6988 619045, 2660 357209, 6937 692 390 | Mobile number for contacting the customer |
| `column_16` | Profession | VARCHAR(50) | Δικηγόρος, Ιατρός, Συνταξιούχος | Profession or occupation of the customer |
| `column_17` | Income Bracket | VARCHAR(15) | <15K, 30K-50K, 50K-100K | Income level of the customer |
| `column_18` | Education Level | VARCHAR(50) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | Highest level of education attained by the customer |
| `column_19` | Nationality | VARCHAR(30) | Ελληνική | Customer's nationality |
| `column_20` | FK to table_5 | INT | — | Foreign key reference to another entity |
| `column_21` | FK to table_2 | INT | — | Foreign key reference to another entity |
| `column_22` | Risk Level | VARCHAR(10) | Low, High, Medium | Risk assessment level of the customer |
| `column_23` | Status | VARCHAR(10) | Verified, Expired, Pending | Current status of the customer's account |
| `column_24` | Last Updated | DATE | — | Last updated date for the customer record |
| `column_25` | Channel | VARCHAR(10) | WEB, CALL, RM | The channel through which the customer was acquired |
| `column_26` | Language | VARCHAR(2) | el | Preferred language of the customer |
| `column_27` | Is Active | TINYINT(1) | 0, 1 | Indicates whether the customer account is active or not |
| `column_28` | Is Verified | TINYINT(1) | 1 | Indicates whether the customer account is verified |
| `column_29` | Created At | DATE | — | Account creation date for the customer |
| `column_30` | End Date | DATE | — | End date for the customer account (if applicable) |
| `column_31` | Is Active | TINYINT(1) | 1 | Indicates whether the customer account is active or not |
| `column_32` | Is Default | TINYINT(1) | 1 | Indicates whether this is the default account for the customer |

## Table: `table_13`

**Business Entity:** Account Information

This table stores information about customer accounts, including account numbers, types, and associated customer details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | ID | INT | 1, 15, 36 | Unique identifier for each account |
| `column_2` | Account Number | VARCHAR(30) | ACC0000001, ACC0000002, ACC0000003 | Unique account number for each account |
| `column_3` | IBAN | VARCHAR(34) | GR894044264842936751, GR482878447161081219, GR677335295693789711 | International Bank Account Number |
| `column_4` | Account Type | VARCHAR(30) | GR2636173050973545565, GR3497466814309063552, GR1836133584464021701 | Type of account being held |
| `column_5` | Balance | DECIMAL(18,2) | — | Current balance of the account ⚠️ *needs feedback* |
| `column_6` | FK to table_9 | INT | — | Foreign key reference to another entity |
| `column_7` | FK to table_10 | INT | — | Foreign key reference to another entity |
| `column_8` | FK to table_3 | INT | — | Foreign key reference to another entity |
| `column_9` | FK to table_6 | INT | — | Foreign key reference to another entity |
| `column_10` | Created At | DATE | — | Date when the account was created |
| `column_11` | Updated At | DATE | — | Date when the account was last updated |
| `column_12` | Minimum Balance | DECIMAL(18,2) | — | Minimum balance requirement for the account |
| `column_13` | Overdraft Limit | DECIMAL(18,2) | — | Overdraft limit for the account |
| `column_14` | Is Active | TINYINT(1) | 0, 1 | Indicates whether the account is active |
| `column_15` | Is Default | TINYINT(1) | 1 | Indicates whether this is the default account |
| `column_16` | Created At | DATE | — | Date when the account was created |
| `column_17` | Updated At | DATE | — | Date when the account was last updated |
| `column_18` | Is Closed | TINYINT(1) | 0, 1 | Indicates whether the account has been closed |
| `column_19` | Is Locked | TINYINT(1) | 1 | Indicates whether the account is locked due to inactivity or other reasons |

## Table: `table_7`

**Business Entity:** Account Transaction Types

This table contains different types of transactions that can occur within accounts, such as deposits, withdrawals, and transfers. Each transaction type is associated with a description and category.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Transaction Type ID | INT | 1, 2, 3 | Unique identifier for each type of transaction. |
| `column_2` | Transaction Type Code | VARCHAR(15) | DEP, WD, TRF_IN | Code representing the type of transaction (e.g., Deposit, Withdrawal, Transfer In). |
| `column_3` | Transaction Type Name | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | Human-readable name for the transaction type in Greek. |
| `column_4` | Transaction Direction | VARCHAR(10) | Credit, Debit | Indicates whether the transaction type is a credit or debit. |
| `column_5` | Transaction Type Description | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | Detailed description of the transaction type in Greek. |

## Table: `table_8`

**Business Entity:** Account Ownership Types

This table describes the various types of ownership for accounts, detailing the roles of individuals associated with each account. It categorizes account holders based on their rights and relationships to the account.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Ownership Type ID | INT | 1, 2, 3 | Unique identifier for each type of account ownership. |
| `column_2` | Ownership Type Code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | Code representing the type of account ownership. |
| `column_3` | Ownership Type Name | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | Human-readable name for the ownership type in Greek. |
| `column_4` | Ownership Type Description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | Detailed description of the ownership type in Greek. |

## Table: `table_9`

**Business Entity:** Bank Products

This table contains information about various banking products offered, including different types of accounts and their characteristics. It categorizes products based on their types and associated attributes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Product ID | INT | 1, 2, 3 | Unique identifier for each banking product. |
| `column_2` | Product Code | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | Code representing the banking product. |
| `column_3` | Product Name | VARCHAR(30) | P-1001, P-1002, P-1003 | Human-readable name for the banking product. |
| `column_4` | Product Description | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | Description of the banking product in Greek. |
| `column_5` | Product Type | VARCHAR(50) | Deposit, Loan, Card | Type of product (e.g., Deposit, Loan, Credit Card). |
| `column_6` | Account Subtype | VARCHAR(50) | Savings, Current, Term Deposit | Subtype of the account associated with the banking product. |
| `column_7` | Account Description | VARCHAR(50) | Savings Account, Current Account, Term Deposit | Description of the account type in English. |
| `column_8` | Interest Rate | DECIMAL(7,4) | — | Interest rate associated with the banking product. |
| `column_9` | Minimum Balance | DECIMAL(18,2) | — | Minimum balance required for the banking product. |
| `column_10` | Maximum Withdrawals | DECIMAL(12,2) | — | Maximum number of withdrawals allowed for the banking product. |
| `column_11` | Monthly Fee | DECIMAL(12,2) | — | Monthly fee associated with the banking product. |
| `column_12` | Product Availability Date | DATE | — | Date from which the product is available. |
| `column_13` | Is Active | TINYINT(1) | 1 | Indicates whether the banking product is currently active. |
| `column_14` | Product Description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the banking product in Greek. |

## Table: `table_11`

**Business Entity:** Employees

This table contains information about employees, including their roles, contact details, and associated banking departments. It details employee attributes and their relationships to various banking functions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Employee ID | INT | 119, 146, 150 | Unique identifier for each employee. |
| `column_2` | Employee Code | VARCHAR(30) | EMP00001, EMP00002, EMP00003 | Code representing the employee. |
| `column_3` | First Name | VARCHAR(60) | Άννα, Λογοθέτης, Σωφρονία | First name of the employee. |
| `column_4` | Last Name | VARCHAR(60) | Καρανίκας, Σαουλίδης, Ψυχιάς | Last name of the employee. |
| `column_5` | Full Name | VARCHAR(120) | Άννα Καρανίκας, Λογοθέτης Σαουλίδης, Σωφρονία Ψυχιάς | Full name of the employee. |
| `column_6` | Job Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | Job title of the employee. |
| `column_7` | Department | VARCHAR(80) | Private Banking, Retail Banking, Credit | Department in which the employee works. |
| `column_8` | Position Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | Position title of the employee within the department. |
| `column_9` | Manager ID | INT | — | Identifier for the employee's manager, referencing the Employee ID in the same table. |
| `column_10` | Branch ID | INT | — | Identifier for the branch where the employee works, referencing the Branch table. |
| `column_11` | Email | VARCHAR(120) | ipapaeuaggelou@example.org, rousianos.zampeta@example.com, zidianakis.polyvios@example.com | Email address of the employee. |
| `column_12` | Phone Number | VARCHAR(30) | +30 6992 753481, 2550 025 717, 210 1445696 | Contact phone number of the employee. |
| `column_13` | Hire Date | DATE | — | The date the employee was hired. |
| `column_14` | Termination Date | DATE | — | The date the employee was terminated, if applicable. |
| `column_15` | Is Active | TINYINT(1) | 1 | Indicates whether the employee is currently active. |
| `column_16` | Created At | DATE | — | The date the employee record was created. |
| `column_17` | Updated At | DATE | — | The last date the employee record was updated. |
| `column_18` | Version | TINYINT(1) | 1 | Version indicator for the employee record. |
| `column_19` | Is Deleted | TINYINT(1) | 1 | Indicates whether the employee record is marked as deleted. |

## Table: `table_14`

**Business Entity:** Campaigns

This table stores information about marketing campaigns, including their types, target audiences, and objectives.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | campaign_id | INT | 2, 5, 6 | Unique identifier for each campaign. |
| `column_2` | campaign_code | VARCHAR(30) | CMP0001, CMP0002, CMP0003 | Unique code assigned to the campaign. |
| `column_3` | campaign_name | VARCHAR(50) | Καμπάνια Απόκτηση νέων πελατών #1, Καμπάνια Προώθηση πιστωτικών καρτών #2, Καμπάνια Προώθηση στεγαστικών δανείων #3 | Descriptive name of the campaign. |
| `column_4` | campaign_type | VARCHAR(20) | Email, Outbound Call, Direct Mail | The method used to conduct the campaign. |
| `column_5` | target_audience_id | INT | — | Foreign key referencing the target audience for the campaign. |
| `column_6` | objective_id | INT | — | Foreign key referencing the objective associated with the campaign. |
| `column_7` | audience_segment | VARCHAR(15) | MASS_AFF, AFFLUENT, MASS | Segment of the audience targeted by the campaign. |
| `column_8` | campaign_objective | VARCHAR(255) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | Description of the main objective of the campaign. |
| `column_9` | budget_range | DECIMAL(18,2) | — | The budget allocated for the campaign. |
| `column_10` | start_date | DATE | — | The date when the campaign starts. |
| `column_11` | end_date | DATE | — | The date when the campaign ends. |
| `column_12` | is_active | TINYINT(1) | 0, 1 | Flag indicating whether the campaign is currently active. |

## Table: `table_2`

**Business Entity:** Addresses

This table contains address details for various entities, including postal codes and regions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | address_id | INT | 1, 2, 3 | Unique identifier for each address. |
| `column_2` | street_address | VARCHAR(150) | Λεωφόρος Λάμπου Μύλων 32, Πάρ. Κερκυραίων 838, Μεσοποταμιάς 2 | Street address of the location. |
| `column_3` | postal_code | VARCHAR(15) | 819 60, ΤΚ 379 40, 51161 | Postal code for the address. |
| `column_4` | city | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | City where the address is located. |
| `column_5` | region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | Region of the address. |
| `column_6` | country | VARCHAR(80) | Ελλάδα | Country of the address. |
| `column_7` | country_code | CHAR(2) | GR | ISO code for the country. |
| `column_8` | continent | VARCHAR(30) | Europe | Continent where the address is located. |
| `column_9` | latitude | DECIMAL(9,6) | — | Latitude coordinate of the address. |
| `column_10` | longitude | DECIMAL(9,6) | — | Longitude coordinate of the address. |

## Table: `table_5`

**Business Entity:** Customer Segments

This table defines different customer segments based on their characteristics and financial behavior.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | segment_id | INT | 1, 2, 3 | Unique identifier for each customer segment. |
| `column_2` | segment_code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | Code representing the customer segment. |
| `column_3` | segment_name | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | Name of the customer segment. |
| `column_4` | segment_description | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | Description of the customer segment. |
| `column_5` | min_income | SMALLINT | 1, 2, 3 | Minimum income threshold for the segment. |
| `column_6` | max_income_level | DECIMAL(18,2) | — | Maximum income level for the segment. |
| `column_7` | average_income | DECIMAL(18,2) | — | Average income of the segment. |

## Table: `table_6`

**Business Entity:** Account Statuses

This table records the status of accounts and their respective descriptions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | status_id | INT | 1, 2, 3 | Unique identifier for each account status. |
| `column_2` | status_code | VARCHAR(20) | ACT, DORM, FROZEN | Code representing the account status. |
| `column_3` | status_name | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | Name of the status. |
| `column_4` | status_description | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | Detailed description of the account status. |
| `column_5` | is_default | TINYINT(1) | 1, 0 | Flag indicating if this is the default status. |

## Table: `table_10`

**Business Entity:** Branch Information

This table contains information about different branches, including their identifiers and contact details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Branch ID | INT | 29, 33, 60 | Unique identifier for each branch. |
| `column_2` | Branch Code | VARCHAR(30) | BR0001, BR0002, BR0003 | Code representing the branch. |
| `column_3` | Branch Name | VARCHAR(30) | B-2001, B-2002, B-2003 | Name of the branch. |
| `column_4` | Branch Location | VARCHAR(100) | Κατάστημα Αθήνα 1, Κατάστημα Ηράκλειο 2, Κατάστημα Θεσσαλονίκη 3 | Physical location of the branch. |
| `column_5` | Branch Type | VARCHAR(30) | Digital, Sub, Main | Type of branch, indicating whether it's a main, sub, or digital branch. |
| `column_6` | Related Table 2 ID | INT | — | Foreign key referencing another related table (table_2). |
| `column_7` | Branch Phone Number | VARCHAR(30) | +302862584202, 2420442299, 2107244014 | Contact phone number for the branch. |
| `column_8` | Established Date | DATE | — | Date when the branch was established. |
| `column_9` | Is Active | TINYINT(1) | 1 | Indicates whether the branch is currently active (1) or not (0). |

## Table: `table_3`

**Business Entity:** Related Information

This table contains various related information associated with the entities in the database.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Related Info ID | INT | — | Unique identifier for the related information. |
| `column_2` | Related Code | CHAR(3) | — | Code representing the type of related information. |
| `column_3` | Description | VARCHAR(50) | — | Description of the related information. |
| `column_4` | Additional Info | VARCHAR(5) | — | Additional information related to the entry. |
| `column_5` | Is Active | TINYINT(1) | 0 | Indicates whether this related information is currently active (1) or not (0). |

## Table: `table_4`

**Business Entity:** Service Information

This table contains information about various services offered.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `column_1` | Service ID | INT | — | Unique identifier for each service. |
| `column_2` | Service Name | VARCHAR(20) | Service 1, Service 2, Service 3 | Name of the service. |
| `column_3` | Service Description | VARCHAR(50) | Description 1, Description 2, Description 3 | Description of the service offered. |
| `column_4` | Service Type | VARCHAR(30) | Type A, Type B, Type C | Type of the service. |
| `column_5` | Is Active | TINYINT(1) | 1 | Indicates whether the service is currently active (1) or not (0). |
