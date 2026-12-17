# Database Documentation

## Overview

The schema supports brand sentiment analysis by capturing detailed information about brands, platforms, topics, dates, languages, and social media posts. The use of dimension and fact tables follows a star schema design, facilitating comprehensive reporting and analysis of brand performance across various dimensions. The schema is designed to support brand sentiment analysis by capturing detailed information about brands, platforms, topics, dates, languages, and social media posts. The use of dimension and fact tables follows a star schema design, which is common in data warehousing for analytical purposes. The integration of sentiment analysis metrics within the fact tables allows for comprehensive reporting and analysis of brand performance across various dimensions.

## Table Relationships

| Source Table | Source Column | Target Table | Target Column | Relationship | Source |
|-------------|--------------|-------------|--------------|-------------|--------|
| `fact_post` | `brand_key` | `dim_brand` | `brand_key` | Social Media Post references Brand | 🔗 DB Foreign Key |
| `fact_post` | `platform_key` | `dim_platform` | `platform_key` | Social Media Post references Social Media Platform | 🔗 DB Foreign Key |
| `fact_post` | `date_key` | `dim_date` | `date_key` | Social Media Post references Date | 🔗 DB Foreign Key |
| `fact_post` | `language_key` | `dim_language` | `language_key` | Social Media Post references Language | 🔗 DB Foreign Key |
| `fact_post_aspect` | `post_key` | `fact_post` | `post_key` | Post Aspect references Social Media Post | 🔗 DB Foreign Key |
| `fact_post_aspect` | `topic_key` | `dim_topic` | `topic_key` | Post Aspect references Topic | 🔗 DB Foreign Key |
| `fact_post_aspect` | `brand_key` | `dim_brand` | `brand_key` | Post Aspect references Brand | 🔗 DB Foreign Key |
| `fact_post_aspect` | `date_key` | `dim_date` | `date_key` | Post Aspect references Date | 🔗 DB Foreign Key |
| `fact_sentiment_daily` | `brand_key` | `dim_brand` | `brand_key` | Daily Sentiment Summary references Brand | 🔗 DB Foreign Key |
| `fact_sentiment_daily` | `date_key` | `dim_date` | `date_key` | Daily Sentiment Summary references Date | 🔗 DB Foreign Key |
| `fact_sentiment_daily` | `topic_key` | `dim_topic` | `topic_key` | Daily Sentiment Summary references Topic | 🔗 DB Foreign Key |

## Table: `dim_brand`

**Business Entity:** Brand

Stores information about brands, including their names, handles, types, and other attributes related to their market presence.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `brand_handle` | Brand Handle | VARCHAR(100) | — | Social media handle of the brand. |
| `brand_key` | Brand Key | INT | — | Unique identifier for each brand. |
| `brand_name` | Brand Name | VARCHAR(100) | — | The name of the brand. |
| `brand_type` | Brand Type | ENUM('own', 'competitor', 'neutral') | — | Type of the brand, indicating if it's owned, a competitor, or neutral. |
| `country` | Country | VARCHAR(50) | — | Country where the brand is located. |
| `created_at` | Created At | TIMESTAMP | — | Timestamp when the brand record was created. |
| `industry` | Industry | VARCHAR(100) | — | Industry to which the brand belongs. |
| `is_active` | Is Active | TINYINT(1) | — | Indicates if the brand is currently active. |

## Table: `dim_platform`

**Business Entity:** Social Media Platform

Stores information about social media platforms used for brand sentiment analysis, including names and codes.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `base_url` | Base URL | VARCHAR(255) | https://twitter.com | Base URL for the social media platform. |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates if the platform is currently active. |
| `platform_code` | Platform Code | VARCHAR(20) | twitter | Unique code representing the social media platform. |
| `platform_key` | Platform Key | INT | — | Unique identifier for each social media platform. |
| `platform_name` | Platform Name | VARCHAR(50) | Twitter/X | The name of the social media platform. |

## Table: `dim_topic`

**Business Entity:** Topic

Stores information about topics related to brand sentiment, including names and categories of topics.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `description` | Description | TEXT | — | Description of the topic. |
| `is_active` | Is Active | TINYINT(1) | 1 | Indicates if the topic is currently active. |
| `topic_category` | Topic Category | VARCHAR(50) | product, service, brand | Category to which the topic belongs. |
| `topic_code` | Topic Code | VARCHAR(50) | availability, brand_image, customer_service | Unique code representing the topic. |
| `topic_key` | Topic Key | INT | — | Unique identifier for each topic. |
| `topic_name` | Topic Name | VARCHAR(100) | Pricing, Quality, Packaging | The name of the topic related to brand sentiment. |

## Table: `dim_date`

**Business Entity:** Date

Stores date-related information for analysis, including various attributes of the date.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `date_key` | Date Key | DATE | — | Unique identifier for each date. |
| `day_name` | Day Name | VARCHAR | — | The name of the day (e.g., Monday, Tuesday). |
| `day_of_week` | Day of Week | INT | 6, 0, 1 | The day of the week (0=Sunday, 1=Monday, etc.). |
| `is_weekend` | Is Weekend | TINYINT(1) | 1, 0 | Indicates if the date falls on a weekend. |
| `month` | Month | INT | 6, 7, 8 | The month of the date (1-12). |
| `month_name` | Month Name | VARCHAR | — | The name of the month (e.g., January, February). |
| `quarter` | Quarter | INT | 2, 3 | The quarter of the year (1-4). |
| `week` | Week | INT | — | The week number of the year. |
| `year` | Year | INT | 2026 | The year of the date. |

## Table: `dim_language`

**Business Entity:** Language

