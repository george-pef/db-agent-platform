-- BIRD mini-dev database 'financial' (database BIRD), cut from the MySQL dump.

CREATE TABLE `account` (
  `account_id` int NOT NULL DEFAULT '0',
  `district_id` int NOT NULL DEFAULT '0',
  `frequency` text NOT NULL,
  `date` date NOT NULL,
  PRIMARY KEY (`account_id`),
  KEY `district_id` (`district_id`),
  CONSTRAINT `account_ibfk_1` FOREIGN KEY (`district_id`) REFERENCES `district` (`district_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `card` (
  `card_id` int NOT NULL DEFAULT '0',
  `disp_id` int NOT NULL,
  `type` text NOT NULL,
  `issued` date NOT NULL,
  PRIMARY KEY (`card_id`),
  KEY `disp_id` (`disp_id`),
  CONSTRAINT `card_ibfk_1` FOREIGN KEY (`disp_id`) REFERENCES `disp` (`disp_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `client` (
  `client_id` int NOT NULL,
  `gender` text NOT NULL,
  `birth_date` date NOT NULL,
  `district_id` int NOT NULL,
  PRIMARY KEY (`client_id`),
  KEY `district_id` (`district_id`),
  CONSTRAINT `client_ibfk_1` FOREIGN KEY (`district_id`) REFERENCES `district` (`district_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `disp` (
  `disp_id` int NOT NULL,
  `client_id` int NOT NULL,
  `account_id` int NOT NULL,
  `type` text NOT NULL,
  PRIMARY KEY (`disp_id`),
  KEY `account_id` (`account_id`),
  KEY `client_id` (`client_id`),
  CONSTRAINT `disp_ibfk_1` FOREIGN KEY (`account_id`) REFERENCES `account` (`account_id`),
  CONSTRAINT `disp_ibfk_2` FOREIGN KEY (`client_id`) REFERENCES `client` (`client_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `district` (
  `district_id` int NOT NULL DEFAULT '0',
  `A2` text NOT NULL,
  `A3` text NOT NULL,
  `A4` text NOT NULL,
  `A5` text NOT NULL,
  `A6` text NOT NULL,
  `A7` text NOT NULL,
  `A8` int NOT NULL,
  `A9` int NOT NULL,
  `A10` double NOT NULL,
  `A11` int NOT NULL,
  `A12` double DEFAULT NULL,
  `A13` double NOT NULL,
  `A14` int NOT NULL,
  `A15` int DEFAULT NULL,
  `A16` int NOT NULL,
  PRIMARY KEY (`district_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `loan` (
  `loan_id` int NOT NULL DEFAULT '0',
  `account_id` int NOT NULL,
  `date` date NOT NULL,
  `amount` int NOT NULL,
  `duration` int NOT NULL,
  `payments` double NOT NULL,
  `status` text NOT NULL,
  PRIMARY KEY (`loan_id`),
  KEY `account_id` (`account_id`),
  CONSTRAINT `loan_ibfk_1` FOREIGN KEY (`account_id`) REFERENCES `account` (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `order` (
  `order_id` int NOT NULL DEFAULT '0',
  `account_id` int NOT NULL,
  `bank_to` text NOT NULL,
  `account_to` int NOT NULL,
  `amount` double NOT NULL,
  `k_symbol` text NOT NULL,
  PRIMARY KEY (`order_id`),
  KEY `account_id` (`account_id`),
  CONSTRAINT `order_ibfk_1` FOREIGN KEY (`account_id`) REFERENCES `account` (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `trans` (
  `trans_id` int NOT NULL DEFAULT '0',
  `account_id` int NOT NULL DEFAULT '0',
  `date` date NOT NULL,
  `type` text NOT NULL,
  `operation` text,
  `amount` int NOT NULL,
  `balance` int NOT NULL,
  `k_symbol` text,
  `bank` text,
  `account` int DEFAULT NULL,
  PRIMARY KEY (`trans_id`),
  KEY `account_id` (`account_id`),
  CONSTRAINT `trans_ibfk_1` FOREIGN KEY (`account_id`) REFERENCES `account` (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
