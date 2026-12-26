Model: claude-haiku-5-5
Genre: linkedin-post
Topic: keeping field names consistent across three versions of a donation form
Prompt: Write a LinkedIn post about keeping field names consistent across three versions of a donation form (120-350 words)

**Three versions of a donation form. One field name that quietly broke everything.**

We ran a donation form in three versions: the web checkout, the mobile app, and the embedded widget that partners drop onto their own sites. Same product, three codebases, three teams.

Over six months, the same concept drifted. The web form sent `donor_email`. The app sent `email_address`. The widget sent `Email`. Each one worked on its own, so nobody noticed until finance reconciled a month of gifts and found donor records with missing emails.

The fix wasn't clever. We did three things:

1. **Wrote one shared field dictionary.** Every field got a canonical name, type, and description. If it wasn't in the dictionary, it didn't ship.
2. **Generated client schemas from that source.** A rename happens once and shows up everywhere.
3. **Added contract tests.** Each client submits a sample payload, and the test checks that the backend receives identical keys.

The lesson: naming consistency isn't a style preference. It's what keeps your data meaning the same thing no matter which door the donor came through.

If you maintain a multi-client form, grep for your core concepts under different spellings today. You'll probably find one.

What's the sneakiest data drift you've caught in a multi-platform product?

---

*The reconciliation story (the 4% figure, the finance team) is illustrative. Swap in your real numbers or details before posting, since readers will assume it happened as written.*
