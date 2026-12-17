# Database Documentation

## Overview

The database schema serves as a comprehensive data model for a financial or customer relationship management system, emphasizing the management of customers, accounts, transactions, and related entities. It encompasses various interconnected tables that capture essential information, including customer demographics, transaction records, account balances, and marketing campaigns. The well-defined foreign key relationships enhance data integrity and facilitate seamless analysis across different entities, ensuring a structured approach to data management that supports business operations and decision-making.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `T_TRX` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Transaction references Account | 🔗 DB Foreign Key |
| `T_TRX` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Transaction references Branch | 🔗 DB Foreign Key |
| `T_TRX` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Transaction references Channel | 🔗 DB Foreign Key |
| `T_TRX` | `CURR_NO` | `M_CURR` | `CURR_NO` | Transaction references Currency | 🔗 DB Foreign Key |
| `T_TRX` | `CUST_NO` | `M_CUST` | `CUST_NO` | Transaction references Customer | 🔗 DB Foreign Key |
| `T_TRX` | `DT_NO` | `M_CAL` | `DT_NO` | Transaction references Date | 🔗 DB Foreign Key |
| `T_TRX` | `TRX_TP_NO` | `M_TRXTP` | `TRX_TP_NO` | Transaction references Transaction Type | 🔗 DB Foreign Key |
| `T_ACBAL` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Account Balance references Account | 🔗 DB Foreign Key |
| `T_ACBAL` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Account Balance references Branch | 🔗 DB Foreign Key |
| `T_ACBAL` | `CURR_NO` | `M_CURR` | `CURR_NO` | Account Balance references Currency | 🔗 DB Foreign Key |
| `T_ACBAL` | `CUST_NO` | `M_CUST` | `CUST_NO` | Account Balance references Customer | 🔗 DB Foreign Key |
| `T_ACBAL` | `DT_NO` | `M_CAL` | `DT_NO` | Account Balance references Date | 🔗 DB Foreign Key |
| `T_ACBAL` | `PROD_NO` | `M_PROD` | `PROD_NO` | Account Balance references Product | 🔗 DB Foreign Key |
| `T_CUACR` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Customer-Account Relationship references Account | 🔗 DB Foreign Key |
| `T_CUACR` | `CUST_NO` | `M_CUST` | `CUST_NO` | Customer-Account Relationship references Customer | 🔗 DB Foreign Key |
| `T_CUACR` | `END_DT_NO` | `M_CAL` | `DT_NO` | Customer-Account Relationship references End Date | 🔗 DB Foreign Key |
| `T_CUACR` | `REL_TP_NO` | `M_RELTP` | `REL_TP_NO` | Customer-Account Relationship references Relationship Type | 🔗 DB Foreign Key |
| `T_CUACR` | `STRT_DT_NO` | `M_CAL` | `DT_NO` | Customer-Account Relationship references Start Date | 🔗 DB Foreign Key |
| `T_CINTR` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Customer Interaction references Branch | 🔗 DB Foreign Key |
| `T_CINTR` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Customer Interaction references Channel | 🔗 DB Foreign Key |
| `T_CINTR` | `CMPGN_NO` | `M_CMPGN` | `CMPGN_NO` | Customer Interaction references Campaign | 🔗 DB Foreign Key |
| `T_CINTR` | `CUST_NO` | `M_CUST` | `CUST_NO` | Customer Interaction references Customer | 🔗 DB Foreign Key |
| `T_CINTR` | `DT_NO` | `M_CAL` | `DT_NO` | Customer Interaction references Calendar | 🔗 DB Foreign Key |
| `T_CINTR` | `EMP_NO` | `M_EMP` | `EMP_NO` | Customer Interaction references Employee | 🔗 DB Foreign Key |
| `T_CMRSP` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Customer Response references Channel | 🔗 DB Foreign Key |
| `T_CMRSP` | `CMPGN_NO` | `M_CMPGN` | `CMPGN_NO` | Customer Response references Campaign | 🔗 DB Foreign Key |
| `T_CMRSP` | `CUST_NO` | `M_CUST` | `CUST_NO` | Customer Response references Customer | 🔗 DB Foreign Key |
| `T_CMRSP` | `DT_NO` | `M_CAL` | `DT_NO` | Customer Response references Calendar | 🔗 DB Foreign Key |
| `T_CMRSP` | `PROD_NO` | `M_PROD` | `PROD_NO` | Customer Response references Product | 🔗 DB Foreign Key |
| `T_LNPMT` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Loan Payment references Account | 🔗 DB Foreign Key |
| `T_LNPMT` | `CURR_NO` | `M_CURR` | `CURR_NO` | Loan Payment references Currency | 🔗 DB Foreign Key |
| `T_LNPMT` | `CUST_NO` | `M_CUST` | `CUST_NO` | Loan Payment references Customer | 🔗 DB Foreign Key |
| `T_LNPMT` | `DT_NO` | `M_CAL` | `DT_NO` | Loan Payment references Calendar | 🔗 DB Foreign Key |
| `T_LNPMT` | `PROD_NO` | `M_PROD` | `PROD_NO` | Loan Payment references Product | 🔗 DB Foreign Key |
| `M_ACCT` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Account references Branch | 🔗 DB Foreign Key |
| `M_ACCT` | `CURR_NO` | `M_CURR` | `CURR_NO` | Account references Currency | 🔗 DB Foreign Key |
| `M_ACCT` | `PROD_NO` | `M_PROD` | `PROD_NO` | Account references Product | 🔗 DB Foreign Key |
| `M_ACCT` | `STAT_NO` | `M_ACST` | `STAT_NO` | Account references Account Status | 🔗 DB Foreign Key |
| `M_BRNCH` | `GEO_NO` | `M_GEO` | `GEO_NO` | Branch references Geographical Information | 🔗 DB Foreign Key |
| `M_CUST` | `GEO_NO` | `M_GEO` | `GEO_NO` | Customer references Geographical Information | 🔗 DB Foreign Key |
| `M_CUST` | `SEG_NO` | `M_CSEG` | `SEG_NO` | Customer references Customer Segmentation | 🔗 DB Foreign Key |
| `M_CMPGN` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Campaign references Channel | 🔗 DB Foreign Key |
| `M_CMPGN` | `PROD_NO` | `M_PROD` | `PROD_NO` | Campaign references Product | 🔗 DB Foreign Key |
| `M_EMP` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Employee belongs to Branch | 🔗 DB Foreign Key |
| `M_EMP` | `MGR_EMP_NO` | `M_EMP` | `EMP_NO` | Employee manages Employee | 🔗 DB Foreign Key |

