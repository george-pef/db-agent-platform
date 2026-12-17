# Database Documentation

## Overview

The database schema serves as a comprehensive model for a CRM and financial system, designed to manage a wide array of entities such as customers, accounts, transactions, and marketing campaigns. It emphasizes the importance of customer interactions and financial activities, ensuring robust relationships among entities through the use of foreign keys that maintain data integrity. By integrating various aspects like geographical data, currencies, and employee information, the schema facilitates complex queries and supports efficient data management across the organization. Overall, it provides a structured framework that enhances the understanding and analysis of customer and financial data.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `T_TRX` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Transaction references Account | 🔗 DB Foreign Key |
| `T_TRX` | `CUST_NO` | `M_CUST` | `CUST_NO` | Transaction references Customer | 🔗 DB Foreign Key |
| `T_TRX` | `DT_NO` | `M_CAL` | `DT_NO` | Transaction references Calendar | 🔗 DB Foreign Key |
| `T_ACBAL` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Account Balance references Account | 🔗 DB Foreign Key |
| `T_ACBAL` | `CUST_NO` | `M_CUST` | `CUST_NO` | Account Balance references Customer | 🔗 DB Foreign Key |
| `T_ACBAL` | `DT_NO` | `M_CAL` | `DT_NO` | Account Balance references Calendar | 🔗 DB Foreign Key |
| `T_CUACR` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Customer Account Relationship references Account | 🔗 DB Foreign Key |
| `T_CUACR` | `CUST_NO` | `M_CUST` | `CUST_NO` | Customer Account Relationship references Customer | 🔗 DB Foreign Key |
| `T_CUACR` | `END_DT_NO` | `M_CAL` | `DT_NO` | Customer Account Relationship ends on Calendar | 🔗 DB Foreign Key |
| `T_CUACR` | `STRT_DT_NO` | `M_CAL` | `DT_NO` | Customer Account Relationship starts on Calendar | 🔗 DB Foreign Key |
| `T_CINTR` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Customer Interaction references Branch | 🔗 DB Foreign Key |
| `T_CINTR` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Customer Interaction references Channel | 🔗 DB Foreign Key |
| `T_CINTR` | `CMPGN_NO` | `M_CMPGN` | `CMPGN_NO` | Customer Interaction references Campaign | 🔗 DB Foreign Key |
| `T_CINTR` | `CUST_NO` | `M_CUST` | `CUST_NO` | Customer Interaction references Customer | 🔗 DB Foreign Key |
| `T_CINTR` | `DT_NO` | `M_CAL` | `DT_NO` | Customer Interaction references Calendar | 🔗 DB Foreign Key |
| `T_CINTR` | `EMP_NO` | `M_EMP` | `EMP_NO` | Customer Interaction references Employee | 🔗 DB Foreign Key |
| `T_CMRSP` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Campaign Response references Channel | 🔗 DB Foreign Key |
| `T_CMRSP` | `CMPGN_NO` | `M_CMPGN` | `CMPGN_NO` | Campaign Response references Campaign | 🔗 DB Foreign Key |
| `T_CMRSP` | `CUST_NO` | `M_CUST` | `CUST_NO` | Campaign Response references Customer | 🔗 DB Foreign Key |
| `T_CMRSP` | `DT_NO` | `M_CAL` | `DT_NO` | Campaign Response references Calendar | 🔗 DB Foreign Key |
| `T_CMRSP` | `PROD_NO` | `M_PROD` | `PROD_NO` | Campaign Response references Product | 🔗 DB Foreign Key |
| `T_LNPMT` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Loan Payment references Account | 🔗 DB Foreign Key |
| `T_LNPMT` | `CURR_NO` | `M_CURR` | `CURR_NO` | Loan Payment references Currency | 🔗 DB Foreign Key |
| `T_LNPMT` | `CUST_NO` | `M_CUST` | `CUST_NO` | Loan Payment references Customer | 🔗 DB Foreign Key |
| `T_LNPMT` | `DT_NO` | `M_CAL` | `DT_NO` | Loan Payment references Calendar | 🔗 DB Foreign Key |
| `T_LNPMT` | `PROD_NO` | `M_PROD` | `PROD_NO` | Loan Payment references Product | 🔗 DB Foreign Key |
| `M_ACCT` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Account references Branch | 🔗 DB Foreign Key |
| `M_ACCT` | `CURR_NO` | `M_CURR` | `CURR_NO` | Account references Currency | 🔗 DB Foreign Key |
| `M_ACCT` | `PROD_NO` | `M_PROD` | `PROD_NO` | Account references Product | 🔗 DB Foreign Key |
| `M_ACCT` | `STAT_NO` | `M_ACST` | `STAT_NO` | Account references Account Status | 🔗 DB Foreign Key |
| `M_BRNCH` | `GEO_NO` | `M_GEO` | `GEO_NO` | Branch references Geographical Location | 🔗 DB Foreign Key |
| `M_CUST` | `GEO_NO` | `M_GEO` | `GEO_NO` | Customer references Geographical Location | 🔗 DB Foreign Key |
| `M_CUST` | `SEG_NO` | `M_CSEG` | `SEG_NO` | Customer references Customer Segment | 🔗 DB Foreign Key |
| `M_CMPGN` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Campaign references Channel | 🔗 DB Foreign Key |
| `M_CMPGN` | `PROD_NO` | `M_PROD` | `PROD_NO` | Campaign references Product | 🔗 DB Foreign Key |
| `M_EMP` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Employee belongs to Branch | 🔗 DB Foreign Key |
| `M_EMP` | `MGR_EMP_NO` | `M_EMP` | `EMP_NO` | Employee manages Employee | 🔗 DB Foreign Key |
| `T_TRX` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Transaction references Branch | 🔗 DB Foreign Key |
| `T_TRX` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Transaction references Channel | 🔗 DB Foreign Key |
| `T_TRX` | `CURR_NO` | `M_CURR` | `CURR_NO` | Transaction references Currency | 🔗 DB Foreign Key |
| `T_TRX` | `TRX_TP_NO` | `M_TRXTP` | `TRX_TP_NO` | Transaction references Transaction Type | 🔗 DB Foreign Key |
| `T_ACBAL` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Account Balance references Branch | 🔗 DB Foreign Key |
| `T_ACBAL` | `CURR_NO` | `M_CURR` | `CURR_NO` | Account Balance references Currency | 🔗 DB Foreign Key |
| `T_ACBAL` | `PROD_NO` | `M_PROD` | `PROD_NO` | Account Balance references Product | 🔗 DB Foreign Key |
| `T_CUACR` | `REL_TP_NO` | `M_RELTP` | `REL_TP_NO` | Customer Account Relationship references Relationship Type | 🔗 DB Foreign Key |

