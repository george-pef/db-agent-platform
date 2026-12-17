# Database Documentation

## Overview

The schema is designed for managing customer and account data with support for historical changes, utilizing Slowly Changing Dimensions (SCD) Type 2. It allows for detailed tracking of customer attributes and account relationships, facilitating comprehensive analytics and reporting.

## Table: `dim_customer`

**Business Entity:** Customer

This table stores customer information, supporting Slowly Changing Dimension (SCD) Type 2, which allows for tracking historical changes in customer data.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `company_name` | Company Name | VARCHAR(150) | Παπατρέχας-Νικολάου, Ξηροδήμα, Μπαλλή και Μακαριάδης, Κουτσουλής-Φωτογλίδης | Name of the company for corporate customers. |
| `customer_id` | Customer ID | VARCHAR(30) | CUST000001, CUST000002, CUST000003 | Business key for each customer. |
| `customer_key` | Customer Key | INT | 1, 2, 3 | Unique identifier for each customer. |
| `customer_type` | Customer Type | VARCHAR(20) | Individual, Corporate | Indicates whether the customer is an individual or a corporate entity. |
| `date_of_birth` | Date of Birth | DATE | — | Customer's date of birth. ⚠️ *needs feedback* |
| `education_level` | Education Level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | Customer's highest level of education attained. |
| `email` | Email | VARCHAR(120) | agathi.charisiadis@example.com, zfountzoulas@example.com, platon94@example.org | Email address of the customer. |
| `first_name` | First Name | VARCHAR(60) | Ευαγγελία, Βάγια, Τριαντάφυλλος | Customer's first name. |
| `full_name` | Full Name | VARCHAR(120) | Ευαγγελία Ευταξιάς, Βάγια Ντότης, Τριαντάφυλλος Πετσιά | Customer's full name combining first and last names. |
| `gender` | Gender | VARCHAR(10) | F, M | Customer's gender. |
| `geography_key` | Geography Key | INT | 134, 4149, 573 | Foreign key to geographical information. |
| `income_bracket` | Income Bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | Income bracket of the customer. |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates if the customer record is active. |
| `kyc_status` | KYC Status | VARCHAR(20) | Verified, Expired, Pending | Status of Know Your Customer (KYC) compliance. |
| `last_name` | Last Name | VARCHAR(60) | Ευταξιάς, Ντότης, Πετσιά | Customer's last name. |
| `marital_status` | Marital Status | VARCHAR(20) | Married, Single, Widowed | Customer's marital status. |
| `marketing_consent` | Marketing Consent | TINYINT(1) | 0, 1 | Indicates whether the customer has given consent for marketing communications. |
| `mobile` | Mobile | VARCHAR(30) | (+30) 6988 619045, 2660 357209, 6937 692 390 | Mobile phone number of the customer. |
| `national_id` | National ID | VARCHAR(20) | 801543651, 731689620, 635496173 | National identification number of the customer. |
| `nationality` | Nationality | VARCHAR(50) | Ελληνική | Customer's nationality. |
| `occupation` | Occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | Customer's occupation. |
| `onboarding_date` | Onboarding Date | DATE | — | Date the customer was onboarded. ⚠️ *needs feedback* |
| `phone` | Phone | VARCHAR(30) | 2040352731, (+30) 2819 474473, 2922061611 | Phone number of the customer. |
| `preferred_channel` | Preferred Channel | VARCHAR(30) | WEB, CALL, RM | Customer's preferred communication channel. |
| `preferred_language` | Preferred Language | VARCHAR(20) | el | Customer's preferred language for communication. |
| `risk_profile` | Risk Profile | VARCHAR(20) | Low, High, Medium | Customer's risk profile classification. |
| `scd_effective_date` | SCD Effective Date | DATE | — | Effective date for Slowly Changing Dimension tracking. |
| `scd_end_date` | SCD End Date | DATE | — | End date for Slowly Changing Dimension tracking. |
| `scd_is_current` | SCD Is Current | TINYINT(1) | 1 | Indicates if this record is the current version in Slowly Changing Dimension tracking. |
| `scd_version` | SCD Version | INT | 1 | Version number for the Slowly Changing Dimension record. |
| `segment_key` | Customer Segment Key | INT | 4, 3, 2 | Foreign key referencing the customer segment. |
| `tax_id` | Tax ID | VARCHAR(20) | 537296784, 234228320, 126729712 | Tax identification number of the customer. |