## Table: `M_CAL`

**Business Entity:** Calendar

This table serves as a calendar reference, detailing various date attributes including weekdays, months, and holidays.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `DT_NO` | Date Number | INT | 20180101, 20180102, 20180103 | A unique identifier for each date in the calendar. |
| `FULL_DT` | Full Date | DATE | — | The complete date representation. |
| `DY_WK` | Day of Week | SMALLINT | 1, 2, 3 | The day of the week represented as an integer (1=Monday, 2=Tuesday, etc.). |
| `DY_NM` | Day Name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | The name of the day in Greek. |
| `DY_MON` | Day of Month | SMALLINT | 1, 2, 3 | The day of the month represented as an integer. |
| `DY_YR` | Day of Year | SMALLINT | 1, 2, 3 | The day of the year represented as an integer. |
| `WK_YR` | Week of Year | SMALLINT | 1, 2, 3 | The week of the year represented as an integer. |
| `MON_NUM` | Month Number | SMALLINT | 1, 2, 3 | The month of the year represented as an integer. |
| `MON_NM` | Month Name | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | The name of the month in Greek. |
| `QTR` | Quarter | SMALLINT | 1, 2, 3 | The quarter of the year represented as an integer. |
| `QTR_NM` | Quarter Name | VARCHAR(2) | Q1, Q2, Q3 | The designation of the quarter (e.g., Q1, Q2). |
| `YR` | Year | SMALLINT | 2018, 2019, 2020 | The year represented as an integer. |
| `WKND_FL` | Weekend Flag | TINYINT(1) | 0, 1 | A flag indicating whether the date falls on a weekend (1=True, 0=False). |
| `HLDY_FL` | Holiday Flag | TINYINT(1) | 1, 0 | A flag indicating whether the date is a holiday (1=True, 0=False). |
| `HLDY_NM` | Holiday Name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | The name of the holiday in Greek, if applicable. |
| `FSC_YR` | Fiscal Year | SMALLINT | 2018, 2019, 2020 | The fiscal year represented as an integer. |
| `FSC_QTR` | Fiscal Quarter | SMALLINT | 1, 2, 3 | The fiscal quarter represented as an integer. |

## Table: `T_TRX`

**Business Entity:** Transaction

