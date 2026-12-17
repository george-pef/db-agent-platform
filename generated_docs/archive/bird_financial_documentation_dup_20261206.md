# Database Documentation

## Overview

The database schema serves as a comprehensive financial management system that integrates key entities such as accounts, clients, transactions, and loans. It facilitates the management of client accounts and their financial activities by establishing relationships among these entities through foreign keys. This interconnected structure allows for efficient tracking of transactions and loan processing, ensuring a cohesive approach to financial oversight and client service.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `account` | `district_id` | `district` | `district_id` | Account references District | 🔗 DB Foreign Key |
| `disp` | `client_id` | `client` | `client_id` | Dispensation references Client | 🔗 DB Foreign Key |
| `disp` | `account_id` | `account` | `account_id` | Dispensation references Account | 🔗 DB Foreign Key |
| `loan` | `account_id` | `account` | `account_id` | Loan references Account | 🔗 DB Foreign Key |
| `order` | `account_id` | `account` | `account_id` | Order references Account | 🔗 DB Foreign Key |
| `trans` | `account_id` | `account` | `account_id` | Transaction references Account | 🔗 DB Foreign Key |
| `client` | `district_id` | `district` | `district_id` | Client references District | 🔗 DB Foreign Key |
| `card` | `disp_id` | `disp` | `disp_id` | Card references Dispensation | 🔗 DB Foreign Key |

## Table: `account`

**Business Entity:** Account

This table stores information about accounts including associated district, frequency of payments, and relevant dates.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_id` | Account ID | INT | — | Unique identifier for each account. |
| `district_id` | District ID | INT | — | Identifier for the district associated with the account. |
| `frequency` | Payment Frequency | TEXT | POPLATEK MESICNE, POPLATEK TYDNE, POPLATEK PO OBRATU | Indicates how often payments are made for this account. |
| `date` | Account Date | DATE | — | Date associated with the account, possibly the opening date. |

## Table: `district`

**Business Entity:** District

This table contains demographic or geographic information related to districts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `district_id` | District ID | int | — | Unique identifier for each district. |
| `A2` | District Name | text | Hl.m. Praha, Benesov, Beroun | Name of the district. |
| `A3` | Region | text | Prague, central Bohemia, south Bohemia | Region where the district is located. |
| `A4` | Postal Code | text | 1204953, 88884, 75232 | Postal code for the district. |
| `A5` | Population Density | text | 0, 80, 55 | Population density of the district. |
| `A6` | Area Size | text | 0, 26, 29 | Size of the district area. |
| `A7` | Number of Schools | text | 0, 6, 4 | Count of schools in the district. |
| `A8` | District Rank | int | 1, 2, 3 | Rank of the district based on certain criteria. |
| `A9` | Number of Hospitals | int | 1, 5, 6 | Count of hospitals in the district. |
| `A10` | Average Income | double | — | Average income level in the district. |
| `A11` | Number of Universities | int | 12541, 8507, 8980 | Count of universities in the district. |
| `A12` | Unemployment Rate | double | — | Unemployment rate in the district. |
| `A13` | Average Age | double | — | Average age of residents in the district. |
| `A14` | Number of Parks | int | 167, 132, 111 | Count of parks in the district. |
| `A15` | Crime Rate | int | 85677, 2159, 2824 | Crime rate in the district. |
| `A16` | Average Family Size | int | 99107, 2674, 2813 | Average family size in the district. |

## Table: `disp`

**Business Entity:** Dispensation

This table records information about dispensations associated with clients and their accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `disp_id` | Dispensation ID | int | — | Unique identifier for each dispensation. |
| `client_id` | Client ID | int | — | Identifier for the client associated with this dispensation. |
| `account_id` | Account ID | int | — | Identifier for the account associated with this dispensation. |
| `type` | Dispensation Type | text | OWNER, DISPONENT | Type of dispensation (e.g., owner or disponent). |

## Table: `loan`

**Business Entity:** Loan

This table contains information about loans taken against accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `loan_id` | Loan ID | int | — | Unique identifier for each loan. |
| `account_id` | Account ID | int | — | Identifier for the account associated with this loan. |
| `date` | Loan Date | date | — | Date when the loan was issued. |
| `amount` | Loan Amount | int | 80952, 30276, 318480 | Amount of money borrowed in the loan. |
| `duration` | Loan Duration | int | 24, 12, 60 | Duration of the loan in months. |
| `payments` | Payments Amount | double | — | Amount of each payment towards the loan. |
| `status` | Loan Status | text | A, B, D | Current status of the loan (e.g., active, closed, defaulted). |

## Table: `order`

**Business Entity:** Order

This table stores information about orders made by accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_id` | Account ID | int | — | Identifier for the account associated with this order. |
| `account_to` | Account To | int | — | Identifier for the account to which the order is directed. |
| `amount` | Order Amount | double | — | Total amount for the order. |
| `bank_to` | Bank Destination | text | — | The destination bank for the order. |
| `k_symbol` | K Symbol | text | — | K symbol for the order, possibly indicating the type of transaction. |
| `order_id` | Order ID | int | — | Unique identifier for each order. |

