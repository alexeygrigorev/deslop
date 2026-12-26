Model: gpt-6-luna
Genre: technical-docs
Topic: database connection pool sizing
Prompt: Write a technical documentation section about database connection pool sizing

A connection pool limits how many database connections an application process can hold at once. Set the pool size with the database’s connection budget in mind. The total possible connections include every application replica, background worker, migration process and administrative client, not just one server.

Start with a conservative pool and measure wait time, active connections and database load under representative traffic. Increasing the pool can reduce application-side waiting, but it can also overload the database with concurrent queries. If requests spend most of their time waiting on locks or slow statements, a larger pool may make the problem worse.

When scaling replicas, recalculate the aggregate maximum and compare it with the database limit. Alert on sustained pool saturation and test a database restart scenario.