This table records transactions, detailing the involved accounts, customers, channels, and other related information.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `TRX_NO` | Transaction Number | BIGINT | 357, 2842, 3601 | A unique identifier for each transaction. |
| `TRX_ID` | Transaction ID | VARCHAR(40) | TXN99999999, TXN99999999, TXN99999999 | A unique alphanumeric identifier for the transaction, consistent across records. |
| `DT_NO` | Date Number | INT | — | A reference to the date on which the transaction occurred. |
| `ACCT_NO` | Account Number | INT | — | A reference to the account involved in the transaction. |
| `CUST_NO` | Customer Number | INT | — | A reference to the customer associated with the transaction. |
| `TRX_TP_NO` | Transaction Type Number | INT | — | A reference to the type of transaction. |
| `CHNL_NO` | Channel Number | INT | — | A reference to the channel through which the transaction was conducted. |
| `BRNCH_NO` | Branch Number | INT | — | A reference to the branch where the transaction took place. |
| `CURR_NO` | Currency Number | INT | — | A reference to the currency used in the transaction. |
| `CPTY_ACCT` | Counterparty Account | VARCHAR(40) | GR99999999999999, GR99999999999999, GR99999999999999 | The account number of the counterparty involved in the transaction, typically in IBAN format. |
| `AMT` | Transaction Amount | DECIMAL(18,2) | — | The amount of money involved in the transaction. |
| `AMT_BAS_CURR` | Amount in Base Currency | DECIMAL(18,2) | — | The amount converted to the base currency. |
| `FEE_AMT` | Fee Amount | DECIMAL(12,2) | — | Any fees associated with the transaction. |
| `FX_RT` | Foreign Exchange Rate | DECIMAL(14,6) | — | The exchange rate applied to the transaction, if applicable. |
| `BAL_AFT` | Balance After Transaction | DECIMAL(18,2) | — | The account balance after the transaction has been processed. |
| `TRX_TS` | Transaction Timestamp | DATETIME | — | The exact date and time when the transaction took place. |

## Table: `T_ACBAL`

**Business Entity:** Account Balance

This table records account balances at specific dates, providing insights into financial status over time.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `BAL_NO` | Balance Number | BIGINT | 1, 2, 3 | A unique identifier for each balance record. |
| `DT_NO` | Date Number | INT | — | A reference to the date of the balance record. |
| `ACCT_NO` | Account Number | INT | — | A reference to the account for which the balance is recorded. |
| `CUST_NO` | Customer Number | INT | — | A reference to the customer associated with the account balance. |
| `PROD_NO` | Product Number | INT | — | A reference to the product associated with the account balance. |
| `BRNCH_NO` | Branch Number | INT | — | A reference to the branch associated with the account balance. |
| `CURR_NO` | Currency Number | INT | — | A reference to the currency of the account balance. |
| `OPN_BAL` | Opening Balance | DECIMAL(18,2) | — | The balance at the start of the period. |
| `CLS_BAL` | Closing Balance | DECIMAL(18,2) | — | The balance at the end of the period. |
| `AVG_BAL` | Average Balance | DECIMAL(18,2) | — | The average balance over the period. |
| `MIN_BAL` | Minimum Balance | DECIMAL(18,2) | — | The lowest balance recorded during the period. |
| `MAX_BAL` | Maximum Balance | DECIMAL(18,2) | — | The highest balance recorded during the period. |
| `TOT_CR` | Total Credits | DECIMAL(18,2) | — | The total amount credited to the account during the period. |
| `TOT_DR` | Total Debits | DECIMAL(18,2) | — | The total amount debited from the account during the period. |
| `TRX_CNT` | Transaction Count | INT | 7, 18, 31 | The total number of transactions recorded during the period. |
| `INT_ACCR` | Interest Accrued | DECIMAL(18,2) | — | The interest accrued on the account during the period. |
| `CLS_BAL_BAS` | Closing Balance in Base Currency | DECIMAL(18,2) | — | The closing balance expressed in the base currency. |

## Table: `T_CUACR`

**Business Entity:** Customer-Account Relationship

This table captures the relationships between customers and accounts, including details about ownership percentages and relationship types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `REL_NO` | Relationship Number | BIGINT | 1, 3, 4 | A unique identifier for each customer-account relationship record. |
| `CUST_NO` | Customer Number | INT | — | A reference to the customer involved in the relationship. |
| `ACCT_NO` | Account Number | INT | — | A reference to the account involved in the relationship. |
| `REL_TP_NO` | Relationship Type Number | INT | — | A reference to the type of relationship (e.g., primary, joint). |
| `STRT_DT_NO` | Start Date Number | INT | — | A reference to the start date of the relationship. |
| `END_DT_NO` | End Date Number | INT | — | A reference to the end date of the relationship, if applicable. |
| `OWN_PCT` | Ownership Percentage | DECIMAL(5,2) | — | The percentage of ownership that the customer has in the account. |
| `PRIM_FL` | Primary Flag | TINYINT(1) | 1, 0 | A flag indicating whether this is the primary relationship for the customer (1=True, 0=False). |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | A flag indicating whether the relationship is currently active (1=True). |

## Table: `T_CINTR`

**Business Entity:** Customer Interaction