## Table: `trans`

**Business Entity:** Transaction

This table records transactions related to accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account` | Account Reference | int | — | Reference to an account related to the transaction. |
| `account_id` | Account ID | int | — | Identifier for the account associated with this transaction. |
| `amount` | Transaction Amount | int | — | Amount involved in the transaction. |
| `balance` | Account Balance | int | — | Balance of the account after the transaction. |
| `bank` | Bank Name | text | — | Name of the bank involved in the transaction. |
| `date` | Transaction Date | date | — | Date when the transaction occurred. |
| `k_symbol` | Transaction Symbol | text | — | Symbol associated with the transaction. |
| `operation` | Operation Description | text | — | Description of the operation performed in the transaction. |
| `trans_id` | Transaction ID | int | — | Unique identifier for each transaction. |
| `type` | Transaction Type | text | — | Type of transaction (e.g., deposit, withdrawal). |

## Table: `order`

**Business Entity:** Order

This table records orders associated with accounts, detailing the amount, destination bank, and account information related to each order.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `order_id` | Order ID | INT | — | Unique identifier for each order |
| `account_id` | Account ID | INT | — | Foreign key linking to the Account table |
| `bank_to` | Bank Destination | TEXT | YZ, ST, QR | The bank where the order is being sent to |
| `account_to` | Account To | INT | 87144583, 89597016, 13943797 | Account number to which the order is directed |
| `amount` | Order Amount | DOUBLE | — | The total amount of the order |
| `k_symbol` | K Symbol | TEXT | SIPO, UVER,  | A symbol representing the order type or category |

## Table: `trans`

**Business Entity:** Transaction

This table captures transaction details related to accounts, including types of transactions, amounts, and balances.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `trans_id` | Transaction ID | INT | — | Unique identifier for each transaction |
| `account_id` | Account ID | INT | — | Foreign key linking to the Account table |
| `date` | Transaction Date | DATE | — | Date when the transaction occurred |
| `type` | Transaction Type | TEXT | PRIJEM, VYDAJ, VYBER | The type of transaction (income, expense, withdrawal) |
| `operation` | Transaction Operation | TEXT | VKLAD, PREVOD Z UCTU, PREVOD NA UCET | The specific operation performed during the transaction |
| `amount` | Transaction Amount | INT | 1000, 3679, 2452 | The amount involved in the transaction |
| `balance` | Account Balance | INT | 1000, 4679, 20977 | The account balance after the transaction |
| `k_symbol` | K Symbol | TEXT | SIPO, SLUZBY, UVER | A symbol representing the transaction type or category |
| `bank` | Bank Name | TEXT | AB, YZ, ST | The name of the bank where the transaction took place |
| `account` | Account Reference | INT | 41403269, 87144583, 66487163 | Reference to the associated account for the transaction |

## Table: `client`

**Business Entity:** Client

This table stores information about clients, including demographic details and their associated districts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `client_id` | Client ID | INT | — | Unique identifier for each client |
| `gender` | Gender | TEXT | F, M | Gender of the client |
| `birth_date` | Date of Birth | DATE | — | The birth date of the client |
| `district_id` | District ID | INT | — | Foreign key linking to the District table |

## Table: `card`

**Business Entity:** Card

This table contains details about cards issued to clients, including their type and issue date.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `card_id` | Card ID | INT | — | Unique identifier for each card |
| `disp_id` | Dispensation ID | INT | — | Foreign key linking to the Dispensation table |
| `type` | Card Type | TEXT | gold, classic, junior | The type or category of the card |
| `issued` | Issue Date | DATE | — | The date when the card was issued |

## Table: `disp`

**Business Entity:** Dispensation

This table records details about dispensations, linking clients to their accounts and specifying the type of dispensation.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `disp_id` | Dispensation ID | INT | — | Unique identifier for each dispensation |
| `client_id` | Client ID | INT | — | Foreign key linking to the Client table |
| `account_id` | Account ID | INT | — | Foreign key linking to the Account table |
| `type` | Dispensation Type | TEXT | OWNER, DISPONENT | The type or category of the dispensation |

## Table: `district`

**Business Entity:** District

This table contains demographic and geographic information about various districts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `district_id` | District ID | INT | — | Unique identifier for each district |
| `A2` | District Name | TEXT | Hl.m. Praha, Benesov, Beroun | Name of the district |
| `A3` | Region | TEXT | Prague, central Bohemia, south Bohemia | Region where the district is located |
| `A4` | Postal Code | TEXT | 1204953, 88884, 75232 | Postal code for the district |
| `A5` | Population Density | TEXT | 0, 80, 55 | Population density of the district |
| `A6` | Area Size | TEXT | 0, 26, 29 | Size of the area of the district |
| `A7` | Attribute A7 | TEXT | 0, 6, 4 | Attribute A7 description is currently unknown ⚠️ *needs feedback* |
| `A8` | Attribute A8 | INT | 1, 2, 3 | Attribute A8 description is currently unknown ⚠️ *needs feedback* |
| `A9` | Attribute A9 | INT | 1, 5, 6 | Attribute A9 description is currently unknown ⚠️ *needs feedback* |
| `A10` | Attribute A10 | DOUBLE | — | Attribute A10 description is currently unknown ⚠️ *needs feedback* |
| `A11` | Attribute A11 | INT | 12541, 8507, 8980 | Attribute A11 description is currently unknown ⚠️ *needs feedback* |
| `A12` | Attribute A12 | DOUBLE | — | Attribute A12 description is currently unknown ⚠️ *needs feedback* |
| `A13` | Attribute A13 | DOUBLE | — | Attribute A13 description is currently unknown ⚠️ *needs feedback* |
| `A14` | Attribute A14 | INT | 167, 132, 111 | Attribute A14 description is currently unknown ⚠️ *needs feedback* |
| `A15` | Attribute A15 | INT | 85677, 2159, 2824 | Attribute A15 description is currently unknown ⚠️ *needs feedback* |
| `A16` | Attribute A16 | INT | 99107, 2674, 2813 | Attribute A16 description is currently unknown ⚠️ *needs feedback* |

## Table: `loan`

**Business Entity:** Loan

This table records loan details, including amounts, durations, and statuses associated with accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `loan_id` | Loan ID | INT | — | Unique identifier for each loan |
| `account_id` | Account ID | INT | — | Foreign key linking to the Account table |
| `date` | Loan Date | DATE | — | The date when the loan was issued |
| `amount` | Loan Amount | INT | 80952, 30276, 318480 | The total amount of the loan |
| `duration` | Loan Duration | INT | 24, 12, 60 | Duration of the loan in months |
| `payments` | Payments Amount | DOUBLE | — | Total payment amount for the loan |
| `status` | Loan Status | TEXT | A, B, D | Current status of the loan (e.g., active, paid off) |
