# Database Documentation

## Overview

The database schema serves as a comprehensive model for a financial or customer relationship management system, encompassing key entities such as transactions, accounts, customers, products, and employees. It effectively captures the intricate relationships among these entities, including aspects like branches, channels, and geographical information, which are essential for maintaining data integrity. The well-defined structure and relationships between tables enable efficient querying and support various business operations, ensuring that the system can effectively manage customer interactions and financial transactions.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `T_TRX` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Transaction references Account | 🔗 DB Foreign Key |
| `T_TRX` | `CUST_NO` | `M_CUST` | `CUST_NO` | Transaction references Customer | 🔗 DB Foreign Key |
| `T_TRX` | `DT_NO` | `M_CAL` | `DT_NO` | Transaction references Date | 🔗 DB Foreign Key |
| `T_TRX` | `TRX_TP_NO` | `M_TRXTP` | `TRX_TP_NO` | Transaction references Transaction Type | 🔗 DB Foreign Key |
| `T_TRX` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Transaction references Channel | 🔗 DB Foreign Key |
| `T_TRX` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Transaction references Branch | 🔗 DB Foreign Key |
| `T_TRX` | `CURR_NO` | `M_CURR` | `CURR_NO` | Transaction references Currency | 🔗 DB Foreign Key |
| `T_ACBAL` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Account Balance references Account | 🔗 DB Foreign Key |
| `T_ACBAL` | `CUST_NO` | `M_CUST` | `CUST_NO` | Account Balance references Customer | 🔗 DB Foreign Key |
| `T_ACBAL` | `DT_NO` | `M_CAL` | `DT_NO` | Account Balance references Date | 🔗 DB Foreign Key |
| `T_ACBAL` | `PROD_NO` | `M_PROD` | `PROD_NO` | Account Balance references Product | 🔗 DB Foreign Key |
| `T_ACBAL` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Account Balance references Branch | 🔗 DB Foreign Key |
| `T_ACBAL` | `CURR_NO` | `M_CURR` | `CURR_NO` | Account Balance references Currency | 🔗 DB Foreign Key |
| `T_CUACR` | `CUST_NO` | `M_CUST` | `CUST_NO` | Customer-Account Relationship references Customer | 🔗 DB Foreign Key |
| `T_CUACR` | `ACCT_NO` | `M_ACCT` | `ACCT_NO` | Customer-Account Relationship references Account | 🔗 DB Foreign Key |
| `T_CUACR` | `STRT_DT_NO` | `M_CAL` | `DT_NO` | Customer-Account Relationship references Start Date | 🔗 DB Foreign Key |
| `T_CUACR` | `END_DT_NO` | `M_CAL` | `DT_NO` | Customer-Account Relationship references End Date | 🔗 DB Foreign Key |
| `T_CUACR` | `REL_TP_NO` | `M_RELTP` | `REL_TP_NO` | Customer-Account Relationship references Relationship Type | 🔗 DB Foreign Key |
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
| `M_BRNCH` | `GEO_NO` | `M_GEO` | `GEO_NO` | Branch references Geographical Location | 🔗 DB Foreign Key |
| `M_CUST` | `GEO_NO` | `M_GEO` | `GEO_NO` | Customer references Geographical Location | 🔗 DB Foreign Key |
| `M_CUST` | `SEG_NO` | `M_CSEG` | `SEG_NO` | Customer references Customer Segment | 🔗 DB Foreign Key |
| `M_CMPGN` | `CHNL_NO` | `M_CHNL` | `CHNL_NO` | Campaign references Channel | 🔗 DB Foreign Key |
| `M_CMPGN` | `PROD_NO` | `M_PROD` | `PROD_NO` | Campaign references Product | 🔗 DB Foreign Key |
| `M_EMP` | `BRNCH_NO` | `M_BRNCH` | `BRNCH_NO` | Employee belongs to Branch | 🔗 DB Foreign Key |
| `M_EMP` | `MGR_EMP_NO` | `M_EMP` | `EMP_NO` | Employee manages Employee | 🔗 DB Foreign Key |

## Table: `M_CAL`

**Business Entity:** Calendar