This table stores records of customer interactions, detailing the nature of each interaction, the involved parties, and the outcomes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `INTR_NO` | Interaction Number | BIGINT | 429, 618, 742 | Unique identifier for each customer interaction. |
| `INTR_ID` | Interaction ID | VARCHAR(40) | INT9999999, INT9999999, INT9999999 | Identifier for the interaction, formatted as a string starting with 'INT'. |
| `DT_NO` | Date Number | INT | — | Foreign key referencing the date of the interaction from the Calendar table. |
| `CUST_NO` | Customer Number | INT | — | Foreign key referencing the customer involved in the interaction. |
| `EMP_NO` | Employee Number | INT | — | Foreign key referencing the employee handling the interaction. |
| `CHNL_NO` | Channel Number | INT | — | Foreign key referencing the channel through which the interaction took place. |
| `BRNCH_NO` | Branch Number | INT | — | Foreign key referencing the branch where the interaction occurred. |
| `CMPGN_NO` | Campaign Number | INT | — | Foreign key referencing the campaign associated with the interaction. |
| `INTR_TP` | Interaction Type | VARCHAR(40) | General Feedback, Account Update, Inquiry | The type of interaction that occurred, such as feedback or inquiries. |
| `INTR_SUBJ` | Interaction Subject | VARCHAR(150) | Αναφορά ύποπτης συναλλαγής, Ερώτημα για επιτόκια, Αίτημα νέας κάρτας | The subject or topic of the interaction. |
| `INTR_OUTC` | Interaction Outcome | VARCHAR(80) | Pending, Closed - No Action, Resolved | The outcome of the interaction, indicating its resolution status. |
| `DUR_MNS` | Duration in Minutes | DECIMAL(8,2) | — | The duration of the interaction in minutes. |
| `SAT_SCR` | Satisfaction Score | SMALLINT | 4, 5, 9 | The customer satisfaction score provided after the interaction, ranging from 1 to 10. |
| `RSLV_FL` | Resolution Flag | TINYINT(1) | 1, 0 | Flag indicating whether the interaction was resolved (1) or not (0). |
| `INTR_TS` | Interaction Timestamp | DATETIME | — | The timestamp of when the interaction occurred. |

## Table: `T_CMRSP`

**Business Entity:** Customer Response

This table stores records of customer responses to campaigns, detailing the nature of the response and financial implications.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `RESP_NO` | Response Number | BIGINT | 733, 1097, 1691 | Unique identifier for each customer response. |
| `DT_NO` | Date Number | INT | — | Foreign key referencing the date of the response from the Calendar table. |
| `CUST_NO` | Customer Number | INT | — | Foreign key referencing the customer who made the response. |
| `CMPGN_NO` | Campaign Number | INT | — | Foreign key referencing the campaign related to the response. |
| `CHNL_NO` | Channel Number | INT | — | Foreign key referencing the channel through which the response was made. |
| `PROD_NO` | Product Number | INT | — | Foreign key referencing the product associated with the response. |
| `RESP_TP` | Response Type | VARCHAR(40) | Clicked, Sent, Opened | Type of response given by the customer, such as clicks or opens. |
| `RESP` | Response Value | SMALLINT | 1, 0 | Value indicating the response, typically binary (1 or 0). |
| `CONV` | Conversion Value | SMALLINT | 0, 1 | Value indicating whether the response led to a conversion (1) or not (0). |
| `REV_GEN` | Revenue Generated | DECIMAL(18,2) | — | The revenue generated from the response. |
| `CST` | Cost | DECIMAL(18,2) | — | The cost associated with the response. |

## Table: `T_LNPMT`

**Business Entity:** Loan Payment

This table stores records of loan payments made by customers, including payment amounts and outstanding balances.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `LN_PMT_NO` | Loan Payment Number | BIGINT | 5, 38, 40 | Unique identifier for each loan payment. |
| `DT_NO` | Date Number | INT | — | Foreign key referencing the date of the loan payment from the Calendar table. |
| `ACCT_NO` | Account Number | INT | — | Foreign key referencing the account for which the payment is made. |
| `CUST_NO` | Customer Number | INT | — | Foreign key referencing the customer making the payment. |
| `PROD_NO` | Product Number | INT | — | Foreign key referencing the product related to the payment. |
| `CURR_NO` | Currency Number | INT | — | Foreign key referencing the currency used for the payment. |
| `PMT_NUM` | Payment Number | INT | 1, 2, 3 | Indicates the sequence number of the payment made for the loan. |
| `PMT_AMT` | Payment Amount | DECIMAL(18,2) | — | The total amount paid in the loan payment. |
| `PRNC_AMT` | Principal Amount | DECIMAL(18,2) | — | The portion of the payment that goes towards the principal balance. |
| `INT_AMT` | Interest Amount | DECIMAL(18,2) | — | The portion of the payment that goes towards interest. |
| `OUTST_BAL` | Outstanding Balance | DECIMAL(18,2) | — | The remaining balance on the loan after the payment is applied. |
| `LT_FL` | Late Flag | TINYINT(1) | 0, 1 | Flag indicating whether the payment is late (1) or not (0). |
| `DYS_LT` | Days Late | INT | 0, 17, 12 | The number of days the payment is late, if applicable. |

## Table: `M_ACCT`

**Business Entity:** Account

