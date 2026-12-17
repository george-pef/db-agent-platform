# Database Documentation

## Overview

The database schema serves as a comprehensive financial management system, encompassing key entities such as accounts, clients, transactions, loans, and cards. It is structured to capture detailed attributes pertinent to each entity, ensuring that relationships are maintained through foreign keys for data integrity. This design reflects the complexity of financial operations, allowing for efficient tracking and management of financial activities across various dimensions, including geographic districts. Overall, the schema facilitates robust data handling and supports the diverse needs of financial transactions and client management.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `account` | `district_id` | `district` | `district_id` | Account belongs to District | 🔗 DB Foreign Key |
| `disp` | `client_id` | `client` | `client_id` | Dispatch references Client | 🔗 DB Foreign Key |
| `disp` | `account_id` | `account` | `account_id` | Dispatch references Account | 🔗 DB Foreign Key |
| `loan` | `account_id` | `account` | `account_id` | Loan references Account | 🔗 DB Foreign Key |
| `order` | `account_id` | `account` | `account_id` | Order references Account | 🔗 DB Foreign Key |
| `trans` | `account_id` | `account` | `account_id` | Transaction references Account | 🔗 DB Foreign Key |
| `client` | `district_id` | `district` | `district_id` | Client references District | 🔗 DB Foreign Key |
| `card` | `disp_id` | `disp` | `disp_id` | Card references Dispensation | 🔗 DB Foreign Key |

## Table: `account`

**Business Entity:** Account

The account table stores information about various accounts associated with clients, including their identifiers and transaction frequency.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_id` | Account ID | INT | — | Unique identifier for each account. |
| `district_id` | District ID | INT | — | References the district associated with the account. |
| `frequency` | Payment Frequency | TEXT | POPLATEK MESICNE, POPLATEK TYDNE, POPLATEK PO OBRATU | Describes how frequently payments are made for the account. |
| `date` | Account Creation Date | DATE | — | The date when the account was created. |

## Table: `district`

**Business Entity:** District

The district table contains information about various districts, including geographic and demographic details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `district_id` | District ID | INT | — | Unique identifier for each district. |
| `A2` | District Name | TEXT | Hl.m. Praha, Benesov, Beroun | Name of the district. |
| `A3` | Region | TEXT | Prague, central Bohemia, south Bohemia | Geographical region to which the district belongs. |
| `A4` | District Code | TEXT | 1204953, 88884, 75232 | A code representing the district. |
| `A5` | Population | TEXT | 0, 80, 55 | Population count of the district. |
| `A6` | Area Size | TEXT | 0, 26, 29 | Area size of the district in certain units. |
| `A7` | Number of Schools | TEXT | 0, 6, 4 | Count of schools in the district. |
| `A8` | District Rank | INT | 1, 2, 3 | Ranking of the district based on certain criteria. |
| `A9` | Number of Hospitals | INT | 1, 5, 6 | Count of hospitals in the district. |
| `A10` | Average Income | DOUBLE | — | Average income of residents in the district. |
| `A11` | District Area | INT | 12541, 8507, 8980 | Total area of the district in square units. |
| `A12` | Median House Price | DOUBLE | — | Median house price in the district. |
| `A13` | Crime Rate | DOUBLE | — | Crime rate in the district per 1000 residents. |
| `A14` | Number of Businesses | INT | 167, 132, 111 | Count of registered businesses in the district. |
| `A15` | Average Age of Residents | INT | 85677, 2159, 2824 | Average age of residents in the district. |
| `A16` | Employment Rate | INT | 99107, 2674, 2813 | Employment rate in the district as a percentage. |

## Table: `disp`

**Business Entity:** Dispensation

The dispensation table holds records of accounts associated with clients, detailing their type and relationships.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `disp_id` | Dispensation ID | INT | — | Unique identifier for each dispensation record. |
| `client_id` | Client ID | INT | — | References the client associated with this dispensation. |
| `account_id` | Account ID | INT | — | References the account associated with this dispensation. |
| `type` | Dispensation Type | TEXT | OWNER, DISPONENT | Type of dispensation (e.g., owner or authorized representative). |

## Table: `loan`

**Business Entity:** Loan

The loan table maintains records of loans provided to accounts, including their amounts and statuses.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `loan_id` | Loan ID | INT | — | Unique identifier for each loan record. |
| `account_id` | Account ID | INT | — | References the account associated with this loan. |
| `date` | Loan Date | DATE | — | The date when the loan was issued. |
| `amount` | Loan Amount | INT | 80952, 30276, 318480 | Total amount of the loan. |
| `duration` | Loan Duration | INT | 24, 12, 60 | Duration of the loan in months. |
| `payments` | Payments Amount | DOUBLE | — | Amount of each payment associated with the loan. |
| `status` | Loan Status | TEXT | A, B, D | Current status of the loan (e.g., active, paid, defaulted). |

## Table: `card`

**Business Entity:** Card

This table contains details about various cards issued to clients, including their types and issuance dates.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `card_id` | Card ID | INT | — | Unique identifier for each card |
| `disp_id` | Dispensation ID | INT | — | Identifier for the dispensation related to the card |
| `type` | Card Type | TEXT | gold, classic, junior | Type of the card issued to the client |
| `issued` | Card Issued Date | DATE | — | The date when the card was issued. |

## Table: `client`

**Business Entity:** Client

This table tracks client information including personal details like gender and birth date, as well as district affiliations.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `client_id` | Client ID | INT | — | Unique identifier for each client |
| `gender` | Gender | TEXT | F, M | Gender of the client |
| `birth_date` | Birth Date | DATE | — | Date of birth of the client |
| `district_id` | District ID | INT | — | Identifier for the district associated with the client |

## Table: `order`

**Business Entity:** Order

This table records orders placed by clients, including details such as the accounts involved and the amounts transacted.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `order_id` | Order ID | INT | — | Unique identifier for each order |
| `account_id` | Account ID | INT | — | Identifier for the account associated with the order |
| `bank_to` | Bank To | TEXT | YZ, ST, QR | Bank to which the order is directed |
| `account_to` | Account To | INT | 87144583, 89597016, 13943797 | Identifier for the account receiving the order |
| `amount` | Order Amount | DOUBLE | — | The total amount of the order. |
| `k_symbol` | K Symbol | TEXT | SIPO, UVER,  | Symbol representing the type of order or transaction |

## Table: `trans`

**Business Entity:** Transaction

This table captures transaction details associated with accounts, including date, type, and amounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `trans_id` | Transaction ID | INT | — | Unique identifier for each transaction |
| `account_id` | Account ID | INT | — | Identifier for the account associated with the transaction |
| `date` | Transaction Date | DATE | — | Date when the transaction occurred |
| `type` | Transaction Type | TEXT | PRIJEM, VYDAJ, VYBER | Type of transaction (e.g., income, expense, withdrawal) |
| `operation` | Transaction Operation | TEXT | VKLAD, PREVOD Z UCTU, PREVOD NA UCET | Description of the operation performed in the transaction. |
| `amount` | Transaction Amount | INT | 1000, 3679, 2452 | The amount involved in the transaction. |
| `balance` | Balance | INT | 1000, 4679, 20977 | Account balance after the transaction |
| `k_symbol` | K Symbol | TEXT | SIPO, SLUZBY, UVER | Symbol representing the type of transaction |
| `bank` | Bank | TEXT | AB, YZ, ST | Bank involved in the transaction |
| `account` | Account Number | INT | 41403269, 87144583, 66487163 | The account number related to the transaction, possibly the source or destination account. |