## Table: `M_CAL`

**Business Entity:** Calendar

This table stores calendar information, including dates, weeks, months, and various attributes related to each date.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `DT_NO` | Date Number | INT | 20180101, 20180102, 20180103 | Unique identifier for each date in the calendar. |
| `ATTR1` | Attribute 1 | DATE | — | An attribute that stores a date value. ⚠️ *needs feedback* |
| `DY_WK` | Day of Week | SMALLINT | 1, 2, 3 | Represents the day of the week (1 for Sunday, 7 for Saturday). |
| `DY_NM` | Day Name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | The name of the day in Greek. |
| `DY_MON` | Day of Month | SMALLINT | 1, 2, 3 | Represents the day of the month. |
| `DY_YR` | Day of Year | SMALLINT | 1, 2, 3 | Represents the day number within the year (1-366). |
| `ATTR2` | Attribute 2 | SMALLINT | — | An additional attribute related to the calendar. ⚠️ *needs feedback* |
| `MON_NUM` | Month Number | SMALLINT | 1, 2, 3 | The month number (1 for January, 12 for December). |
| `ATTR3` | Attribute 3 | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | Represents the name of the month in Greek. |
| `QTR` | Quarter | SMALLINT | 1, 2, 3 | The quarter of the year (1 to 4). |
| `QTR_NM` | Quarter Name | VARCHAR(2) | Q1, Q2, Q3 | The name of the quarter (e.g., Q1, Q2). |
| `YR` | Year | SMALLINT | 2018, 2019, 2020 | The year of the date. |
| `WKND_FL` | Weekend Flag | TINYINT(1) | 0, 1 | Indicator if the day is a weekend (1 for true, 0 for false). |
| `HLDY_FL` | Holiday Flag | TINYINT(1) | 1, 0 | Indicator if the day is a holiday (1 for true, 0 for false). |
| `HLDY_NM` | Holiday Name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | The name of the holiday if applicable. |
| `FSC_YR` | Fiscal Year | SMALLINT | 2018, 2019, 2020 | The fiscal year corresponding to the date. |
| `FSC_QTR` | Fiscal Quarter | SMALLINT | 1, 2, 3 | The fiscal quarter corresponding to the date. |

## Table: `T_TRX`

**Business Entity:** Transaction

