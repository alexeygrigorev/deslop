For people who write posts and newsletters with AI help

# Find the phrases that make your post read as AI-written

I draft my LinkedIn posts, my Substack and announcements for DataTalks.Club with AI help, and then I edit them. The editing is the hard part, because I can't always see which sentence makes a post sound generated. So I built a tool for that and called it Unslop. I paste a draft and it highlights the phrases that read like AI wrote them. I rewrite those myself.

Right now I'm the only one using it. If you'd like to try it, leave your email. If enough people do, I'll make a version for others. There's no price or date yet, and I'll only email you about Unslop.

## What it does today

- Highlights: bits longer than a word, like the half-sentence "how I turned that mistake" or a last line that repeats what the post already said.
- Strength: the stronger the highlight, the harder that phrase pushes the text toward reading as AI.
- Suggested fixes: not working yet. In my test on 11 December 2026, 89 of 154 posts came back with doubled words or broken grammar, so I'm rebuilding this part.
- Rewriting: it doesn't. You decide what to change in your draft.

## Why I built it

I'm Alexey Grigorev. I founded DataTalks.Club and I write the AI Shipping Blog on Substack.

Readers have started to check. Fortune reported on 25 August 2026 that more than a million people had clicked LinkedIn's "seems like AI slop" button within two weeks, and on 22 July 2026 The Next Web wrote that Substack readers can now run any post through Pangram.

My first idea was a model that rewrites the whole post. On one post, the score from the open slop detector I use dropped from 0.99 to 0.23, but when I read the result I called it "too transactional and boring", because the argument of the post was gone. Since then I've stopped chasing the score and look at the phrases.

## Who it's for

You probably draft with AI too and then fix things by hand, whether that's posts, a newsletter or docs. If you want it to still sound like you, and you'd rather choose the fixes yourself, this is for you.

I'm not building it to get text past Turnitin, GPTZero or any other detector, and I won't sell it that way. Bulk SEO articles aren't the target either.

## It isn't a humanizer

Humanizers rewrite all of your text to get a lower detector score. A Reddit commenter wrote that one turned "warranty" into "warrant", and a Tom's Guide reviewer wrote that popular humanizers "made my writing much worse". Unslop leaves your text alone and shows you where to look.

## Detectors

I don't promise your text will pass them. I use a detector score to see how much a text reads as AI, but in my tests the same detector also gave lower scores to flat text and to broken grammar.

## Claude with a humanizer skill

You can use that instead, and it's what I compare against. In a blind comparison on 25 texts on 11 December 2026, Claude with the humanizer skill beat my automatic rewriter on all 25. That's why I'm doing the highlighter first.

## Price and date

I don't know either yet, and it depends on how many people join this list. If I make a version for others, the people on this list will hear about it first.

## Your email

It goes into a separate Unslop list in Relay, the email service we run at DataTalks.Club. You get one email to confirm your address, every email after that has an unsubscribe link, and I don't share the list with anyone.

## Join the waitlist

Leave your email and I'll write to you when there's something you can try.
