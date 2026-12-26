Model: gemini-4-hydrogen-medium
Genre: blog-howto
Topic: how to write a clean data dictionary for a shared company analytics warehouse
Prompt: Write a short how-to blog post about how to write a clean data dictionary for a shared company analytics warehouse

# How to Write a Data Dictionary People Actually Read

Every growing company hits the same analytics wall: three different dashboards show three different numbers for "active users," and nobody knows whether `order_total_cents` includes tax or shipping.

A **data dictionary** fixes this—unless it turns into a 400-tab spreadsheet nobody updates after week one. Here is how to build a lean, useful data dictionary that teams actually trust.

## 1. Start With Your Top 15 Core Tables
Don't document every staging table and log archive on day one. Focus on the gold-layer tables that power executive dashboards and finance reports (`users`, `orders`, `subscriptions`, `events`).

## 2. Store Definitions Right Next to the Code
If your dictionary lives in a forgotten wiki page, it will rot. Put descriptions directly in your transformation layer (such as dbt `schema.yml` files) or SQL `COMMENT ON COLUMN` statements so engineers update the docs in the same pull request as the schema change.

## 3. Document Business Logic, Not Just Data Types
Saying `status (VARCHAR)` tells a reader nothing. A great column entry answers three questions:
- **Plain-English meaning:** What does one row represent?
- **Edge cases & units:** Is `amount` in cents or dollars? Does `canceled_at` mean when the user clicked cancel or when the billing period ended?
- **Owner:** Which team or Slack channel owns this table when something looks off?

## 4. Review Monthly on New Metrics
Make "data dictionary updated" a lightweight checkbox on any PR that adds a new KPI column. Ten minutes of maintenance per sprint saves hours of Slack detective work later.