This table records transaction details such as amounts, dates, and associated accounts and customers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `TRX_NO` | Transaction Number | BIGINT | 357, 2842, 3601 | Unique identifier for each transaction. |
| `TRX_ID` | Transaction ID | VARCHAR(40) | TXN00000001, TXN00000002, TXN00000003 | Unique transaction identifier used for tracking. |
| `DT_NO` | Date Number | INT | — | Reference to the date of the transaction. |
| `ACCT_NO` | Account Number | INT | — | Reference to the account involved in the transaction. |
| `CUST_NO` | Customer Number | INT | — | Reference to the customer associated with the transaction. |
| `TRX_TP_NO` | Transaction Type Number | INT | — | Reference to the type of transaction (e.g., deposit, withdrawal). |
| `CHNL_NO` | Channel Number | INT | — | Reference to the channel through which the transaction occurred. |
| `BRNCH_NO` | Branch Number | INT | — | Reference to the branch where the transaction took place. |
| `CURR_NO` | Currency Number | INT | — | Reference to the currency used in the transaction. |
| `CPTY_ACCT` | Counterparty Account | VARCHAR(40) | GR63311970423580, GR31424496070374, GR31137823725001 | The account number of the counterparty involved in the transaction. |
| `AMT` | Transaction Amount | DECIMAL(18,2) | — | Amount of money involved in the transaction. |
| `AMT_BAS_CURR` | Amount in Base Currency | DECIMAL(18,2) | — | The amount converted to base currency for reporting. |
| `FEE_AMT` | Fee Amount | DECIMAL(12,2) | — | Any fees associated with the transaction. |
| `FX_RT` | Foreign Exchange Rate | DECIMAL(14,6) | — | The exchange rate applied for the transaction if currency conversion occurred. |
| `BAL_AFT` | Balance After Transaction | DECIMAL(18,2) | — | The account balance following the transaction. |
| `TRX_TS` | Transaction Timestamp | DATETIME | — | The date and time when the transaction occurred. |

## Table: `T_ACBAL`

**Business Entity:** Account Balance

This table captures the balance details of accounts over time, including opening and closing balances, and transaction counts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `BAL_NO` | Balance Number | BIGINT | 1, 2, 3 | Unique identifier for each balance record. |
| `DT_NO` | Date Number | INT | — | Reference to the date for the balance record. |
| `ACCT_NO` | Account Number | INT | — | Reference to the account for which the balance is recorded. |
| `CUST_NO` | Customer Number | INT | — | Reference to the customer associated with the account balance. |
| `PROD_NO` | Product Number | INT | — | Reference to the product associated with the account. |
| `BRNCH_NO` | Branch Number | INT | — | Reference to the branch where the account is held. |
| `CURR_NO` | Currency Number | INT | — | Reference to the currency of the account balance. |
| `OPN_BAL` | Opening Balance | DECIMAL(18,2) | — | The account's balance at the beginning of the period. |
| `CLS_BAL` | Closing Balance | DECIMAL(18,2) | — | The account's balance at the end of the period. |
| `AVG_BAL` | Average Balance | DECIMAL(18,2) | — | The average balance of the account over the period. |
| `MIN_BAL` | Minimum Balance | DECIMAL(18,2) | — | The minimum balance recorded during the period. |
| `MAX_BAL` | Maximum Balance | DECIMAL(18,2) | — | The maximum balance recorded during the period. |
| `TOT_CR` | Total Credits | DECIMAL(18,2) | — | Total amount credited to the account during the period. |
| `TOT_DR` | Total Debits | DECIMAL(18,2) | — | Total amount debited from the account during the period. |
| `TRX_CNT` | Transaction Count | INT | 7, 18, 31 | Number of transactions that occurred during the period. |
| `INT_ACCR` | Interest Accrued | DECIMAL(18,2) | — | Total interest accrued on the account during the period. |
| `CLS_BAL_BAS` | Closing Balance in Base Currency | DECIMAL(18,2) | — | The closing balance converted to base currency for reporting. |

## Table: `T_CUACR`

**Business Entity:** Customer Account Relationship

This table tracks relationships between customers and accounts, including ownership percentages and dates.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `REL_NO` | Relationship Number | BIGINT | 1, 3, 4 | Unique identifier for each customer-account relationship. |
| `CUST_NO` | Customer Number | INT | — | Reference to the customer in the relationship. |
| `ACCT_NO` | Account Number | INT | — | Reference to the account in the relationship. |
| `REL_TP_NO` | Relationship Type Number | INT | — | Reference to the type of relationship (e.g., primary, joint). |
| `STRT_DT_NO` | Start Date Number | INT | — | Reference to the start date of the relationship. |
| `END_DT_NO` | End Date Number | INT | — | Reference to the end date of the relationship, if applicable. |
| `OWN_PCT` | Ownership Percentage | DECIMAL(5,2) | — | Percentage ownership of the account by the customer. |
| `PRIM_FL` | Primary Flag | TINYINT(1) | 1, 0 | Indicator if this is the primary account for the customer (1 for true, 0 for false). |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicator if the relationship is currently active (1 for true, 0 for false). |

## Table: `T_CINTR`

**Business Entity:** Customer Interaction

