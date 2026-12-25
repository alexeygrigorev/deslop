Genre: technical-docs
Topic: Database indexing
Prompt: Write technical documentation explaining how database indexing works.

A database index is a data structure that improves the speed of data retrieval operations on a table at the cost of additional storage space and slower write operations. Without an index, the database must scan every row in a table to find the rows that match a query, a process known as a full table scan. As tables grow, this approach becomes increasingly slow.

Most indexes are implemented using a B-tree structure, which keeps data sorted and allows the database to locate rows using a small number of comparisons. When a query filters on an indexed column, the database traverses the tree to find the matching entries and then fetches the corresponding rows directly, often reducing query times from seconds to milliseconds.

Indexes are not free, however. Each index must be updated whenever rows are inserted, updated, or deleted, which adds overhead to write operations. Creating too many indexes, or indexing columns that are rarely used in queries, can therefore hurt overall performance rather than improve it.

As a best practice, you should index columns that appear frequently in WHERE clauses, JOIN conditions, and ORDER BY statements. Regularly reviewing query performance and removing unused indexes helps maintain a healthy balance between fast reads and efficient writes.