The M_CAL table serves as a calendar reference, storing information about dates, weeks, months, and holidays.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `DT_NO` | Date Number | INT | 20180101, 20180102, 20180103 | A unique identifier for each date entry in the calendar. |
| `FULL_DT` | Full Date | DATE | — | The complete date in a standard format. |
| `DY_WK` | Day of Week | SMALLINT | 1, 2, 3 | The number representing the day of the week (1-7). |
| `DY_NM` | Day Name | VARCHAR(15) | Δευτέρα, Τρίτη, Τετάρτη | The name of the day in the week. |
| `DY_MON` | Day of Month | SMALLINT | 1, 2, 3 | The day of the month (1-31). |
| `DY_YR` | Day of Year | SMALLINT | 1, 2, 3 | The ordinal day of the year (1-366). |
| `WK_YR` | Week of Year | SMALLINT | 1, 2, 3 | The week number in the year (1-53). |
| `MON_NUM` | Month Number | SMALLINT | 1, 2, 3 | The number representing the month (1-12). |
| `MON_NM` | Month Name | VARCHAR(15) | Ιανουάριος, Φεβρουάριος, Μάρτιος | The name of the month. |
| `QTR` | Quarter | SMALLINT | 1, 2, 3 | The quarter of the year (1-4). |
| `QTR_NM` | Quarter Name | VARCHAR(2) | Q1, Q2, Q3 | The name of the quarter (e.g., Q1, Q2). |
| `YR` | Year | SMALLINT | 2018, 2019, 2020 | The year represented in the entry. |
| `WKND_FL` | Weekend Flag | TINYINT(1) | 0, 1 | A flag indicating whether the date falls on a weekend (1 = True, 0 = False). |
| `HLDY_FL` | Holiday Flag | TINYINT(1) | 1, 0 | A flag indicating whether the date is a holiday (1 = True, 0 = False). |
| `HLDY_NM` | Holiday Name | VARCHAR(50) | Πρωτοχρονιά, Θεοφάνεια, Εθνική Εορτή | The name of the holiday if applicable. |
| `FSC_YR` | Fiscal Year | SMALLINT | 2018, 2019, 2020 | The fiscal year associated with the date. |
| `FSC_QTR` | Fiscal Quarter | SMALLINT | 1, 2, 3 | The fiscal quarter associated with the date. |

## Table: `T_TRX`

**Business Entity:** Transaction

The T_TRX table stores records of financial transactions, linking various entities such as accounts, customers, and transaction types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `TRX_NO` | Transaction Number | BIGINT | 357, 2842, 3601 | A unique identifier for each transaction. |
| `TRX_ID` | Transaction ID | VARCHAR(40) | TXN00000001, TXN00000002, TXN00000003 | A unique string identifier for the transaction. |
| `DT_NO` | Date Number | INT | — | Reference to the calendar date of the transaction. |
| `ACCT_NO` | Account Number | INT | — | Reference to the account associated with the transaction. |
| `CUST_NO` | Customer Number | INT | — | Reference to the customer involved in the transaction. |
| `TRX_TP_NO` | Transaction Type Number | INT | — | Reference to the type of transaction being recorded. |
| `CHNL_NO` | Channel Number | INT | — | Reference to the channel through which the transaction occurred. |
| `BRNCH_NO` | Branch Number | INT | — | Reference to the branch where the transaction took place. |
| `CURR_NO` | Currency Number | INT | — | Reference to the currency used in the transaction. |
| `CPTY_ACCT` | Counterparty Account | VARCHAR(40) | GR63311970423580, GR31424496070374, GR31137823725001 | The account number of the counterparty involved in the transaction. |
| `AMT` | Transaction Amount | DECIMAL(18,2) | — | The amount of money involved in the transaction. |
| `AMT_BAS_CURR` | Amount in Base Currency | DECIMAL(18,2) | — | The amount of the transaction converted to the base currency. |
| `FEE_AMT` | Fee Amount | DECIMAL(12,2) | — | Any fees associated with the transaction. |
| `FX_RT` | Foreign Exchange Rate | DECIMAL(14,6) | — | The exchange rate applied if the transaction involves currency conversion. |
| `BAL_AFT` | Balance After Transaction | DECIMAL(18,2) | — | The account balance after the transaction has been processed. |
| `TRX_TS` | Transaction Timestamp | DATETIME | — | The date and time when the transaction occurred. |

## Table: `T_ACBAL`

**Business Entity:** Account Balance

The T_ACBAL table stores records of account balances at specific dates, tracking changes over time.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `BAL_NO` | Balance Number | BIGINT | 1, 2, 3 | A unique identifier for each balance record. |
| `DT_NO` | Date Number | INT | — | Reference to the calendar date of the balance record. |
| `ACCT_NO` | Account Number | INT | — | Reference to the account associated with the balance record. |
| `CUST_NO` | Customer Number | INT | — | Reference to the customer associated with the balance record. |
| `PROD_NO` | Product Number | INT | — | Reference to the product associated with the account balance. |
| `BRNCH_NO` | Branch Number | INT | — | Reference to the branch associated with the balance record. |
| `CURR_NO` | Currency Number | INT | — | Reference to the currency of the balance record. |
| `OPN_BAL` | Opening Balance | DECIMAL(18,2) | — | The balance of the account at the beginning of the period. |
| `CLS_BAL` | Closing Balance | DECIMAL(18,2) | — | The balance of the account at the end of the period. |
| `AVG_BAL` | Average Balance | DECIMAL(18,2) | — | The average balance of the account over the period. |
| `MIN_BAL` | Minimum Balance | DECIMAL(18,2) | — | The minimum balance recorded during the period. |
| `MAX_BAL` | Maximum Balance | DECIMAL(18,2) | — | The maximum balance recorded during the period. |
| `TOT_CR` | Total Credits | DECIMAL(18,2) | — | The total amount of credits to the account during the period. |
| `TOT_DR` | Total Debits | DECIMAL(18,2) | — | The total amount of debits from the account during the period. |
| `TRX_CNT` | Transaction Count | INT | 7, 18, 31 | The total number of transactions recorded for the account during the period. |
| `INT_ACCR` | Interest Accrued | DECIMAL(18,2) | — | The amount of interest accrued on the account during the period. |
| `CLS_BAL_BAS` | Closing Balance in Base Currency | DECIMAL(18,2) | — | The closing balance of the account expressed in base currency. |