This table records interactions between customers and the organization, capturing details about the interaction type, subject, outcome, and associated timestamps.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `INTR_NO` | Interaction Number | BIGINT | 429, 618, 742 | A unique identifier for each interaction. |
| `INTR_ID` | Interaction ID | VARCHAR(40) | INT0000001, INT0000002, INT0000003 | A unique code assigned to each interaction for tracking purposes. |
| `DT_NO` | Date Number | INT | — | References the date of the interaction from the Calendar table. |
| `CUST_NO` | Customer Number | INT | — | References the unique identifier for the customer involved in the interaction. |
| `EMP_NO` | Employee Number | INT | — | References the employee who handled the interaction. |
| `CHNL_NO` | Channel Number | INT | — | References the communication channel used for the interaction. |
| `BRNCH_NO` | Branch Number | INT | — | References the branch where the interaction took place, if applicable. |
| `CMPGN_NO` | Campaign Number | INT | — | References the marketing campaign associated with the interaction. |
| `INTR_TP` | Interaction Type | VARCHAR(40) | General Feedback, Account Update, Inquiry | Describes the nature of the interaction, such as feedback, updates, or inquiries. |
| `INTR_SUBJ` | Interaction Subject | VARCHAR(150) | Αναφορά ύποπτης συναλλαγής, Ερώτημα για επιτόκια, Αίτημα νέας κάρτας | Gives details about the specific subject of the interaction. |
| `INTR_OUTC` | Interaction Outcome | VARCHAR(80) | Pending, Closed - No Action, Resolved | Describes the result of the interaction. |
| `DUR_MNS` | Duration in Minutes | DECIMAL(8,2) | — | Specifies the duration of the interaction in minutes. |
| `SAT_SCR` | Satisfaction Score | SMALLINT | 4, 5, 9 | Represents the customer's satisfaction score for the interaction. |
| `RSLV_FL` | Resolution Flag | TINYINT(1) | 1, 0 | Indicates whether the interaction has been resolved (1 = yes, 0 = no). |
| `INTR_TS` | Interaction Timestamp | DATETIME | — | Records the exact date and time of the interaction. |

## Table: `T_CMRSP`

**Business Entity:** Campaign Response

This table captures responses from customers to marketing campaigns, detailing response types and associated metrics.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `RESP_NO` | Response Number | BIGINT | 733, 1097, 1691 | A unique identifier for each response. |
| `DT_NO` | Date Number | INT | — | References the date of the response from the Calendar table. |
| `CUST_NO` | Customer Number | INT | — | References the unique identifier for the customer who responded. |
| `CMPGN_NO` | Campaign Number | INT | — | References the campaign associated with the customer's response. |
| `CHNL_NO` | Channel Number | INT | — | References the communication channel used for the response. |
| `PROD_NO` | Product Number | INT | — | References the product associated with the campaign response. |
| `RESP_TP` | Response Type | VARCHAR(40) | Clicked, Sent, Opened | Describes the type of response received from the customer. |
| `RESP` | Response Flag | SMALLINT | 1, 0 | Indicates whether a response was received (1 = yes, 0 = no). |
| `CONV` | Conversion Flag | SMALLINT | 0, 1 | Indicates whether the response led to a conversion (1 = yes, 0 = no). |
| `REV_GEN` | Revenue Generated | DECIMAL(18,2) | — | Captures the revenue generated as a result of the response. |
| `CST` | Cost | DECIMAL(18,2) | — | Records the cost associated with the campaign response. |

## Table: `T_LNPMT`

**Business Entity:** Loan Payment

This table records loan payments made by customers, detailing payment amounts, dates, and related transactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `LN_PMT_NO` | Loan Payment Number | BIGINT | 5, 38, 40 | A unique identifier for each loan payment. |
| `DT_NO` | Date Number | INT | — | References the date when the payment was made from the Calendar table. |
| `ACCT_NO` | Account Number | INT | — | References the account associated with the loan payment. |
| `CUST_NO` | Customer Number | INT | — | References the customer who made the loan payment. |
| `PROD_NO` | Product Number | INT | — | References the product related to the loan payment. |
| `CURR_NO` | Currency Number | INT | — | References the currency used for the loan payment. |
| `PMT_NUM` | Payment Number | INT | 1, 2, 3 | Indicates the sequence number of the payment made by the customer. |
| `PMT_AMT` | Payment Amount | DECIMAL(18,2) | — | Records the amount of the loan payment made. |
| `PRNC_AMT` | Principal Amount | DECIMAL(18,2) | — | The portion of the payment that goes toward reducing the principal balance of the loan. |
| `INT_AMT` | Interest Amount | DECIMAL(18,2) | — | The portion of the payment that goes toward interest on the loan. |
| `OUTST_BAL` | Outstanding Balance | DECIMAL(18,2) | — | The remaining balance on the loan after the payment is made. |
| `LT_FL` | Late Flag | TINYINT(1) | 0, 1 | Indicates whether the payment was late (1 = yes, 0 = no). |
| `DYS_LT` | Days Late | INT | 0, 17, 12 | The number of days that the payment is late, if applicable. |

## Table: `M_BRNCH`

