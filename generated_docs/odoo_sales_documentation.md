# Database Documentation

## Overview

The schema represents a financial system with two primary entities: accounts and transactions. The first table captures account details, while the second table logs transactions associated with those accounts, including various attributes related to the transactions.

## Table: `table_1`

**Business Entity:** Account

This table holds information about accounts, including their balances and status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `col_1` | Account ID | INT | — | Unique identifier for each account. |
| `col_10` | Phone Number | VARCHAR(20) | — | Phone number associated with the account. ⚠️ *needs feedback* |
| `col_11` | Account Age | INT | — | Duration of the account in months or years. ⚠️ *needs feedback* |
| `col_12` | Transaction ID | VARCHAR(32) | — | Identifier for transactions related to the account. ⚠️ *needs feedback* |
| `col_13` | Account Currency | VARCHAR(10) | — | Currency type for the account balance. ⚠️ *needs feedback* |
| `col_14` | Outstanding Balance | DECIMAL(12, 2) | — | Current outstanding balance of the account. |
| `col_15` | Is Active | BOOLEAN | — | Indicates if the account is currently active. ⚠️ *needs feedback* |
| `col_16` | Is Verified | BOOLEAN | — | Indicates if the account has been verified. ⚠️ *needs feedback* |
| `col_17` | Created By | INT | — | Identifier of the user who created the account. ⚠️ *needs feedback* |
| `col_18` | Updated By | INT | — | Identifier of the user who last updated the account. ⚠️ *needs feedback* |
| `col_19` | Created At | TIMESTAMP | — | Timestamp of when the account was created. |
| `col_2` | Account Name | VARCHAR(255) | — | The name of the account holder or business. ⚠️ *needs feedback* |
| `col_20` | Updated At | TIMESTAMP | — | Timestamp of when the account was last updated. |
| `col_3` | Account Type | VARCHAR(64) | — | Type of the account (e.g., savings, checking). ⚠️ *needs feedback* |
| `col_4` | Account Status | VARCHAR(255) | — | Current status of the account (e.g., active, inactive). ⚠️ *needs feedback* |
| `col_5` | Account Owner | VARCHAR(255) | — | The owner of the account ⚠️ *needs feedback* |
| `col_6` | Contact Number | VARCHAR(50) | — | Contact number associated with the account ⚠️ *needs feedback* |
| `col_7` | Email Address | VARCHAR(50) | — | Email address associated with the account ⚠️ *needs feedback* |
| `col_8` | Mailing Address | VARCHAR(255) | — | Postal address for correspondence related to the account. ⚠️ *needs feedback* |
| `col_9` | Email Address | VARCHAR(100) | — | Email address associated with the account. ⚠️ *needs feedback* |

## Table: `table_2`

**Business Entity:** Transaction

This table captures transaction details associated with accounts, including financial transactions and timestamps.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `col_1` | Transaction ID | INT | — | Unique identifier for each transaction. |
| `col_10` | Total Amount | DECIMAL(12, 2) | — | Total amount after accounting for fees. ⚠️ *needs feedback* |
| `col_11` | User ID | INT | — | Identifier for the user who performed the transaction. ⚠️ *needs feedback* |
| `col_12` | Transaction Status | VARCHAR(32) | — | Current status of the transaction (e.g., completed, pending). ⚠️ *needs feedback* |
| `col_13` | Related Transaction ID | VARCHAR(32) | — | Identifier for related transactions, if any. ⚠️ *needs feedback* |
| `col_14` | Transaction Notes | TEXT | — | Additional notes about the transaction. ⚠️ *needs feedback* |
| `col_15` | Created At | BOOLEAN | — | Timestamp of when the transaction was created. |
| `col_16` | Updated At | TIMESTAMP | — | Timestamp of when the transaction was last updated. |
| `col_2` | Transaction Type | VARCHAR(64) | — | Type of transaction (e.g., deposit, withdrawal). ⚠️ *needs feedback* |
| `col_3` | Transaction Description | VARCHAR(64) | — | Description of the transaction. ⚠️ *needs feedback* |
| `col_4` | Transaction Category | VARCHAR(32) | — | Category for the transaction (e.g., fee, interest). ⚠️ *needs feedback* |
| `col_5` | Transaction Timestamp | TIMESTAMP | — | Timestamp for when the transaction occurred. |
| `col_6` | Transaction Date | DATE | — | Date when the transaction took place. |
| `col_7` | Account ID | INT | — | Identifier for the account associated with the transaction. |
| `col_8` | Transaction Amount | INT | — | Amount involved in the transaction. ⚠️ *needs feedback* |
| `col_9` | Transaction Fee | DECIMAL(12, 2) | — | Fee charged for the transaction. ⚠️ *needs feedback* |
