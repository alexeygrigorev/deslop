Model: qwen3.8-max
Genre: linkedin-post
Topic: designing invoice reminders around customers with irregular income
Prompt: Write a LinkedIn post about designing invoice reminders around customers with irregular income (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

Most invoice reminder flows assume the person on the receiving end gets paid on a predictable schedule. For a lot of our users' customers, that's not true.

I work on invoicing software, and a big chunk of the invoices moving through it go to freelancers, rideshare drivers, seasonal business owners, contractors. Their income arrives in lumps. A reminder that fires three days after the due date lands at a random point in that cycle, and random usually means before the money showed up.

So we stopped designing around the due date and started designing around the payment rhythm.

A few changes mattered. People can pick a payment window instead of a single date, and reminders anchor to the start of that window. If someone habitually pays within a day or two of getting paid themselves, the sender can time the nudge to the 1st or the 15th. We softened the language too. "Your invoice is coming due" beats "OVERDUE" when the person fully intends to pay but can't yet. And we added a one-tap "ping me after payday" option that reschedules the sequence without flagging the invoice as delinquent.

The result surprised us a little. Dollars collected barely moved, but reply rates to reminders went up, and fewer invoices got stuck in awkward back-and-forth threads. People pay when they can. A good reminder system shows up at that moment instead of nagging in the meantime.

If you design anything around money movement, look at your users' actual cash-flow calendar before you pick your cron schedule.