**Business Entity:** Branch

This table contains information about the various branches of the organization, including their identifiers, names, and types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `BRNCH_NO` | Branch Number | INT | 29, 33, 60 | A unique identifier for each branch. |
| `BRNCH_ID` | Branch ID | VARCHAR(30) | BR0001, BR0002, BR0003 | A unique string identifier for each branch. |
| `BRNCH_CD` | Branch Code | VARCHAR(30) | B-2001, B-2002, B-2003 | A code representing the branch. |
| `BRNCH_NM` | Branch Name | VARCHAR(100) | Κατάστημα Αθήνα 1, Κατάστημα Ηράκλειο 2, Κατάστημα Θεσσαλονίκη 3 | The name of the branch in Greek. |
| `BRNCH_TP` | Branch Type | VARCHAR(30) | Digital, Sub, Main | The type of branch, e.g., Digital, Sub-branch, Main branch. |
| `GEO_NO` | Geographical Number | INT | — | Foreign key reference to the geographical location of the branch. |
| `TEL` | Telephone | VARCHAR(30) | +302862584202, 2420442299, 2107244014 | The contact telephone number for the branch. |
| `OPN_DT` | Opening Date | DATE | — | The date when the branch was opened. |
| `ATTR1` | Attribute 1 | TINYINT(1) | 1 | An additional attribute related to the branch, currently set to 1. |

## Table: `M_CHNL`

**Business Entity:** Channel

This table captures different channels through which customers can interact with the organization.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CHNL_NO` | Channel Number | INT | 1, 2, 3 | A unique identifier for each channel. |
| `CHNL_CD` | Channel Code | VARCHAR(20) | BR, ATM, MOBILE | A code representing the channel type. |
| `CHNL_NM` | Channel Name | VARCHAR(50) | Κατάστημα, ATM, Mobile App | The name of the channel in Greek. |
| `CHNL_CAT` | Channel Category | VARCHAR(30) | Physical, Digital, Assisted | The category of the channel, indicating whether it is physical, digital, or assisted. |
| `ATTR1` | Attribute 1 | TINYINT(1) | 1 | An attribute related to the channel, currently set to 1. |

## Table: `M_CURR`

**Business Entity:** Currency

This table contains information about different currencies used in transactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CURR_NO` | Currency Number | INT | 1, 2, 3 | A unique identifier for each currency. |
| `ATTR1` | Currency Code | CHAR(3) | EUR, USD, GBP | The currency code, e.g., EUR for Euro, USD for US Dollar, GBP for British Pound. |
| `CURR_NM` | Currency Name | VARCHAR(50) | Ευρώ, Δολάριο ΗΠΑ, Λίρα Αγγλίας | The name of the currency in Greek. |
| `CURR_SYM` | Currency Symbol | VARCHAR(5) | €, $, £ | The symbol representing the currency, e.g., €, $, £. |
| `BAS_CURR_FL` | Base Currency Flag | TINYINT(1) | 1, 0 | Flag indicating whether this currency is the base currency (1 for yes, 0 for no). |

## Table: `M_CUST`

**Business Entity:** Customer