## Table: `T_CUACR`

**Business Entity:** Customer-Account Relationship

The T_CUACR table stores relationships between customers and accounts, including ownership percentages and relationship types.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `REL_NO` | Relationship Number | BIGINT | 1, 3, 4 | A unique identifier for each customer-account relationship. |
| `CUST_NO` | Customer Number | INT | — | Reference to the customer in the relationship. |
| `ACCT_NO` | Account Number | INT | — | Reference to the account in the relationship. |
| `REL_TP_NO` | Relationship Type Number | INT | — | Reference to the type of relationship (e.g., primary, joint). |
| `STRT_DT_NO` | Start Date Number | INT | — | Reference to the calendar date when the relationship started. |
| `END_DT_NO` | End Date Number | INT | — | Reference to the calendar date when the relationship ended, if applicable. |
| `OWN_PCT` | Ownership Percentage | DECIMAL(5,2) | — | The percentage of ownership the customer has in the account. |
| `PRIM_FL` | Primary Flag | TINYINT(1) | 1, 0 | A flag indicating whether this is the primary relationship (1 = True, 0 = False). |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | A flag indicating whether the relationship is currently active (1 = True). |

## Table: `T_CINTR`

**Business Entity:** Customer Interaction

Records customer interactions, capturing details about each interaction, including the type, subject, outcome, and duration.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `INTR_NO` | Interaction Number | BIGINT | 429, 618, 742 | Unique identifier for each interaction. |
| `INTR_ID` | Interaction ID | VARCHAR(40) | INT0000001, INT0000002, INT0000003 | A unique code representing the interaction. |
| `DT_NO` | Date Number | INT | — | References the date of the interaction from the calendar table. |
| `CUST_NO` | Customer Number | INT | — | References the customer involved in the interaction. |
| `EMP_NO` | Employee Number | INT | — | References the employee handling the interaction. |
| `CHNL_NO` | Channel Number | INT | — | References the channel through which the interaction occurred. |
| `BRNCH_NO` | Branch Number | INT | — | References the branch where the interaction took place. |
| `CMPGN_NO` | Campaign Number | INT | — | References the campaign related to the interaction, if applicable. |
| `INTR_TP` | Interaction Type | VARCHAR(40) | General Feedback, Account Update, Inquiry | The type of interaction, indicating its nature. |
| `INTR_SUBJ` | Interaction Subject | VARCHAR(150) | Αναφορά ύποπτης συναλλαγής, Ερώτημα για επιτόκια, Αίτημα νέας κάρτας | A brief description of the subject of the interaction. |
| `INTR_OUTC` | Interaction Outcome | VARCHAR(80) | Pending, Closed - No Action, Resolved | The outcome of the interaction, such as whether it was resolved or is still pending. |
| `DUR_MNS` | Duration in Minutes | DECIMAL(8,2) | — | The duration of the interaction measured in minutes. |
| `SAT_SCR` | Satisfaction Score | SMALLINT | 4, 5, 9 | A score representing customer satisfaction from the interaction, typically on a scale of 1 to 10. |
| `RSLV_FL` | Resolution Flag | TINYINT(1) | 1, 0 | A flag indicating whether the interaction has been resolved (1) or not (0). |
| `INTR_TS` | Interaction Timestamp | DATETIME | — | The exact date and time when the interaction took place. |

## Table: `T_CMRSP`

**Business Entity:** Customer Response

Records responses from customers regarding campaigns, capturing various metrics related to their engagement.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `RESP_NO` | Response Number | BIGINT | 733, 1097, 1691 | Unique identifier for each customer response. |
| `DT_NO` | Date Number | INT | — | References the date of the response from the calendar table. |
| `CUST_NO` | Customer Number | INT | — | References the customer who made the response. |
| `CMPGN_NO` | Campaign Number | INT | — | References the campaign related to the customer's response. |
| `CHNL_NO` | Channel Number | INT | — | References the channel through which the response was made. |
| `PROD_NO` | Product Number | INT | — | References the product related to the response, if applicable. |
| `RESP_TP` | Response Type | VARCHAR(40) | Clicked, Sent, Opened | The type of response made by the customer, indicating their engagement level. |
| `RESP` | Response Value | SMALLINT | 1, 0 | A value indicating whether the response was positive or negative. |
| `CONV` | Conversion Value | SMALLINT | 0, 1 | A value indicating if the response led to a conversion, such as a sale or sign-up. |
| `REV_GEN` | Revenue Generated | DECIMAL(18,2) | — | The revenue generated as a result of the customer response. |
| `CST` | Cost | DECIMAL(18,2) | — | The cost associated with the campaign for this response. |

