# Unslop landing: final copy and checks

Date: 2026-12-11. Role: Marketer. Page: https://alexeygrigorev.com/unslop/ (own repo `alexeygrigorev/unslop`, files in `landing/`). Research: `research.md`. Headline variant for `?utm_content=which-sentences`: "See which sentences in your draft sound like a chatbot wrote them".

## Final copy (visible text of landing/index.html, the file that was scored)

For people who write posts and newsletters with AI help

# Find the phrases that make your post read as AI-written

I draft my LinkedIn posts, my Substack and announcements for DataTalks.Club with AI help, then edit them. When I reread a draft, I often feel a post sounds generated and still can't find the sentence. Unslop highlights the phrases that read like AI wrote them. I paste a draft in, and then I rewrite the marked bits myself.

Right now I'm the only one using it. If you'd like to try it, leave your email. If enough people do, I'll make a version for others. There's no price or date yet, and I'll only email you about Unslop.

## Highlighting works, fixes don't yet

I'll go through them one at a time.

- Highlights: bits longer than a word, like the half-sentence "how I turned that mistake" or a last line that repeats what the post already said.

- Strength: the stronger the highlight, the more that phrase moves the detector's AI score.

- Suggested fixes: not working yet. In my test on 11 December 2026, 89 of 154 posts came back with doubled words or broken grammar, so I'm rebuilding this part.

- Rewriting: it doesn't. You decide what to change in your draft.

## My reason for building it

I founded DataTalks.Club, and I write the AI Shipping Blog on Substack.

Readers have started to check. Fortune reported on 25 August 2026 that more than a million people had clicked LinkedIn's "seems like AI slop" button within two weeks. On 22 July 2026 The Next Web wrote that Substack readers can now run any post through Pangram.

My first idea was a model that rewrites the whole post. On one post, the score from the open slop detector I use dropped from 0.99 to 0.23. Then I read the result and called it "too transactional and boring", because the argument of the post was gone. Since then I've stopped chasing the score and look at the phrases.

## The people I have in mind

You probably draft with AI too and then fix things by hand, whether that's posts, a newsletter or docs. If you want it to still sound like you, and you'd rather choose the fixes yourself, this is for you.

I'm not building it to get text past Turnitin, GPTZero or any other detector, and I won't sell it that way. Bulk SEO articles aren't the target either.

## Humanizers

Humanizers rewrite all of your text to get a lower detector score. A Reddit commenter wrote that one turned "warranty" into "warrant", and a Tom's Guide reviewer wrote that popular humanizers "made my writing much worse". Unslop leaves your text alone and shows you where to look.

## Detector scores

I don't promise your text will pass them. I use a detector score to see how much a text reads as AI. In my tests the same detector also gave lower scores to flat text and to broken grammar.

## Claude with a humanizer skill

You can use that instead, and it's what I compare against. In a blind comparison on 25 texts on 11 December 2026, Claude with the humanizer skill beat my automatic rewriter on all 25. That's why I'm doing the highlighter first.

## Price and date

I don't know either yet, and it depends on how many people join this list. If I make a version for others, the people on this list will hear about it first.

## Your email

It goes into a separate Unslop list in Relay, the email service we run at DataTalks.Club. You get one email to confirm your address, every email after that has an unsubscribe link, and I don't share the list with anyone.

## Join the waitlist

Leave your email and I'll write to you when there's something you can try.

Form: email, consent checkbox "I agree to get emails from Alexey Grigorev about Unslop.", hidden honeypot. Microcopy: "You'll get one email to confirm your address. You can unsubscribe at any time." The email field is the only data collected.

## Checks (11 Dec 2026)

