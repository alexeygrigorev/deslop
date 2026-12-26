Model: mira (Muse Wonder)
Genre: technical-docs
Topic: database indexing basics
Prompt: Write technical documentation about database indexing basics

# Database Indexing Basics

An index is a data structure that improves the speed of data retrieval operations on a database table, at the cost of additional storage space and slower writes. This document introduces the fundamental concepts you need to create effective indexes and to understand when they help and when they do not.

## How indexes work

Without an index, the database must perform a **full table scan**, examining every row to find the ones that match a query. Most relational databases implement indexes as **B-trees**, balanced tree structures that keep data sorted and allow the engine to locate rows in logarithmic time. Conceptually, an index works like the index of a book: instead of reading every page, you look up the term and jump directly to the relevant pages.

## Creating an index

In SQL, you create an index with the `CREATE INDEX` statement:

```sql
CREATE INDEX idx_users_email ON users (email);
```

This index accelerates queries that filter or join on the `email` column, such as:

```sql
SELECT * FROM users WHERE email = 'anna@example.com';
```

## Composite and unique indexes

A **composite index** covers multiple columns and is most effective when queries filter on those columns in the same order as the index definition. A **unique index** additionally enforces that no duplicate values exist in the indexed column or combination of columns.

## Trade-offs and guidelines

- Indexes speed up reads but slow down `INSERT`, `UPDATE`, and `DELETE` operations, because each index must be maintained.
- Index columns that appear frequently in `WHERE` clauses, join conditions, and `ORDER BY` clauses.
- Avoid indexing very small tables or columns with very few distinct values, where a full scan may be just as fast.
- Use `EXPLAIN` to verify that your queries actually use the indexes you created.