## Table: `T_LNPMT`

**Business Entity:** Loan Payment

Records loan payments made by customers, capturing details about each payment and its components.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `LN_PMT_NO` | Loan Payment Number | BIGINT | 5, 38, 40 | Unique identifier for each loan payment record. |
| `DT_NO` | Date Number | INT | — | References the date of the loan payment from the calendar table. |
| `ACCT_NO` | Account Number | INT | — | References the account associated with the loan payment. |
| `CUST_NO` | Customer Number | INT | — | References the customer making the loan payment. |
| `PROD_NO` | Product Number | INT | — | References the product related to the loan payment, if applicable. |
| `CURR_NO` | Currency Number | INT | — | References the currency used for the loan payment. |
| `PMT_NUM` | Payment Number | INT | 1, 2, 3 | The sequence number of the payment in the context of the loan. |
| `PMT_AMT` | Payment Amount | DECIMAL(18,2) | — | The amount of the loan payment made by the customer. |
| `PRNC_AMT` | Principal Amount | DECIMAL(18,2) | — | The portion of the payment that goes towards the principal balance of the loan. |
| `INT_AMT` | Interest Amount | DECIMAL(18,2) | — | The portion of the payment that goes towards interest on the loan. |
| `OUTST_BAL` | Outstanding Balance | DECIMAL(18,2) | — | The remaining balance on the loan after this payment is applied. |
| `LT_FL` | Late Flag | TINYINT(1) | 0, 1 | A flag indicating whether the payment is late (1) or on time (0). |
| `DYS_LT` | Days Late | INT | 0, 17, 12 | The number of days the payment is late, if applicable. |

## Table: `M_ACCT`

**Business Entity:** Account

Stores account information, including account details, associated products, and status information.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `ACCT_NO` | Account Number | INT | 1, 15, 36 | Unique identifier for each account. |
| `ACCT_ID` | Account ID | VARCHAR(30) | ACC0000001, ACC0000002, ACC0000003 | A unique code representing the account. |
| `ACCT_NUM` | Account Number (Formatted) | VARCHAR(40) | GR894044264842936751, GR482878447161081219, GR677335295693789711 | The formatted account number for identification. |
| `IBAN` | International Bank Account Number | VARCHAR(34) | GR2636173050973545565, GR3497466814309063552, GR1836133584464021701 | The international standard for identifying bank accounts. |
| `ACCT_NM` | Account Name | VARCHAR(120) | — | The name associated with the account. ⚠️ *needs feedback* |
| `PROD_NO` | Product Number | INT | — | References the product associated with the account. |
| `BRNCH_NO` | Branch Number | INT | — | References the branch where the account is held. |
| `CURR_NO` | Currency Number | INT | — | References the currency used for the account. |
| `STAT_NO` | Status Number | INT | — | References the current status of the account. |
| `ACCT_OPN_DT` | Account Open Date | DATE | — | The date when the account was opened. |
| `ACCT_CLS_DT` | Account Close Date | DATE | — | The date when the account was closed, if applicable. |
| `INT_RT` | Interest Rate | DECIMAL(7,4) | — | The interest rate applied to the account. |
| `CRD_LMT` | Credit Limit | DECIMAL(18,2) | — | The credit limit associated with the account, if applicable. |
| `OVD_LMT` | Overdraft Limit | DECIMAL(18,2) | — | The limit for overdraft on the account, if applicable. |
| `JNT_ACCT_FL` | Joint Account Flag | TINYINT(1) | 0, 1 | A flag indicating whether the account is a joint account (1) or not (0). |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | The date from which this version of the account record became active. |
| `SCD_END_DT` | SCD End Date | DATE | — | The date on which this version of the account record expired (NULL = still current). |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Boolean flag indicating if this is the current active version of the account record. |
| `SCD_VER` | SCD Version | INT | 1 | Integer version counter, incremented each time the account record changes. |

## Table: `M_BRNCH`

**Business Entity:** Branch