This table stores customer information, including personal and account details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CUST_NO` | Customer Number | INT | 5875, 5267, 7597 | A unique identifier for each customer. |
| `ATTR1` | Customer ID | VARCHAR(30) | CUST000001, CUST000002, CUST000003 | A unique string identifier for each customer. |
| `ATTR2` | Customer Type | VARCHAR(20) | Individual, Corporate | The type of customer, indicating whether they are an individual or a corporate entity. |
| `FRST_NM` | First Name | VARCHAR(60) | Ευαγγελία, Βάγια, Τριαντάφυλλος | The first name of the customer in Greek. |
| `LST_NM` | Last Name | VARCHAR(60) | Ευταξιάς, Ντότης, Πετσιά | The last name of the customer in Greek. |
| `FULL_NM` | Full Name | VARCHAR(120) | Ευαγγελία Ευταξιάς, Βάγια Ντότης, Τριαντάφυλλος Πετσιά | The full name of the customer in Greek. |
| `CMPNY_NM` | Company Name | VARCHAR(150) | Παπατρέχας-Νικολάου, Ξηροδήμα, Μπαλλή και Μακαριάδης, Κουτσουλής-Φωτογλίδης | The name of the company associated with the customer, if applicable. |
| `DT_BRTH` | Date of Birth | DATE | — | The customer's date of birth. |
| `GNDR` | Gender | VARCHAR(10) | F, M | The gender of the customer. |
| `MRTL_STAT` | Marital Status | VARCHAR(20) | Married, Single, Widowed | The marital status of the customer. |
| `ATTR3` | National ID | VARCHAR(20) | 537296784, 234228320, 126729712 | The national identification number of the customer. |
| `NATL_ID` | National Identification Number | VARCHAR(20) | 801543651, 731689620, 635496173 | The national identification number of the customer. |
| `EML` | Email | VARCHAR(120) | agathi.charisiadis@example.com, zfountzoulas@example.com, platon94@example.org | Customer's email address. |
| `TEL` | Telephone | VARCHAR(30) | 2040352731, (+30) 2819 474473, 2922061611 | Customer's contact telephone number. |
| `MOB` | Mobile | VARCHAR(30) | (+30) 6988 619045, 2660 357209, 6937 692 390 | Customer's mobile number. |
| `OCC` | Occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | The occupation of the customer. |
| `INC_BRKT` | Income Bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | The income bracket of the customer. |
| `EDU_LVL` | Education Level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | The education level of the customer. |
| `NAT` | Nationality | VARCHAR(50) | Ελληνική | The nationality of the customer. |
| `SEG_NO` | Segment Number | INT | — | Reference to the customer segment. |
| `GEO_NO` | Geographical Number | INT | — | Foreign key reference to the geographical location of the customer. |
| `RSK_PRF` | Risk Profile | VARCHAR(20) | Low, High, Medium | The risk profile of the customer. |
| `ATTR4` | Verification Status | VARCHAR(20) | Verified, Expired, Pending | The verification status of the customer's information. |
| `ONB_DT` | Onboarding Date | DATE | — | The date when the customer was onboarded. |
| `PREF_CHNL` | Preferred Channel | VARCHAR(30) | WEB, CALL, RM | The preferred channel for customer communication. |
| `PREF_LANG` | Preferred Language | VARCHAR(20) | el | The preferred language of the customer. |
| `ATTR5` | Attribute 5 | TINYINT(1) | 0, 1 | An additional attribute related to the customer, currently set to 0 or 1. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Flag indicating whether the customer is active (1) or not (0). |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | The effective date for the slow changing dimension record. |
| `SCD_END_DT` | SCD End Date | DATE | — | The end date for the slow changing dimension record, indicating current validity. |
| `ATTR6` | SCD Version | TINYINT(1) | 1 | The version number for the slow changing dimension record. |
| `SCD_VER` | SCD Version | INT | 1 | The version number for the slow changing dimension record. |

## Table: `M_TRXTP`

**Business Entity:** Transaction Type

This table categorizes different types of transactions that can occur in the financial system. It includes details such as the transaction type code, name, category, and description.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `TRX_TP_NO` | Transaction Type Number | INT | 1, 2, 3 | Unique identifier for each transaction type. |
| `ATTR1` | Transaction Type Code | VARCHAR(20) | DEP, WD, TRF_IN | Code representing the transaction type (e.g. Deposit, Withdrawal, Transfer In). |
| `TRX_TP_NM` | Transaction Type Name | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | Human-readable name for the transaction type. |
| `TRX_CAT` | Transaction Category | VARCHAR(10) | Credit, Debit | Category of the transaction, indicating if it's a credit or debit. |
| `DSCR` | Description | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | Detailed description of the transaction type. |

## Table: `M_PROD`

**Business Entity:** Product

This table holds information about banking products offered, including details such as product code, name, category, and associated financial attributes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `PROD_NO` | Product Number | INT | 1, 2, 3 | Unique identifier for each product. |
| `ATTR1` | Product Code | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | Code representing the product. |
| `PROD_CD` | Product Code | VARCHAR(30) | P-1001, P-1002, P-1003 | Another code for the product, possibly related to internal cataloging. |
| `PROD_NM` | Product Name | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | Human-readable name of the product. |
| `PROD_CAT` | Product Category | VARCHAR(50) | Deposit, Loan, Card | Category indicating the type of product (e.g., deposit accounts, loans, cards). |
| `PROD_SUBCAT` | Product Subcategory | VARCHAR(50) | Savings, Current, Term Deposit | Subcategory for further classification of the product. |
| `PROD_TP` | Product Type | VARCHAR(50) | Savings Account, Current Account, Term Deposit | Type of the product (e.g., Savings Account, Current Account). |
| `BAS_INT_RT` | Base Interest Rate | DECIMAL(7,4) | — | The base interest rate applicable to the product. |
| `ATTR2` | Product Attribute 2 | DECIMAL(18,2) | — | An additional attribute relating to the product, specific meaning unclear without further context. ⚠️ *needs feedback* |
| `MTHLY_FEE` | Monthly Fee | DECIMAL(12,2) | — | Monthly fee charged for maintaining the product. |
| `ATTR3` | Product Attribute 3 | DECIMAL(12,2) | — | Another attribute relating to the product, specific meaning unclear without further context. ⚠️ *needs feedback* |
| `LNCH_DT` | Launch Date | DATE | — | The date when the product was launched. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Flag indicating whether the product is currently active. |
| `DSCR` | Description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the product, including its category. |

## Table: `M_RELTP`

**Business Entity:** Relationship Type

This table defines the types of relationships that can exist between customers and accounts, including primary, joint, and authorized relationships.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `REL_TP_NO` | Relationship Type Number | INT | 1, 2, 3 | Unique identifier for each relationship type. |
| `REL_TP_CD` | Relationship Type Code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | Code representing the type of relationship. |
| `ATTR1` | Relationship Type Name | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | The name of the relationship type in Greek. |
| `DSCR` | Description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | Detailed description of the relationship type. |

## Table: `M_CMPGN`

**Business Entity:** Campaign

This table stores information about marketing campaigns, including details such as campaign ID, description, channel used, and target segments.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CMPGN_NO` | Campaign Number | INT | 2, 5, 6 | Unique identifier for each campaign. |
| `CMPGN_ID` | Campaign ID | VARCHAR(30) | CMP0001, CMP0002, CMP0003 | Code representing the campaign. |
| `ATTR1` | Campaign Name | VARCHAR(120) | Καμπάνια Απόκτηση νέων πελατών #1, Καμπάνια Προώθηση πιστωτικών καρτών #2, Καμπάνια Προώθηση στεγαστικών δανείων #3 | Human-readable name of the campaign. |
| `ATTR2` | Channel Type | VARCHAR(40) | Email, Outbound Call, Direct Mail | The type of channel used in the campaign. |
| `CHNL_NO` | Channel Number | INT | — | Foreign key referencing the channel used in the campaign. |
| `PROD_NO` | Product Number | INT | — | Foreign key referencing the product associated with the campaign. |
| `TRGT_SEG` | Target Segment | VARCHAR(50) | MASS_AFF, AFFLUENT, MASS | Market segment targeted by the campaign. |
| `OBJ` | Objective | VARCHAR(120) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | The goal or objective of the campaign. |
| `BDGT` | Budget | DECIMAL(18,2) | — | Budget allocated for the campaign. |
| `STRT_DT` | Start Date | DATE | — | The date the campaign starts. |
| `END_DT` | End Date | DATE | — | The date the campaign ends. |
| `ACT_FL` | Active Flag | TINYINT(1) | 0, 1 | Flag indicating whether the campaign is currently active. |