This table stores information related to customer accounts, including account details, status, and associated entities.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `ACCT_NO` | Account Number | INT | 1, 15, 36 | Unique identifier for each account record. |
| `ACCT_ID` | Account ID | VARCHAR(30) | ACC9999999, ACC9999999, ACC9999999 | Identifier for the account used for tracking or referencing purposes. |
| `ACCT_NUM` | Account Number Format | VARCHAR(40) | GR999999999999999999, GR999999999999999999, GR999999999999999999 | Account number in a specific format, often an IBAN or similar structure. |
| `IBAN` | IBAN Format | VARCHAR(34) | GR9999999999999999999, GR9999999999999999999, GR9999999999999999999 | International Bank Account Number associated with the account. |
| `ACCT_NM` | Account Name | VARCHAR(120) | — | Name associated with the account, typically the customer's name or business name. ⚠️ *needs feedback* |
| `PROD_NO` | Product Number | INT | — | Foreign key referencing the product associated with the account. |
| `BRNCH_NO` | Branch Number | INT | — | Foreign key referencing the branch where the account is held. |
| `CURR_NO` | Currency Number | INT | — | Foreign key referencing the currency used for the account. |
| `STAT_NO` | Status Number | INT | — | Foreign key referencing the current status of the account. |
| `ACCT_OPN_DT` | Account Opening Date | DATE | — | Date when the account was opened. |
| `ACCT_CLS_DT` | Account Closing Date | DATE | — | Date when the account was closed, if applicable. |
| `INT_RT` | Interest Rate | DECIMAL(7,4) | — | Interest rate applied to the account. |
| `CRD_LMT` | Credit Limit | DECIMAL(18,2) | — | Credit limit associated with the account, if applicable. |
| `OVD_LMT` | Overdraft Limit | DECIMAL(18,2) | — | Overdraft limit associated with the account, if applicable. |
| `JNT_ACCT_FL` | Joint Account Flag | TINYINT(1) | 0, 1 | Flag indicating whether the account is a joint account (1) or not (0). |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | Effective date for the current record version in a slowly changing dimension context. |
| `SCD_END_DT` | SCD End Date | DATE | — | End date for the current record version in a slowly changing dimension context, indicating it's current. |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Flag indicating if this record is the current version in a slowly changing dimension context. |
| `SCD_VER` | SCD Version | INT | 1 | Version number for tracking changes in a slowly changing dimension context. |

## Table: `M_BRNCH`

**Business Entity:** Branch

The M_BRNCH table stores information about branches, including their identification, geographical location, and operational status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `BRNCH_NO` | Branch Number | INT | 29, 33, 60 | A unique identifier for each branch. |
| `BRNCH_ID` | Branch ID | VARCHAR(30) | BR9999, BR9999, BR9999 | A unique code assigned to each branch. |
| `BRNCH_CD` | Branch Code | VARCHAR(30) | B-9999, B-9999, B-9999 | A code representing the branch. |
| `BRNCH_NM` | Branch Name | VARCHAR(100) | Κατάστημα Aaaaa 9, Κατάστημα Aaaaaaaa 9, Κατάστημα Aaaaaaaaaaa 9 | The name of the branch. |
| `BRNCH_TP` | Branch Type | VARCHAR(30) | Digital, Sub, Main | Type of branch, indicating its operational model. |
| `GEO_NO` | Geographical Location Number | INT | — | Reference to geographical information for the branch. |
| `TEL` | Branch Phone Number | VARCHAR(30) | +999999999999, 9999999999, 9999999999 | Contact phone number for the branch. |
| `OPN_DT` | Opening Date | DATE | — | The date when the branch was opened. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicator of whether the branch is currently active. |

## Table: `M_CHNL`

**Business Entity:** Channel

The M_CHNL table contains information about various channels used for customer interaction and transactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CHNL_NO` | Channel Number | INT | 1, 2, 3 | Unique identifier for each channel. |
| `CHNL_CD` | Channel Code | VARCHAR(20) | BR, ATM, MOBILE | A code representing the type of channel. |
| `CHNL_NM` | Channel Name | VARCHAR(50) | Κατάστημα, ATM, Mobile App | The name of the channel. |
| `CHNL_CAT` | Channel Category | VARCHAR(30) | Physical, Digital, Assisted | Category of the channel indicating its nature. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicator of whether the channel is currently active. |

## Table: `M_CURR`

**Business Entity:** Currency

The M_CURR table stores information about different currencies used in transactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CURR_NO` | Currency Number | INT | 1, 2, 3 | Unique identifier for each currency. |
| `CURR_CD` | Currency Code | CHAR(3) | EUR, USD, GBP | The code representing the currency. |
| `CURR_NM` | Currency Name | VARCHAR(50) | Ευρώ, Δολάριο ΗΠΑ, Λίρα Αγγλίας | The full name of the currency. |
| `CURR_SYM` | Currency Symbol | VARCHAR(5) | €, $, £ | Symbol used to represent the currency. |
| `BAS_CURR_FL` | Base Currency Flag | TINYINT(1) | 1, 0 | Indicator of whether this currency is the base currency. |

