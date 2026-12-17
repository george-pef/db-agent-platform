-- social_db schema DDL
-- Social Media Intelligence Database for Brand Sentiment Analysis

CREATE TABLE dim_brand (
    brand_key INT AUTO_INCREMENT PRIMARY KEY,
    brand_name VARCHAR(100) NOT NULL,
    brand_handle VARCHAR(100),
    brand_type ENUM('own','competitor','neutral') NOT NULL,
    industry VARCHAR(100),
    country VARCHAR(50),
    is_active TINYINT(1) DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dim_platform (
    platform_key INT AUTO_INCREMENT PRIMARY KEY,
    platform_name VARCHAR(50) NOT NULL,
    platform_code VARCHAR(20) NOT NULL UNIQUE,
    base_url VARCHAR(255),
    is_active TINYINT(1) DEFAULT 1
);

CREATE TABLE dim_topic (
    topic_key INT AUTO_INCREMENT PRIMARY KEY,
    topic_name VARCHAR(100) NOT NULL,
    topic_code VARCHAR(50) NOT NULL UNIQUE,
    topic_category VARCHAR(50),
    description TEXT,
    is_active TINYINT(1) DEFAULT 1
);

CREATE TABLE dim_date (
    date_key DATE PRIMARY KEY,
    year INT,
    month INT,
    day_of_week INT,
    quarter INT,
    is_weekend TINYINT(1)
);

CREATE TABLE dim_language (
    language_key INT AUTO_INCREMENT PRIMARY KEY,
    language_code VARCHAR(10) NOT NULL UNIQUE,
    language_name VARCHAR(50)
);

CREATE TABLE fact_post (
    post_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    brand_key INT NOT NULL,
    platform_key INT NOT NULL,
    date_key DATE NOT NULL,
    language_key INT NOT NULL,
    external_post_id VARCHAR(100) UNIQUE,
    author_handle VARCHAR(100),
    author_followers INT,
    post_text TEXT NOT NULL,
    post_url VARCHAR(500),
    posted_at TIMESTAMP,
    likes_count INT DEFAULT 0,
    retweets_count INT DEFAULT 0,
    replies_count INT DEFAULT 0,
    impressions_count INT DEFAULT 0,
    reach_score DECIMAL(10,2),
    sentiment_overall ENUM('positive','negative','neutral') NOT NULL,
    sentiment_score DECIMAL(4,3),
    confidence DECIMAL(4,3),
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    llm_model VARCHAR(50),
    is_mock TINYINT(1) DEFAULT 0,
    FOREIGN KEY (brand_key) REFERENCES dim_brand(brand_key),
    FOREIGN KEY (platform_key) REFERENCES dim_platform(platform_key),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (language_key) REFERENCES dim_language(language_key)
);

CREATE TABLE fact_post_aspect (
    aspect_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    post_key BIGINT NOT NULL,
    topic_key INT NOT NULL,
    brand_key INT NOT NULL,
    date_key DATE NOT NULL,
    sentiment ENUM('positive','negative','neutral') NOT NULL,
    sentiment_score DECIMAL(4,3),
    confidence DECIMAL(4,3),
    evidence_text VARCHAR(500),
    aspect_term VARCHAR(200),
    opinion_term VARCHAR(200),
    FOREIGN KEY (post_key) REFERENCES fact_post(post_key),
    FOREIGN KEY (topic_key) REFERENCES dim_topic(topic_key),
    FOREIGN KEY (brand_key) REFERENCES dim_brand(brand_key),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
);

CREATE TABLE fact_sentiment_daily (
    summary_key INT AUTO_INCREMENT PRIMARY KEY,
    brand_key INT NOT NULL,
    date_key DATE NOT NULL,
    topic_key INT,
    post_count INT DEFAULT 0,
    total_reach BIGINT DEFAULT 0,
    positive_count INT DEFAULT 0,
    negative_count INT DEFAULT 0,
    neutral_count INT DEFAULT 0,
    positive_pct DECIMAL(5,2),
    negative_pct DECIMAL(5,2),
    neutral_pct DECIMAL(5,2),
    avg_sentiment_score DECIMAL(4,3),
    avg_confidence DECIMAL(4,3),
    net_sentiment DECIMAL(6,2),
    FOREIGN KEY (brand_key) REFERENCES dim_brand(brand_key),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (topic_key) REFERENCES dim_topic(topic_key)
);