## Table: `M_EMP`

**Business Entity:** Employee

This table contains information about employees including their personal details, job titles, department, and branch affiliation.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `EMP_NO` | Employee Number | INT | 119, 146, 150 | A unique identifier for each employee. |
| `EMP_ID` | Employee ID | VARCHAR(30) | EMP00001, EMP00002, EMP00003 | A unique code assigned to each employee. |
| `FRST_NM` | First Name | VARCHAR(60) | Άννα, Λογοθέτης, Σωφρονία | The first name of the employee. |
| `LST_NM` | Last Name | VARCHAR(60) | Καρανίκας, Σαουλίδης, Ψυχιάς | The last name of the employee. |
| `FULL_NM` | Full Name | VARCHAR(120) | Άννα Καρανίκας, Λογοθέτης Σαουλίδης, Σωφρονία Ψυχιάς | The full name of the employee. |
| `JOB_TTL` | Job Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | The job title of the employee. |
| `DEPT` | Department | VARCHAR(80) | Private Banking, Retail Banking, Credit | The department in which the employee works. |
| `ROLE` | Role | VARCHAR(60) | Private Banker, Relationship Manager, Loan Officer | The role of the employee within the department. |
| `BRNCH_NO` | Branch Number | INT | — | Identifier for the branch where the employee works. |
| `MGR_EMP_NO` | Manager Employee Number | INT | — | Identifier for the employee's manager. |
| `EML` | Email | VARCHAR(120) | ipapaeuaggelou@example.org, rousianos.zampeta@example.com, zidianakis.polyvios@example.com | The email address of the employee. |
| `TEL` | Telephone | VARCHAR(30) | +30 6992 753481, 2550 025 717, 210 1445696 | The telephone number of the employee. |
| `ATTR1` | Attribute 1 | DATE | — | An additional attribute related to the employee, possibly a date. |
| `ATTR2` | Attribute 2 | DATE | — | Another attribute related to the employee, possibly a date. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1, 0 | Indicates whether the employee is currently active (1) or not (0). |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | The date from which this version of the employee record is effective. |
| `ATTR3` | Attribute 3 | DATE | — | An additional attribute related to the employee, possibly a date. |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Indicates whether this version of the employee record is the current version (1) or not. |
| `SCD_VER` | SCD Version | INT | 1 | The version number of the employee record for Slowly Changing Dimensions tracking. |

## Table: `M_ACST`

**Business Entity:** Account Status

