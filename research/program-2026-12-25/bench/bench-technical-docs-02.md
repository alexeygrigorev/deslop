Genre: technical-docs
Topic: SQL JOIN types
Prompt: Write technical documentation explaining the different types of SQL JOIN.

A JOIN clause in SQL is used to combine rows from two or more tables based on a related column between them. Joins are fundamental to relational databases, where data is intentionally distributed across multiple tables to reduce redundancy.

The INNER JOIN returns only the rows that have matching values in both tables. It is the most commonly used type of join and is the default in most database systems. For example, joining a customers table with an orders table on the customer ID returns only customers who have placed at least one order.

The LEFT JOIN returns all rows from the left table and the matching rows from the right table. When no match exists, the result contains NULL values for the columns of the right table. This is useful when you need a complete list from the primary table regardless of whether related records exist.

The RIGHT JOIN works in the opposite direction, returning all rows from the right table. The FULL OUTER JOIN combines both behaviors and returns all rows from both tables, filling in NULLs where matches are missing.

Choosing the correct join type is essential for accurate query results. Understanding how each join handles unmatched rows helps developers avoid subtle bugs and ensures that reports and applications reflect the data correctly.