Stores information about the branches of the organization, including their geographical location and operational details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `BRNCH_NO` | Branch Number | INT | 29, 33, 60 | Unique identifier for each branch. |
| `BRNCH_ID` | Branch ID | VARCHAR(30) | BR0001, BR0002, BR0003 | Identifier assigned to each branch for reference. |
| `BRNCH_CD` | Branch Code | VARCHAR(30) | B-2001, B-2002, B-2003 | Code representing the branch. |
| `BRNCH_NM` | Branch Name | VARCHAR(100) | Κατάστημα Αθήνα 1, Κατάστημα Ηράκλειο 2, Κατάστημα Θεσσαλονίκη 3 | Full name of the branch. |
| `BRNCH_TP` | Branch Type | VARCHAR(30) | Digital, Sub, Main | Type of branch, indicating its function or format. |
| `GEO_NO` | Geographical Number | INT | — | Foreign key reference to the geographical information of the branch. |
| `TEL` | Telephone Number | VARCHAR(30) | +302862584202, 2420442299, 2107244014 | Contact telephone number for the branch. |
| `OPN_DT` | Opening Date | DATE | — | Date when the branch was opened. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicates whether the branch is currently active (1) or not (0). |

## Table: `M_CHNL`

**Business Entity:** Channel

Stores information about various channels through which services are provided.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CHNL_NO` | Channel Number | INT | 1, 2, 3 | Unique identifier for each channel. |
| `CHNL_CD` | Channel Code | VARCHAR(20) | BR, ATM, MOBILE | Code representing the channel. |
| `CHNL_NM` | Channel Name | VARCHAR(50) | Κατάστημα, ATM, Mobile App | Full name of the channel. |
| `CHNL_CAT` | Channel Category | VARCHAR(30) | Physical, Digital, Assisted | Category indicating the type of channel. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicates whether the channel is currently active (1) or not (0). |

## Table: `M_CURR`

**Business Entity:** Currency

Stores information about different currencies used for transactions.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CURR_NO` | Currency Number | INT | 1, 2, 3 | Unique identifier for each currency. |
| `CURR_CD` | Currency Code | CHAR(3) | EUR, USD, GBP | Code representing the currency (e.g., EUR for Euro). |
| `CURR_NM` | Currency Name | VARCHAR(50) | Ευρώ, Δολάριο ΗΠΑ, Λίρα Αγγλίας | Full name of the currency. |
| `CURR_SYM` | Currency Symbol | VARCHAR(5) | €, $, £ | Symbol used to represent the currency. |
| `BAS_CURR_FL` | Base Currency Flag | TINYINT(1) | 1, 0 | Indicates if this currency is the base currency (1) or not (0). |

## Table: `M_CUST`

**Business Entity:** Customer