This table holds the different statuses that an account can have, such as active, dormant, or frozen, along with descriptions of each status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `STAT_NO` | Status Number | INT | 1, 2, 3 | A unique identifier for each account status. |
| `STAT_CD` | Status Code | VARCHAR(20) | ACT, DORM, FROZEN | A code representing the status of an account. |
| `STAT_NM` | Status Name | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | The name of the account status in Greek. |
| `STAT_DSCR` | Status Description | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | A description of what each status means. |
| `ATTR1` | Attribute 1 | TINYINT(1) | 1, 0 | An attribute that may indicate whether the status is active or inactive. |

## Table: `M_GEO`

**Business Entity:** Geographical Location

This table contains geographical information related to addresses, cities, and countries.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `GEO_NO` | Geographical Number | INT | 1, 2, 3 | A unique identifier for geographical locations. |
| `ADDR_LN1` | Address Line 1 | VARCHAR(150) | Λεωφόρος Λάμπου Μύλων 32, Πάρ. Κερκυραίων 838, Μεσοποταμιάς 2 | The first line of the address for the geographical location. |
| `PST_CD` | Postal Code | VARCHAR(15) | 819 60, ΤΚ 379 40, 51161 | The postal code for the geographical location. |
| `CTY` | City | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | The city where the geographical location is situated. |
| `ATTR1` | Region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | The region associated with the geographical location. |
| `CTRY` | Country | VARCHAR(80) | Ελλάδα | The country associated with the geographical location. |
| `CTRY_CD` | Country Code | CHAR(2) | GR | The ISO code for the country. |
| `CONT` | Continent | VARCHAR(30) | Europe | The continent where the geographical location is situated. |
| `LAT` | Latitude | DECIMAL(9,6) | — | The latitude coordinate of the geographical location. |
| `ATTR2` | Longitude | DECIMAL(9,6) | — | The longitude coordinate of the geographical location. |

## Table: `M_CSEG`

**Business Entity:** Customer Segment

This table defines various customer segments based on their characteristics and values.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `SEG_NO` | Segment Number | INT | 1, 2, 3 | A unique identifier for each customer segment. |
| `SEG_CD` | Segment Code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | A code representing the customer segment. |
| `ATTR1` | Segment Name | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | The name of the customer segment. |
| `SEG_DSCR` | Segment Description | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | A description of the target audience for each segment. |
| `TIER_LVL` | Tier Level | SMALLINT | 1, 2, 3 | The tier level associated with the segment, indicating its ranking or priority. |
| `MIN_REL_VAL` | Minimum Relationship Value | DECIMAL(18,2) | — | The minimum relationship value required to qualify for this segment. |
| `MAX_REL_VAL` | Maximum Relationship Value | DECIMAL(18,2) | — | The maximum relationship value accepted for this segment. |

## Table: `M_ACCT`

**Business Entity:** Account

This table holds account information related to customers, including account numbers, types, and statuses.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `ACCT_NO` | Account Number | INT | 1, 15, 36 | A unique identifier for each account. |
| `ACCT_ID` | Account ID | VARCHAR(30) | ACC0000001, ACC0000002, ACC0000003 | A unique code assigned to each account. |
| `ACCT_NUM` | Account Number (Secondary) | VARCHAR(40) | GR894044264842936751, GR482878447161081219, GR677335295693789711 | The account number as used by the bank or financial institution. ⚠️ *needs feedback* |
| `IBAN` | IBAN | VARCHAR(34) | GR2636173050973545565, GR3497466814309063552, GR1836133584464021701 | The International Bank Account Number for the account. |
| `ACCT_NM` | Account Name | VARCHAR(120) | — | The name associated with the account. ⚠️ *needs feedback* |
| `PROD_NO` | Product Number | INT | — | References the product associated with the account. |
| `BRNCH_NO` | Branch Number | INT | — | References the branch where the account is maintained. |
| `CURR_NO` | Currency Number | INT | — | References the currency associated with the account. |
| `STAT_NO` | Status Number | INT | — | References the current status of the account. |
| `ACCT_OPN_DT` | Account Opening Date | DATE | — | The date the account was opened. |
| `ACCT_CLS_DT` | Account Closing Date | DATE | — | The date the account was closed, if applicable. |
| `INT_RT` | Interest Rate | DECIMAL(7,4) | — | The interest rate associated with the account. |
| `CRD_LMT` | Credit Limit | DECIMAL(18,2) | — | The credit limit for the account, if applicable. |
| `OVD_LMT` | Overdraft Limit | DECIMAL(18,2) | — | The overdraft limit for the account, if applicable. |
| `ATTR1` | Attribute 1 | TINYINT(1) | 0, 1 | An additional attribute for the account, purpose unspecified. |
| `ATTR2` | Attribute 2 | DATE | — | An additional attribute for the account, purpose unspecified. |
| `ATTR3` | Attribute 3 | DATE | — | An additional attribute for the account, purpose unspecified. |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Indicates if the record is the current version in Slowly Changing Dimension (SCD) terms. |
| `SCD_VER` | SCD Version | INT | 1 | Version number for Slowly Changing Dimension (SCD) purposes. |
