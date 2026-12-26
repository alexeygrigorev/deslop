Model: qwen3.8-max
Genre: blog-opinion
Topic: why every workplace data dictionary needs worked counterexamples
Prompt: Write an opinion blog post about why every workplace data dictionary needs worked counterexamples (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

**Your data dictionary is lying by omission**

Every data dictionary I've ever opened reads like a legal contract written by optimists. Terms are defined, tables are described, ownership is assigned. And yet six months later, two teams still produce different numbers for "revenue" and blame each other's SQL. The problem isn't the definitions. It's that definitions alone don't tell you where the edges are — and edges are where data work actually happens.

What's missing is the counterexample: a worked case showing what a term *excludes*, computed end to end.

Consider "active customer." A definition might say "a customer with an open account." Fine. But is a customer who churned yesterday, still inside a paid-through period, active? Is a free-trial signup that never converted? Is a subsidiary whose parent account is active? A dictionary without counterexamples silently delegates those calls to every analyst who touches the table, and each one answers differently. Now write the counterexample into the dictionary: "A customer on a paid-through plan who canceled yesterday is NOT active; active_at excludes them as of cancellation timestamp. Query: …" One worked case does more than three paragraphs of prose, because it pins the semantics to actual rows and actual code.

Counterexamples also age better. Definitions drift into vagueness ("a user who engages regularly"); counterexamples stay falsifiable. When someone proposes a schema change, you run the counterexamples against it — if a case that should be excluded now matches, you've caught a regression before it reaches a dashboard.

So here's the rule I want on every team: no dictionary entry ships without at least one worked counterexample, with the query and its result attached. Definitions tell people what you meant. Counterexamples show them what you meant *when it matters* — at the boundary, at 2 a.m., under deadline. That's the only version that survives contact with real analysis.