Stores detailed information about customers including personal and contact details.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CUST_NO` | Customer Number | INT | 5875, 5267, 7597 | Unique identifier for each customer. |
| `CUST_ID` | Customer ID | VARCHAR(30) | CUST000001, CUST000002, CUST000003 | Identifier assigned to the customer for reference. |
| `CUST_TP` | Customer Type | VARCHAR(20) | Individual, Corporate | Type of customer, indicating whether they are an individual or a corporate entity. |
| `FRST_NM` | First Name | VARCHAR(60) | Ευαγγελία, Βάγια, Τριαντάφυλλος | First name of the customer. |
| `LST_NM` | Last Name | VARCHAR(60) | Ευταξιάς, Ντότης, Πετσιά | Last name of the customer. |
| `FULL_NM` | Full Name | VARCHAR(120) | Ευαγγελία Ευταξιάς, Βάγια Ντότης, Τριαντάφυλλος Πετσιά | Full name of the customer, combining first and last names. |
| `CMPNY_NM` | Company Name | VARCHAR(150) | Παπατρέχας-Νικολάου, Ξηροδήμα, Μπαλλή και Μακαριάδης, Κουτσουλής-Φωτογλίδης | Name of the company if the customer is a corporate entity. |
| `DT_BRTH` | Date of Birth | DATE | — | Date of birth of the customer. |
| `GNDR` | Gender | VARCHAR(10) | F, M | Gender of the customer. |
| `MRTL_STAT` | Marital Status | VARCHAR(20) | Married, Single, Widowed | Marital status of the customer. |
| `TAX_ID` | Tax ID | VARCHAR(20) | 537296784, 234228320, 126729712 | Tax identification number of the customer. |
| `NATL_ID` | National ID | VARCHAR(20) | 801543651, 731689620, 635496173 | National identification number of the customer. |
| `EML` | Email | VARCHAR(120) | agathi.charisiadis@example.com, zfountzoulas@example.com, platon94@example.org | Email address of the customer. |
| `TEL` | Telephone Number | VARCHAR(30) | 2040352731, (+30) 2819 474473, 2922061611 | Contact telephone number of the customer. |
| `MOB` | Mobile Number | VARCHAR(30) | (+30) 6988 619045, 2660 357209, 6937 692 390 | Mobile contact number of the customer. |
| `OCC` | Occupation | VARCHAR(80) | Δικηγόρος, Ιατρός, Συνταξιούχος | Occupation of the customer. |
| `INC_BRKT` | Income Bracket | VARCHAR(30) | <15K, 30K-50K, 50K-100K | Income bracket of the customer. |
| `EDU_LVL` | Education Level | VARCHAR(40) | Διδακτορικό, Πτυχίο ΑΕΙ/ΤΕΙ, Δημοτικό | Highest education level attained by the customer. |
| `NAT` | Nationality | VARCHAR(50) | Ελληνική | Nationality of the customer. |
| `SEG_NO` | Segment Number | INT | — | Foreign key reference to the customer segment. |
| `GEO_NO` | Geographical Number | INT | — | Foreign key reference to the geographical information of the customer. |
| `RSK_PRF` | Risk Profile | VARCHAR(20) | Low, High, Medium | Risk profile classification of the customer. |
| `KYC_STAT` | KYC Status | VARCHAR(20) | Verified, Expired, Pending | Know Your Customer status of the customer. |
| `ONB_DT` | Onboarding Date | DATE | — | Date when the customer was onboarded. |
| `PREF_CHNL` | Preferred Channel | VARCHAR(30) | WEB, CALL, RM | Customer's preferred channel for interaction. |
| `PREF_LANG` | Preferred Language | VARCHAR(20) | el | Preferred language of the customer. |
| `MKT_CNST` | Marketing Consent | TINYINT(1) | 0, 1 | Indicates if the customer has consented to marketing (1) or not (0). |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicates whether the customer is currently active (1) or not (0). |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | Date from which the current version of the customer record is effective. |
| `SCD_END_DT` | SCD End Date | DATE | — | Date on which the current version of the customer record ends (9999-12-31 indicates it is still current). |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Indicates if this is the current version of the customer record (1 = current). |
| `SCD_VER` | SCD Version | INT | 1 | Version number for the customer record in the Slowly Changing Dimension context. |

## Table: `M_TRXTP`

**Business Entity:** Transaction Type

This table stores information about different types of transactions that can occur in the system, including deposits, withdrawals, and transfers.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `TRX_TP_NO` | Transaction Type Number | INT | 1, 2, 3 | Unique identifier for each transaction type. |
| `TRX_TP_CD` | Transaction Type Code | VARCHAR(20) | DEP, WD, TRF_IN | Code representing the type of transaction (e.g., deposit, withdrawal, incoming transfer). |
| `TRX_TP_NM` | Transaction Type Name | VARCHAR(50) | Κατάθεση Μετρητών, Ανάληψη Μετρητών, Εισερχόμενο Έμβασμα | Name of the transaction type in the local language. |
| `TRX_CAT` | Transaction Category | VARCHAR(10) | Credit, Debit | Category of the transaction, indicating whether it is a credit or debit operation. |
| `DSCR` | Description | VARCHAR(255) | Κατάθεση μετρητών σε λογαριασμό, Ανάληψη μετρητών από λογαριασμό, Μεταφορά από άλλο λογαριασμό | Description of the transaction type and its purpose. |

## Table: `M_PROD`

**Business Entity:** Product

This table contains information about various financial products offered by the institution, including accounts and loans.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `PROD_NO` | Product Number | INT | 1, 2, 3 | Unique identifier for each product. |
| `PROD_ID` | Product ID | VARCHAR(30) | PRD0001, PRD0002, PRD0003 | The internal identifier for the product. |
| `PROD_CD` | Product Code | VARCHAR(30) | P-1001, P-1002, P-1003 | Code used to reference the product in transactions. |
| `PROD_NM` | Product Name | VARCHAR(100) | Λογαριασμός Ταμιευτηρίου, Λογαριασμός Όψεως, Προθεσμιακή Κατάθεση 3 μηνών | The name of the financial product. |
| `PROD_CAT` | Product Category | VARCHAR(50) | Deposit, Loan, Card | Category to which the product belongs, such as deposit accounts or loans. |
| `PROD_SUBCAT` | Product Subcategory | VARCHAR(50) | Savings, Current, Term Deposit | Subcategory of the product within its main category. |
| `PROD_TP` | Product Type | VARCHAR(50) | Savings Account, Current Account, Term Deposit | Type of the product offered, indicating its functionality. |
| `BAS_INT_RT` | Base Interest Rate | DECIMAL(7,4) | — | The base interest rate applicable to the product. |
| `MIN_BAL` | Minimum Balance | DECIMAL(18,2) | — | The minimum balance required to maintain the product without incurring fees. |
| `MTHLY_FEE` | Monthly Fee | DECIMAL(12,2) | — | Monthly fee charged for maintaining the product. |
| `ANNL_FEE` | Annual Fee | DECIMAL(12,2) | — | Annual fee charged for maintaining the product. |
| `LNCH_DT` | Launch Date | DATE | — | The date the product was launched. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1 | Indicates whether the product is currently active. |
| `DSCR` | Description | VARCHAR(255) | Τραπεζικό προϊόν κατηγορίας Deposit, Τραπεζικό προϊόν κατηγορίας Loan, Τραπεζικό προϊόν κατηγορίας Card | Description of the product and its features. |

## Table: `M_RELTP`

**Business Entity:** Relationship Type

This table defines the types of relationships that can exist between customers and accounts.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `REL_TP_NO` | Relationship Type Number | INT | 1, 2, 3 | Unique identifier for each relationship type. |
| `REL_TP_CD` | Relationship Type Code | VARCHAR(20) | PRIMARY, JOINT, AUTHORIZED | Code representing the relationship type, such as primary holder or joint holder. |
| `REL_TP_NM` | Relationship Type Name | VARCHAR(50) | Κύριος Δικαιούχος, Συνδικαιούχος, Εξουσιοδοτημένος | Name of the relationship type in the local language. |
| `DSCR` | Description | VARCHAR(255) | Ο βασικός κάτοχος του λογαριασμού, Συνδικαιούχος σε κοινό λογαριασμό, Έχει δικαίωμα κίνησης χωρίς να είναι κάτοχος | Description of the relationship type and its implications. |

## Table: `M_CMPGN`

**Business Entity:** Campaign

This table contains information about marketing campaigns aimed at customers, detailing their objectives and target segments.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `CMPGN_NO` | Campaign Number | INT | 2, 5, 6 | Unique identifier for each campaign. |
| `CMPGN_ID` | Campaign ID | VARCHAR(30) | CMP0001, CMP0002, CMP0003 | The internal identifier for the campaign. |
| `CMPGN_NM` | Campaign Name | VARCHAR(120) | Καμπάνια Απόκτηση νέων πελατών #1, Καμπάνια Προώθηση πιστωτικών καρτών #2, Καμπάνια Προώθηση στεγαστικών δανείων #3 | The name of the marketing campaign. |
| `CMPGN_TP` | Campaign Type | VARCHAR(40) | Email, Outbound Call, Direct Mail | Type of campaign, indicating the method used to reach customers. ⚠️ *needs feedback* |
| `CHNL_NO` | Channel Number | INT | — | Reference to the channel through which the campaign is executed. |
| `PROD_NO` | Product Number | INT | — | Reference to the product associated with the campaign. |
| `TRGT_SEG` | Target Segment | VARCHAR(50) | MASS_AFF, AFFLUENT, MASS | The customer segments targeted by the campaign. |
| `OBJ` | Objective | VARCHAR(120) | Διατήρηση πελατών υψηλής αξίας, Αύξηση καταθέσεων, Προώθηση στεγαστικών δανείων | The objectives of the campaign, detailing what it aims to achieve. |
| `BDGT` | Budget | DECIMAL(18,2) | — | The budget allocated for the campaign. |
| `STRT_DT` | Start Date | DATE | — | The date when the campaign starts. |
| `END_DT` | End Date | DATE | — | The date when the campaign ends. |
| `ACT_FL` | Active Flag | TINYINT(1) | 0, 1 | Indicates whether the campaign is currently active. |

## Table: `M_EMP`

**Business Entity:** Employee

This table stores information about employees, including their roles, contact information, and employment status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `EMP_NO` | Employee Number | INT | 119, 146, 150 | Unique identifier for each employee. |
| `EMP_ID` | Employee ID | VARCHAR(30) | EMP00001, EMP00002, EMP00003 | A unique ID assigned to each employee for identification purposes. |
| `FRST_NM` | First Name | VARCHAR(60) | Άννα, Λογοθέτης, Σωφρονία | Employee's first name. |
| `LST_NM` | Last Name | VARCHAR(60) | Καρανίκας, Σαουλίδης, Ψυχιάς | Employee's last name. |
| `FULL_NM` | Full Name | VARCHAR(120) | Άννα Καρανίκας, Λογοθέτης Σαουλίδης, Σωφρονία Ψυχιάς | Full name of the employee combining first and last name. |
| `JOB_TTL` | Job Title | VARCHAR(80) | Private Banker, Relationship Manager, Loan Officer | The title of the employee's job or position within the company. |
| `DEPT` | Department | VARCHAR(80) | Private Banking, Retail Banking, Credit | Department within the organization where the employee works. |
| `ROLE` | Role | VARCHAR(60) | Private Banker, Relationship Manager, Loan Officer | The specific role or function of the employee within their department. |
| `BRNCH_NO` | Branch Number | INT | — | Identifier for the branch where the employee works, linked to the branch table. |
| `MGR_EMP_NO` | Manager Employee Number | INT | — | Identifier for the employee's manager, linking to another employee record. |
| `EML` | Email | VARCHAR(120) | ipapaeuaggelou@example.org, rousianos.zampeta@example.com, zidianakis.polyvios@example.com | Email address of the employee for communication purposes. |
| `TEL` | Telephone | VARCHAR(30) | +30 6992 753481, 2550 025 717, 210 1445696 | Telephone number of the employee. |
| `HIRE_DT` | Hire Date | DATE | — | The date when the employee was hired. |
| `TERM_DT` | Termination Date | DATE | — | The date when the employee was terminated, if applicable; NULL if still employed. |
| `ACT_FL` | Active Flag | TINYINT(1) | 1, 0 | Flag indicating whether the employee is currently active (1) or inactive (0). |
| `SCD_EFF_DT` | SCD Effective Date | DATE | — | Effective date for the current version of the employee record in Slowly Changing Dimension (SCD) context. |
| `SCD_END_DT` | SCD End Date | DATE | — | End date for the current version of the employee record in Slowly Changing Dimension (SCD) context; NULL if still current. |
| `SCD_IS_CUR` | SCD Is Current | TINYINT(1) | 1 | Flag indicating whether this is the current version of the employee record in SCD context. |
| `SCD_VER` | SCD Version | INT | 1 | Version number for the employee record in Slowly Changing Dimension (SCD) context. |

## Table: `M_ACST`

**Business Entity:** Account Status

This table stores the status types of accounts, including descriptions and flags for active status.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `STAT_NO` | Status Number | INT | 1, 2, 3 | Unique identifier for each account status. |
| `STAT_CD` | Status Code | VARCHAR(20) | ACT, DORM, FROZEN | Code representing the status of the account. |
| `STAT_NM` | Status Name | VARCHAR(50) | Ενεργός, Αδρανής, Παγωμένος | Name of the account status in Greek. |
| `STAT_DSCR` | Status Description | VARCHAR(255) | Ο λογαριασμός λειτουργεί κανονικά, Καμία κίνηση πάνω από 12 μήνες, Δέσμευση λόγω νομικού/κανονιστικού ζητήματος | Description of the account status in Greek. |
| `ACT_STAT_FL` | Active Status Flag | TINYINT(1) | 1, 0 | Flag indicating whether the account status is active (1) or inactive (0). |

## Table: `M_GEO`

**Business Entity:** Geographical Information

This table stores geographical data including addresses, postal codes, and geographical coordinates.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `GEO_NO` | Geographical Number | INT | 1, 2, 3 | Unique identifier for each geographical entry. |
| `ADDR_LN1` | Address Line 1 | VARCHAR(150) | Λεωφόρος Λάμπου Μύλων 32, Πάρ. Κερκυραίων 838, Μεσοποταμιάς 2 | Primary address line for the geographical location. |
| `PST_CD` | Postal Code | VARCHAR(15) | 819 60, ΤΚ 379 40, 51161 | Postal code for the geographical location. |
| `CTY` | City | VARCHAR(80) | Ηράκλειο, Καβάλα, Πάτρα | City associated with the geographical location. |
| `RGN` | Region | VARCHAR(80) | Κρήτη, Ανατολική Μακεδονία και Θράκη, Δυτική Ελλάδα | Region associated with the geographical location. |
| `CTRY` | Country | VARCHAR(80) | Ελλάδα | Country associated with the geographical location. |
| `CTRY_CD` | Country Code | CHAR(2) | GR | ISO country code for the geographical location. |
| `CONT` | Continent | VARCHAR(30) | Europe | Continent where the geographical location is situated. |
| `LAT` | Latitude | DECIMAL(9,6) | — | Latitude coordinate for the geographical location. |
| `LON` | Longitude | DECIMAL(9,6) | — | Longitude coordinate for the geographical location. |

## Table: `M_CSEG`

**Business Entity:** Customer Segment

This table categorizes customers into different segments based on their characteristics and values.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `SEG_NO` | Segment Number | INT | 1, 2, 3 | Unique identifier for each customer segment. |
| `SEG_CD` | Segment Code | VARCHAR(20) | MASS, MASS_AFF, AFFLUENT | Code representing the customer segment. |
| `SEG_NM` | Segment Name | VARCHAR(50) | Mass Market, Mass Affluent, Affluent | Name of the customer segment in English. |
| `SEG_DSCR` | Segment Description | VARCHAR(255) | Γενικό πελατολόγιο, χωρίς ειδικές απαιτήσεις, Πελάτες με αυξημένη αποταμίευση, Πελάτες υψηλού εισοδήματος | Description of the customer segment in Greek. |
| `TIER_LVL` | Tier Level | SMALLINT | 1, 2, 3 | Tier level indicating the priority or ranking of the customer segment. |
| `MIN_REL_VAL` | Minimum Relationship Value | DECIMAL(18,2) | — | Minimum value for a customer to be classified in this segment. |
| `MAX_REL_VAL` | Maximum Relationship Value | DECIMAL(18,2) | — | Maximum value for a customer to be classified in this segment. |