Stores information about languages used in posts, including their codes and names.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `language_code` | Language Code | VARCHAR(10) | el, en | Unique code representing the language. |
| `language_key` | Language Key | INT | 1, 2 | Unique identifier for each language. |
| `language_name` | Language Name | VARCHAR(50) | Greek, English | The name of the language. |

## Table: `fact_post`

**Business Entity:** Social Media Post

Stores individual social media posts, including their text, metrics, and associated brand and platform information.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `author_followers` | Author Followers | INT | — | Number of followers the author has. |
| `author_handle` | Author Handle | VARCHAR(100) | — | Social media handle of the author of the post. |
| `brand_key` | Brand Key | INT | — | References the brand associated with the post. |
| `confidence` | Confidence | DECIMAL(4,3) | — | Confidence level of the sentiment analysis. |
| `date_key` | Date Key | DATE | — | References the date when the post was made. |
| `external_post_id` | External Post ID | VARCHAR(100) | — | Unique identifier for the post from the external platform. |
| `impressions_count` | Impressions Count | INT | — | Number of times the post was displayed. |
| `is_mock` | Is Mock | TINYINT(1) | — | Indicates if the post is a mock or simulation. |
| `language_key` | Language Key | INT | — | References the language used in the post. |
| `likes_count` | Likes Count | INT | — | Number of likes the post received. |
| `llm_model` | LLM Model | VARCHAR(50) | — | Model used for processing the post. |
| `platform_key` | Platform Key | INT | — | References the platform where the post was made. |
| `post_key` | Post Key | BIGINT | — | Unique identifier for each social media post. |
| `post_text` | Post Text | TEXT | — | Content of the social media post. |
| `post_url` | Post URL | VARCHAR(500) | — | URL link to the social media post. |
| `posted_at` | Posted At | TIMESTAMP | — | Timestamp when the post was published. |
| `processed_at` | Processed At | TIMESTAMP | — | Timestamp when the post was processed for analysis. |
| `reach_score` | Reach Score | DECIMAL(10,2) | — | Score representing the potential reach of the post. |
| `replies_count` | Replies Count | INT | — | Number of replies to the post. |
| `retweets_count` | Retweets Count | INT | — | Number of retweets the post received. |
| `sentiment_overall` | Overall Sentiment | ENUM('positive', 'negative', 'neutral') | — | Overall sentiment of the post. |
| `sentiment_score` | Sentiment Score | DECIMAL(4,3) | — | Numerical score representing the sentiment of the post. |

## Table: `fact_post_aspect`

**Business Entity:** Post Aspect

Stores aspects of posts related to specific topics, including sentiment and evidence text.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `aspect_key` | Aspect Key | BIGINT | — | Unique identifier for each aspect of a post. |
| `aspect_term` | Aspect Term | VARCHAR(200) | — | Term referring to the specific aspect of the post. |
| `brand_key` | Brand Key | INT | — | References the brand associated with this aspect. |
| `confidence` | Confidence | DECIMAL(4,3) | — | Confidence level of the sentiment analysis for this aspect. |
| `date_key` | Date Key | DATE | — | References the date of the post associated with this aspect. |
| `evidence_text` | Evidence Text | VARCHAR(500) | — | Text providing evidence for the sentiment of this aspect. |
| `opinion_term` | Opinion Term | VARCHAR(200) | — | Term expressing the opinion regarding the aspect. |
| `post_key` | Post Key | BIGINT | — | References the post associated with this aspect. |
| `sentiment` | Sentiment | ENUM('positive', 'negative', 'neutral') | — | Sentiment regarding the specific aspect. |
| `sentiment_score` | Sentiment Score | DECIMAL(4,3) | — | Numerical score representing the sentiment of this aspect. |
| `topic_key` | Topic Key | INT | — | References the topic related to this aspect. |

## Table: `fact_sentiment_daily`

**Business Entity:** Daily Sentiment Summary

Stores daily summaries of sentiment for brands, capturing metrics related to brand performance.

### Columns

| Column | Business Name | Type | Sample Values | Description |
|--------|--------------|------|---------------|-------------|
| `avg_confidence` | Average Confidence | DECIMAL(4,3) | — | Average confidence level of sentiment analysis in the summary. |
| `avg_sentiment_score` | Average Sentiment Score | DECIMAL(4,3) | — | Average sentiment score of all posts in the summary. |
| `brand_key` | Brand Key | INT | — | References the brand associated with this sentiment summary. |
| `date_key` | Date Key | DATE | — | References the date of the sentiment summary. |
| `negative_count` | Negative Count | INT | — | Number of negative sentiments in the summary. |
| `negative_pct` | Negative Percentage | DECIMAL(5,2) | — | Percentage of negative sentiments in the summary. |
| `net_sentiment` | Net Sentiment | DECIMAL(6,2) | — | Net sentiment score calculated from positive and negative counts. |
| `neutral_count` | Neutral Count | INT | — | Number of neutral sentiments in the summary. |
| `neutral_pct` | Neutral Percentage | DECIMAL(5,2) | — | Percentage of neutral sentiments in the summary. |
| `positive_count` | Positive Count | INT | — | Number of positive sentiments in the summary. |
| `positive_pct` | Positive Percentage | DECIMAL(5,2) | — | Percentage of positive sentiments in the summary. |
| `post_count` | Post Count | INT | — | Number of posts included in this sentiment summary. |
| `summary_key` | Summary Key | INT | — | Unique identifier for each daily sentiment summary. |
| `topic_key` | Topic Key | INT | — | References the topic associated with this sentiment summary. |
| `total_reach` | Total Reach | BIGINT | — | Total reach of all posts included in this sentiment summary. |