## Table: `dim_account`

**Business Entity:** Account

This table stores account information, also supporting SCD Type 2.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_close_date` | Account Close Date | DATE | — | Date when the account was closed if applicable. ⚠️ *needs feedback* |
| `account_id` | Account ID | VARCHAR(30) | ACC0000001, ACC0000002, ACC0000003 | Business key for each account. |
| `account_key` | Account Key | INT | 1, 2, 3 | Unique identifier for each account. |
| `account_name` | Account Name | VARCHAR(120) | — | Name of the account if applicable. ⚠️ *needs feedback* |
| `account_number` | Account Number | VARCHAR(40) | GR894044264842936751, GR482878447161081219, GR677335295693789711 | Unique account number associated with the account. |
| `account_open_date` | Account Open Date | DATE | — | Date when the account was opened. ⚠️ *needs feedback* |
| `branch_key` | Branch Key | INT | 55, 57, 21 | Foreign key to branch information associated with the account. |
| `credit_limit` | Credit Limit | DECIMAL(18,2) | — | Maximum credit limit for the account. ⚠️ *needs feedback* |
| `currency_key` | Currency Key | INT | 1, 3, 2 | Foreign key to currency information associated with the account. |
| `iban` | IBAN | VARCHAR(34) | GR2636173050973545565, GR3497466814309063552, GR1836133584464021701 | International Bank Account Number for the account. |
| `interest_rate` | Interest Rate | DECIMAL(7,4) | — | Interest rate applicable to the account. ⚠️ *needs feedback* |
| `is_joint_account` | Is Joint Account | TINYINT(1) | 0, 1 | Indicates if the account is a joint account. |
| `overdraft_limit` | Overdraft Limit | DECIMAL(18,2) | — | Maximum overdraft limit for the account. ⚠️ *needs feedback* |
| `product_key` | Product Key | INT | 1, 5, 13 | Foreign key to product information associated with the account. |
| `scd_effective_date` | SCD Effective Date | DATE | — | Effective date for Slowly Changing Dimension tracking. |
| `scd_end_date` | SCD End Date | DATE | — | End date for Slowly Changing Dimension tracking. |
| `scd_is_current` | SCD Is Current | TINYINT(1) | 1 | Indicates if this record is the current version in Slowly Changing Dimension tracking. |
| `scd_version` | SCD Version | INT | 1 | Version number for the Slowly Changing Dimension record. |
| `status_key` | Status Key | INT | 1, 4, 2 | Foreign key to account status information. |

## Table: `fact_customer_account_relationship`

**Business Entity:** Customer Account Relationship

This table serves as a bridge (factless) to represent relationships between customers and accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `account_key` | Account Key | INT | 1, 2, 3 | Foreign key to the account involved in the relationship. |
| `customer_key` | Customer Key | INT | 1, 5717, 2 | Foreign key to the customer involved in the relationship. |
| `end_date_key` | End Date Key | INT | — | End date of the relationship if applicable. |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates if the relationship is active. |
| `is_primary` | Is Primary | TINYINT(1) | 1, 0 | Indicates if this relationship is the primary one for the customer and account. |
| `ownership_percentage` | Ownership Percentage | DECIMAL(5,2) | — | Percentage of ownership in the relationship. ⚠️ *needs feedback* |
| `relationship_key` | Relationship Key | BIGINT | 1, 2, 3 | Unique identifier for each relationship between customer and account. |
| `relationship_type_key` | Relationship Type Key | INT | 1, 2 | Type of relationship between customer and account. |
| `start_date_key` | Start Date Key | INT | 20210913, 20210502, 20180825 | Start date of the relationship. |