## Table: `M_CUST`

**Business Entity:** Customer

The M_CUST table contains detailed information about customers, including personal and contact details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CUST_NO` | Customer Number | INT | 5875, 5267, 7597 | Unique identifier for each customer. |
| `CUST_ID` | Customer ID | VARCHAR(30) | CUST999999, CUST999999, CUST999999 | A unique code assigned to each customer. |
| `CUST_TP` | Customer Type | VARCHAR(20) | Individual, Corporate | Type of customer, indicating whether they are an individual or a corporate entity. |
| `FRST_NM` | First Name | VARCHAR(60) | Aaaaaaaaa, Aaaaa, Aaaaaaaaaaaaa | The first name of the customer. |
| `LST_NM` | Last Name | VARCHAR(60) | Aaaaaaaa, Aaaaaa, Aaaaaa | The last name of the customer. |
| `FULL_NM` | Full Name | VARCHAR(120) | Aaaaaaaaa Aaaaaaaa, Aaaaa Aaaaaa, Aaaaaaaaaaaaa Aaaaaa | The full name of the customer, combining first and last names. |
| `CMPNY_NM` | Company Name | VARCHAR(150) | Aaaaaaaaaa-Aaaaaaaa, Aaaaaaaa, Aaaaaa aaa Aaaaaaaaa…, Aaaaaaaaaa-Aaaaaaaaaa | The name of the company associated with the customer, if applicable. |
| `DT_BRTH` | Date of Birth | DATE | — | The date of birth of the customer. |
| `GNDR` | Gender | VARCHAR(10) | F, M | The gender of the customer. |
| `MRTL_STAT` | Marital Status | VARCHAR(20) | Married, Single, Widowed | The marital status of the customer. |
| `TAX_ID` | Tax ID | VARCHAR(20) | 999999999, 999999999, 999999999 | The tax identification number of the customer. |
| `NATL_ID` | National ID | VARCHAR(20) | 999999999, 999999999, 999999999 | The national identification number of the customer. |
| `EML` | Email Address | VARCHAR(120) | aaaaaa.aaaaaaaaaaa@aaaaaaa.aaa, aaaaaaaaaaaa@aaaaaaa.aaa, aaaaaa99@aaaaaaa.aaa | Email address of the customer. |
| `TEL` | Telephone Number | VARCHAR(30) | 9999999999, (+99) 9999 999999, 9999999999 | Telephone contact number for the customer. |
| `MOB` | Mobile Number | VARCHAR(30) | (+99) 9999 999999, 9999 999999, 9999 999 999 | Mobile contact number for the customer. |
| `OCC` | Occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | Occupation of the customer. |
| `INC_BRKT` | Income Bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | Income bracket of the customer. |
| `EDU_LVL` | Education Level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | Education level of the customer. |
| `NAT` | Nationality | VARCHAR(50) | Ελληνική | Nationality of the customer. |
| `SEG_NO` | Segmentation Number | INT | — | Reference to customer segmentation. |
| `GEO_NO` | Geographical Location Number | INT | — | Reference to geographical information for the customer. |
| `RSK_PRF` | Risk Profile | VARCHAR(20) | Low, High, Medium | Risk profile classification of the customer. |
| `KYC_STAT` | KYC Status | VARCHAR(20) | Verified, Expired, Pending | Know Your Customer status for regulatory compliance. |
| `ONB_DT` | Onboarding Date | DATE | — | The date when the customer was onboarded. |
| `PREF_CHNL` | Preferred Channel | VARCHAR(30) | WEB, CALL, RM | The preferred channel of interaction for the customer. |
| `PREF_LANG` | Preferred Language | VARCHAR(20) | el | Preferred language of the customer. |
| `MKT_CNST` | Marketing Consent | TINYINT(1) | 0, 1 | Indicator of whether the customer has consented to marketing communications. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicator of whether the customer is currently active. |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | The date from which this version of the customer record became active. |
| `SCD_END_DT` | SCD End Date | DATE | — | The date on which this version of the customer record expired. |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Indicator of whether this is the current version of the customer record. |
| `SCD_VER` | SCD Version | INT | 1 | Version number for the slowly changing dimension record. |

## Table: `M_TRXTP`

**Business Entity:** Transaction Type

Stores various types of transactions that can occur in the system, including deposits, withdrawals, and transfers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `TRX_TP_NO` | Transaction Type Number | INT | 1, 2, 3 | Unique identifier for the transaction type. |
| `TRX_TP_CD` | Transaction Type Code | VARCHAR(20) | DEP, WD, TRF_IN | Code representing the type of transaction (e.g., deposit, withdrawal). |
| `TRX_TP_NM` | Transaction Type Name | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | Human-readable name of the transaction type. |
| `TRX_CAT` | Transaction Category | VARCHAR(10) | Credit, Debit | Category of the transaction (e.g., credit or debit). |
| `DSCR` | Transaction Description | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | Description of the transaction type. |

## Table: `M_PROD`

**Business Entity:** Product

Stores information about various banking products offered, including accounts, loans, and cards.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `PROD_NO` | Product Number | INT | 1, 2, 3 | Unique identifier for the product. |
| `PROD_ID` | Product ID | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | System identifier for the product. |
| `PROD_CD` | Product Code | VARCHAR(30) | P-1001, P-1002, P-1003 | A code representing the product, typically used in transactions. |
| `PROD_NM` | Product Name | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | Human-readable name of the product. |
| `PROD_CAT` | Product Category | VARCHAR(50) | Deposit, Loan, Card | Category of the product (e.g., deposit, loan, card). |
| `PROD_SUBCAT` | Product Subcategory | VARCHAR(50) | Savings, Current, Term Deposit | Subcategory of the product under its main category. |
| `PROD_TP` | Product Type | VARCHAR(50) | Savings Account, Current Account, Term Deposit | Type of the product being offered. |
| `BAS_INT_RT` | Base Interest Rate | DECIMAL(7,4) | — | Base interest rate applicable to the product. |
| `MIN_BAL` | Minimum Balance | DECIMAL(18,2) | — | Minimum balance required to maintain the product. |
| `MTHLY_FEE` | Monthly Fee | DECIMAL(12,2) | — | Monthly fee associated with the product. |
| `ANNL_FEE` | Annual Fee | DECIMAL(12,2) | — | Annual fee associated with the product. |
| `LNCH_DT` | Launch Date | DATE | — | The date when the product was launched. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicates if the product is currently active. |
| `DSCR` | Description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the product. |

## Table: `M_RELTP`

**Business Entity:** Relationship Type

Stores information about the types of relationships customers can have with their accounts, such as primary, joint, or authorized signer.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `REL_TP_NO` | Relationship Type Number | INT | 1, 2, 3 | Unique identifier for the relationship type. |
| `REL_TP_CD` | Relationship Type Code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | Code representing the relationship type. |
| `REL_TP_NM` | Relationship Type Name | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | Human-readable name for the relationship type. |
| `DSCR` | Description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | Description of the relationship type. |

## Table: `M_CMPGN`

**Business Entity:** Campaign

Stores information about marketing campaigns designed to promote products and services to customers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CMPGN_NO` | Campaign Number | INT | 2, 5, 6 | Unique identifier for the campaign. |
| `CMPGN_ID` | Campaign ID | VARCHAR(30) | CMP9999, CMP9999, CMP9999, CMP9999 | System identifier for the campaign. |
| `CMPGN_NM` | Campaign Name | VARCHAR(120) | Καμπάνια Aaaaaaaa aaaa aaaaaaa…, Καμπάνια Aaaaaaaa aaaaaaaaaa a…, Καμπάνια Aaaaaaaa aaaaaaaaaaa …, CMP9999 | Human-readable name of the campaign. |
| `CMPGN_TP` | Campaign Type | VARCHAR(40) | Email, Outbound Call, Direct Mail | Type of the campaign (e.g., email, call, direct mail). |
| `CHNL_NO` | Channel Number | INT | — | Identifier for the channel through which the campaign is conducted. |
| `PROD_NO` | Product Number | INT | — | Identifier for the product associated with the campaign. |
| `TRGT_SEG` | Target Segment | VARCHAR(50) | MASS_AFF, AFFLUENT, MASS | The target segment for the campaign. |
| `OBJ` | Objective | VARCHAR(120) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | Objective of the campaign. |
| `BDGT` | Budget | DECIMAL(18,2) | — | Budget allocated for the campaign. |
| `STRT_DT` | Start Date | DATE | — | Start date of the campaign. |
| `END_DT` | End Date | DATE | — | End date of the campaign. |
| `ACT_FL` | Active Flag | TINYINT(1) | 0, 1 | Indicates if the campaign is currently active. |

