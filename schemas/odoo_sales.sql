CREATE TABLE table_1 (
    col_1 INT PRIMARY KEY,
    col_2 VARCHAR(255),
    col_3 VARCHAR(64),
    col_4 VARCHAR(255),
    col_5 VARCHAR(255),
    col_6 VARCHAR(50),
    col_7 VARCHAR(50),
    col_8 VARCHAR(255),
    col_9 VARCHAR(100),
    col_10 VARCHAR(20),
    col_11 INT,
    col_12 VARCHAR(32),
    col_13 VARCHAR(10),
    col_14 DECIMAL(12, 2),
    col_15 BOOLEAN,
    col_16 BOOLEAN,
    col_17 INT,
    col_18 INT,
    col_19 TIMESTAMP,
    col_20 TIMESTAMP
);


CREATE TABLE table_2 (
    col_1 INT PRIMARY KEY,
    col_2 VARCHAR(64),
    col_3 VARCHAR(64),
    col_4 VARCHAR(32),
    col_5 TIMESTAMP,
    col_6 DATE,
    col_7 INT,
    col_8 INT,
    col_9 DECIMAL(12, 2),
    col_10 DECIMAL(12, 2),
    col_11 DECIMAL(12, 2),
    col_12 INT,
    col_13 VARCHAR(32),
    col_14 VARCHAR(32),
    col_15 TEXT,
    col_16 TIMESTAMP,
    FOREIGN KEY (col_7) REFERENCES table_1(col_1)
);

