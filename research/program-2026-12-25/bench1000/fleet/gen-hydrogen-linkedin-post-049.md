Model: gemini-4-hydrogen-medium
Genre: linkedin-post
Topic: why teaching students to debug broken SQL queries beats writing queries from scratch
Prompt: Write a LinkedIn post about why teaching students to debug broken SQL queries beats writing queries from scratch

In most SQL courses, students spend 95% of their time staring at a blank editor and writing `SELECT ... FROM ...` from scratch.

Then they start their first data analyst job—and nobody asks them to write a query from a clean slate. Instead, they inherit a 140-line reporting query written by someone who left two years ago, and the finance director says: *"The numbers in column C look 12% too high. Can you check?"*

Writing from scratch and debugging existing SQL are completely different skills.

When I started giving junior analysts broken queries to fix—with real-world bugs like:
- A `LEFT JOIN` accidentally turned into an `INNER JOIN` by a `WHERE` filter on the right table
- Fan-out duplication from joining a one-to-many table before aggregating
- Subtle `NULL` handling differences in `COUNT(*)` vs `COUNT(column)`
- Timezone mismatches between UTC event logs and local-time billing tables

something clicked. They stopped memorizing syntax and started building a mental model of how rows multiply, disappear, and transform at each step of execution.

If you teach data or mentor junior analysts, try flipping half your exercises into "find the bug in this query." It mirrors real work far better than another textbook `GROUP BY` drill.

#DataAnalytics #SQL #DataEngineering #TechEducation #Mentorship