## Table: `M_EMP`

**Business Entity:** Employee

This table stores information about employees, including their personal details, job titles, departmental affiliations, and employment status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `EMP_NO` | Employee Number | INT | 119, 146, 150 | Unique identifier for each employee in the organization. |
| `EMP_ID` | Employee ID | VARCHAR(30) | EMP99999, EMP99999, EMP99999 | Identifier assigned to each employee, typically used for internal tracking. |
| `FRST_NM` | First Name | VARCHAR(60) | Aaaa, Aaaaaaaaa, Aaaaaaaa | The first name of the employee. |
| `LST_NM` | Last Name | VARCHAR(60) | Aaaaaaaaa, Aaaaaaaaa, Aaaaaa | The last name of the employee. |
| `FULL_NM` | Full Name | VARCHAR(120) | Aaaa Aaaaaaaaa, Aaaaaaaaa Aaaaaaaaa, Aaaaaaaa Aaaaaa | The full name of the employee, combining first and last names. |
| `JOB_TTL` | Job Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | The job title or position held by the employee within the company. |
| `DEPT` | Department | VARCHAR(80) | Private Banking, Retail Banking, Credit | The department in which the employee works. |
| `ROLE` | Role | VARCHAR(60) | Private Banker, Relationship Manager, Loan Officer | The role of the employee within the organization, which may overlap with job title. |
| `BRNCH_NO` | Branch Number | INT | — | Identifier for the branch where the employee works, linking to the Branch table. |
| `MGR_EMP_NO` | Manager Employee Number | INT | — | Identifier for the employee's manager, linking back to the Employee table. |
| `EML` | Email Address | VARCHAR(120) | aaaaaaaaaaaaaa@aaaaaaa.aaa, aaaaaaaaa.aaaaaaa@aaaaaaa.aaa, aaaaaaaaaa.aaaaaaaa@aaaaaaa.aa | Email address of the employee |
| `TEL` | Phone Number | VARCHAR(30) | +99 9999 999999, 9999 999 999, 999 9999999 | Phone number of the employee |
| `HIRE_DT` | Hire Date | DATE | — | The date when the employee was hired by the organization. |
| `TERM_DT` | Termination Date | DATE | — | The date when the employee's employment was terminated, if applicable. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1, 0 | Indicator of whether the employee is currently active (1) or inactive (0). |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | The date from which this version of the employee record became effective (Slowly Changing Dimension). |
| `SCD_END_DT` | SCD End Date | DATE | — | The date on which this version of the employee record expires (Slowly Changing Dimension). |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Indicator of whether this record is the current version (1) or not (0) (Slowly Changing Dimension). |
| `SCD_VER` | SCD Version | INT | 1 | Version counter for the employee record, incremented with each change (Slowly Changing Dimension). |

