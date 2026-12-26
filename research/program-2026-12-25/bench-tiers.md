# Bench tiers (lens 3, section 1.5) - split made 26 Dec 2026, stage 1 of the bounded training attempt

Corpus: `bench/` - 60 texts, 10 genres x 6. Baseline scores are the local
slop-detect scores recorded in `bench/INDEX-A.md` and `bench/INDEX-B.md`.

## Selection rule (deterministic)

Lens 2 already ran pipeline chains (fix / rewrite v3 / v4 / chained) on 14 of
the 60 texts: blog-howto-01, blog-opinion-01, course-lesson-01,
course-lesson-05, email-newsletter-02, email-newsletter-04, faq-answer-01,
faq-answer-06, linkedin-post-01, marketing-landing-01, marketing-landing-02,
report-summary-05, technical-docs-05, wiki-definition-03.

Locked tier per genre = the two lowest-numbered texts in that genre that
lens 2 never touched. This keeps the locked tier free of pipeline-iteration
contamination while staying a simple, reproducible rule. Working tier = the
remaining 40 (4 per genre), including all 14 lens-2 texts.

## Locked test tier (20) - final measurement only

Never trained on, never used to tune the pipeline or pick thresholds.

| Genre | Locked texts (baseline scores) |
|---|---|
| blog-howto | bench-blog-howto-02 (0.999), bench-blog-howto-03 (0.999) |
| blog-opinion | bench-blog-opinion-02 (1.000), bench-blog-opinion-03 (1.000) |
| course-lesson | bench-course-lesson-02 (0.990), bench-course-lesson-03 (0.978) |
| email-newsletter | bench-email-newsletter-01 (0.988), bench-email-newsletter-03 (0.999) |
| faq-answer | bench-faq-answer-02 (0.821), bench-faq-answer-03 (0.698) |
| linkedin-post | bench-linkedin-post-02 (0.988), bench-linkedin-post-03 (1.000) |
| marketing-landing | bench-marketing-landing-03 (0.989), bench-marketing-landing-04 (0.992) |
| report-summary | bench-report-summary-01 (0.894), bench-report-summary-02 (0.833) |
| technical-docs | bench-technical-docs-01 (0.920), bench-technical-docs-02 (0.999) |
| wiki-definition | bench-wiki-definition-01 (0.993), bench-wiki-definition-02 (0.997) |

## Working / dev tier (40) - pipeline iteration and training pairs

Per lens 3: once a working-tier text's pipeline output is consumed as a
training target, that text is retired from eval permanently.

- blog-howto: 01, 04, 05, 06
- blog-opinion: 01, 04, 05, 06
- course-lesson: 01, 04, 05, 06
- email-newsletter: 02, 04, 05, 06
- faq-answer: 01, 04, 05, 06
- linkedin-post: 01, 04, 05, 06
- marketing-landing: 01, 02, 05, 06
- report-summary: 03, 04, 05, 06
- technical-docs: 03, 04, 05, 06
- wiki-definition: 03, 04, 05, 06

(Full filenames: `bench-<genre>-<nn>.md` in `bench/`.)