- `stylint --slop --slop-threshold 0.35` (VoightKampffLabs/voi-slop-detect-380M@a109d591b8b62541f362d873765900380b2bd0ea): max chunk 0.707, mean 0.670, 2 chunks. FAILS the 0.35 gate. First draft by the previous agent scored 0.761 to 0.800. The highest chunks are the intro and "Highlighting works" sections; removing the sentence "Unslop highlights the phrases that read like AI wrote them." drops that chunk to 0.22, so the detector reacts to describing the product itself, not to a tell I can remove. About 10 rewrites of the intro (story form, short form, first-person anecdote, a trimmed page) scored 0.70 to 0.94. This matches human-copy SKILL: no prompt trick got a fact-dense page under 0.35; stop and report. Not gamed (no typos, no padding). Alexey decides whether an interest-test page ships above the gate.
- Plain `stylint`: passes (1 file). The smell passes (abstract-subject, noun-phrase-smell, empty-rhetoric, simplify) were not run.
- `rg "—|–| - |·"` on index.html: none. No bold, no emoji, no nav, one CTA ("Join the waitlist", form at top, button at bottom).
- Independent slop pass (fresh subagent, text only, no links): flagged mostly mild items. Acted on: heading "Current state" and "Here's what works" replaced; "Shows strength" softened to match the occlusion method; "It isn't a humanizer" renamed. Not acted on: "unsourced" flags for Fortune, The Next Web, Tom's Guide, Reddit, 0.99 to 0.23 and 89 of 154 (the reviewer saw no links; they are linked or commented in the HTML, sources in research.md section 7). Kept on purpose: the "isn't for getting past detectors" sentence, required by the stance.
- Removed unsourced claims from the previous draft: "in my drafts I find more of those than words like delve", "I write most of my posts with AI".
- Local preview at base path /unslop/ (python http.server): index, confirm, css, js load with 200; relative paths only. Screenshots in `screenshots/` (desktop 1366, phone 390; phone shots use a 390 px iframe because headless Chrome clamps the window to about 500 px).

## Waitlist: not live, step for the main session

State: the page and confirm page are wired to `POST https://relay.datatalks.club/api/public/lists/unslop/subscribe` and `/confirm` (double opt-in, consent checkbox, honeypot) but `data-enabled="false"` in both HTML files, so a submit shows "The waitlist isn't open yet". On 11 Dec 2026 that endpoint returns 404 `list: not_found`: Relay has the public routes (docs/public-signup/README.md in DataTalksClub/relay) but no `unslop` list.

Why I stopped: creating a list needs a Relay code change and deploy, and per the relay skill (t3980u) nothing is created without a supported undo path. A new activity gets its own audience and list (t3975u to t3977u). Needed in DataTalksClub/relay:

1. Add `unslop org=unslop client=unslop audience=unslop category=newsletter template=unslop-confirm confirm_base=https://alexeygrigorev.com/unslop/confirm/` to `RELAY_PUBLIC_LISTS` (double opt-in; confirm_base has no spaces).
2. Add `https://alexeygrigorev.com` to `RELAY_PUBLIC_SUBSCRIBE_ORIGINS` (CORS; the default only allows datatalks.club).
3. Add `unslop` to `SENDERS` and `NAMES` in `mailing/management/commands/provision_public_signup.py` (sender, for example `Alexey Grigorev <alexey@datatalks.club>` if that sender is verified) and add `templates/unslop/unslop-confirm.md` (confirmation email with the confirm link and a line that nothing else is sent without it).
4. Deploy, run `provision_public_signup`, and confirm the undo path: agree with Alexey on how test rows are removed (no delete endpoint was seen; a consented, tagged test row marked unsubscribed is the fallback from t4288u).
5. Set `data-enabled="true"` in `index.html` and `confirm/index.html`, then test one real signup end to end on the live URL (subscribe, email, confirm link, "Done, you're on the Unslop waitlist").

## Open placeholders

- `[PLACEHOLDER: owner: Alexey]` price: the page says there is none yet; nothing to fill unless he wants one.
- Waitlist go-live: Relay steps above.
- Impressum link points at datatalks.club/impressum/; Alexey to confirm that is right for a personal-name page.
- Slop gate decision (0.707 vs 0.35).