## Table: `M_ACST`

**Business Entity:** Account Status

This table stores information about the status of accounts, including codes, names, and descriptions of various statuses.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `STAT_NO` | Status Number | INT | 1, 2, 3 | Unique identifier for each account status. |
| `STAT_CD` | Status Code | VARCHAR(20) | ACT, DORM, FROZEN | Code representing the account status |
| `STAT_NM` | Status Name | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | Name of the account status in a specific language. |
| `STAT_DSCR` | Status Description | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | Description providing details about the account status. |
| `ACT_STAT_FL` | Active Status Flag | TINYINT(1) | 1, 0 | Indicator of whether the status is currently active (1) or inactive (0). |

## Table: `M_GEO`

**Business Entity:** Geographical Location

This table stores geographical information related to addresses, including city, region, country, and geographical coordinates.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `GEO_NO` | Geographical Number | INT | 1, 2, 3 | Unique identifier for each geographical location. |
| `ADDR_LN1` | Address Line 1 | VARCHAR(150) | Aaaaaaaa Aaaaaa Aaaaa 99, Aaa. Aaaaaaaaaa 999, Aaaaaaaaaaaa 9 | The first line of the address for the geographical location. |
| `PST_CD` | Postal Code | VARCHAR(15) | 999 99, ΤΚ 999 99, 99999 | Postal code associated with the geographical location. |
| `CTY` | City | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | The city associated with the geographical location. |
| `RGN` | Region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | The region associated with the geographical location. |
| `CTRY` | Country | VARCHAR(80) | Ελλάδα | The country associated with the geographical location. |
| `CTRY_CD` | Country Code | CHAR(2) | GR | The ISO code representing the country of the geographical location. |
| `CONT` | Continent | VARCHAR(30) | Europe | The continent on which the geographical location is situated. |
| `LAT` | Latitude | DECIMAL(9,6) | — | The latitude coordinate of the geographical location. |
| `LON` | Longitude | DECIMAL(9,6) | — | The longitude coordinate of the geographical location. |

## Table: `M_CSEG`

**Business Entity:** Customer Segmentation

This table stores information regarding customer segments, including codes, names, descriptions, and tier levels.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `SEG_NO` | Segment Number | INT | 1, 2, 3 | Unique identifier for each customer segment. |
| `SEG_CD` | Segment Code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | Code representing the customer segment. |
| `SEG_NM` | Segment Name | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | Name of the customer segment. |
| `SEG_DSCR` | Segment Description | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | Description providing details about the customer segment. |
| `TIER_LVL` | Tier Level | SMALLINT | 1, 2, 3 | Tier level of the customer segment, indicating its rank or status. |
| `MIN_REL_VAL` | Minimum Relative Value | DECIMAL(18,2) | — | The minimum relative value associated with the customer segment. |
| `MAX_REL_VAL` | Maximum Relative Value | DECIMAL(18,2) | — | The maximum relative value associated with the customer segment. |
