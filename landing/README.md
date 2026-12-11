# Unslop landing page

One-page interest test for Unslop, a tool that highlights the phrases that make a post read as AI-written. One goal: a waitlist.

Static files, no build step. GitHub Pages serves them from the repo root at https://alexeygrigorev.com/unslop/. All paths are relative, so the page also works from any other base path.

- `index.html`: the page.
- `confirm/index.html`: double opt-in confirmation page (`noindex`).
- `assets/`: stylesheet, signup script, portrait.
- `.nojekyll`: skips Jekyll.

The waitlist posts to the Relay public list `unslop` (`https://relay.datatalks.club/api/public/lists/unslop`). The form stays disabled (`data-enabled="false"` in both HTML files) until that list exists in Relay.

Local preview: `python -m http.server 8000`, then open http://localhost:8000/.

Variant headline by link: `?utm_content=which-sentences`.
