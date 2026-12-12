"""Light comma style (Alexey, 2026-12-12) and a deterministic check for comma splices and missing list commas.

Style: commas where leaving them out would confuse the reader or break grammar (between list items, around
non-restrictive clauses, after a long introductory clause, between long independent clauses joined by and/but);
no comma after short introductory words and phrases ("Sometimes", "Currently", "In November", "So", "Last week"),
none before a short and/but clause, none before the last item of a list. Never a comma splice: two full sentences
joined by a comma alone are split.

The check is a heuristic that flags; it doesn't rewrite. The grammar pass gets the flags and fixes them, a draft
with a flag is marked, and a fix that adds a splice is rejected (fix.gate).
"""
from __future__ import annotations

import re

COMMA_STYLE = """Commas (Alexey's light style, as in his writing before 2023):
- Keep a comma where leaving it out would confuse the reader or break grammar: between list items (but none before the final "and"/"or"), around a non-restrictive clause ("which", "who" adding extra information), after an introductory clause with its own subject and verb ("If we have only five days, we...", "When it's ready, we..."), and between two independent clauses joined by and/but/so when the sentence is long (about 18 words or more) or the first clause already has an "and" of its own ("You have to record videos and document things, and that's your part.").
- Leave out the optional ones: no comma after a short introductory word or phrase (Sometimes, Currently, Usually, Now, Then, Later, So, Also, Today, Last week, In November, So far, At the moment), and none before "and"/"but"/"so" in a short sentence of two clauses ("We deploy our model and it works fine.").
- Never join two full sentences with only a comma (a comma splice). Make two sentences, or join them with and, but or so.
Before -> after (each "after" is his own sentence, from his posts and answers before 2023):
1. "Last week, I shared a tutorial on model deployment with AWS Lambda and Docker." -> "Last week I shared a tutorial on model deployment with AWS Lambda and Docker."
2. "So, you may take a look at some of your topics and see if documents inside make sense." -> "So you may take a look at some of your topics and see if documents inside make sense."
3. "So far, we discussed the practices and tools for training and operating." -> "So far we discussed the practices and tools for training and operating."
4. "Later, we can use it for seeing which settings led to the best model." -> "Later we can use it for seeing which settings led to the best model."
5. "We deploy our model, and it works fine." -> "We deploy our model and it works fine."
6. "I was a software engineer, and I wanted to work with ML." -> "I was a software engineer and I wanted to work with ML."
7. Comma splice: "MLOps is a new topic, there's no consensus on what it is or what it is not." -> "MLOps is a new topic and there's no consensus on what it is or what it is not."
8. Keep list commas, none before the last item: "we can execute it every hour every day or once per week" -> "we can execute it every hour, every day or once per week."
9. Keep the comma before a non-restrictive "which": "Logistic Regression outputs probabilities which is a score you can use for ranking." -> "Logistic Regression outputs probabilities, which is a score you can use for ranking."
10. Keep the comma after a long introductory clause: "If we have only five days we have to identify the most important aspects of our idea, focus on them and ignore the rest." -> "If we have only five days, we have to identify the most important aspects of our idea, focus on them and ignore the rest."
"""

# nominative pronouns: a clause has a subject
NOM = r"(?:I|we|they|he|she)"
PRON = r"(?:I|you|we|they|he|she|it|this|that|there|these|those|everything|nothing|everyone|nobody|someone)"
SUBJ = r"(?:I|you|we|they|he|she|it|this|that|there|these|those|everything|nothing|everyone|nobody|someone|my \w+|our \w+|your \w+|his \w+|her \w+|their \w+)"
ADV = r"(?:\s+(?:also|still|just|then|now|only|already|never|always|usually|often|even|probably))?"
AUX = (r"(?:am|is|are|was|were|have|has|had|do|does|did|can|could|will|would|should|shall|must|may|might|need|needs"
       r"|want|wants|wanted|get|gets|got|go|goes|went|make|makes|made|use|uses|used|see|sees|saw|know|knows|knew"
       r"|think|thinks|thought|take|takes|took|work|works|worked|run|runs|ran|keep|keeps|kept|start|starts|started"
       r"|show|shows|showed|write|writes|wrote|look|looks|looked|feel|feels|felt|become|becomes|became|give|gives|gave"
       r"|\w+n't|\w+ed|\w{3,}s)")
CONTR = r"(?:I|you|we|they|he|she|it|that|there|this|what)['’](?:m|s|re|ve|ll|d)"
B = "\\b"  # word boundary, kept out of raw strings on purpose
# a clause start right after a comma: subject (+ adverb) + finite verb, or a contracted subject (it's, I'm, we'll)
CLAUSE_RE = re.compile(r"^(?:then\s+)?(?:" + SUBJ + ADV + r"\s+" + AUX + B + "|" + CONTR + B + ")", re.I)
# right side that is a parenthetical or a reporting clause, not a new sentence: ", I think." ", it seems,"
PAREN_RE = re.compile(r"^(?:I|you|we)\s+(?:think|believe|guess|hope|know|mean|suppose|see)\s*(?:[,.!?;:)]|$)"
                      r"|^I['’]d say" + B + r"|^it\s+seems\s*(?:[,.!?)]|$)|^(?:he|she|they)\s+(?:said|says|told)" + B, re.I)
# the part before the comma is subordinate or an introductory phrase, so the comma is right
SUBORD = re.compile(r"^(?:(?:and|but|so|then|and then)\s+)*(?:if|when|whenever|once|because|although|though"
                    r"|even though|even if|even when|only when|only if|only after|since|while|as|after|before|until"
                    r"|unless|whether|where|wherever|whatever|whoever|how|what|why|which|who|in case|every time"
                    r"|each time|any time|by the time|the moment|as soon as|as long as|for each|for every|to\s+\w+"
                    r"|in order to|now that|so that|given that|like|instead of|for example|for instance|e\.g\.|i\.e\."
                    r"|by \w+ing|\w+ing)" + B, re.I)
# an introductory clause inside a that-clause ("I can say that if you ..., it ...") or an "i.e." aside ("that is, it")
EMBEDDED_RE = re.compile(B + r"that\s+(?:if|when|once|because|after|before|since|while|in|at|on|for|during|every time)"
                         + B + "|(?:" + B + "that is|" + B + r"i\.e\.)$", re.I)
FINITE_RE = re.compile(B + "(?:" + NOM + "|" + SUBJ + ADV + r"\s+" + AUX + "|" + CONTR
                       + "|is|are|was|were|has|have|had|can|will|would|should|could|do|does|did)" + B, re.I)
# a main clause after an introductory one, with any verb: "When it's ready, we deploy it"
LOOSE_CLAUSE_RE = re.compile("^(?:" + NOM + "|you|it|this|that|there|" + CONTR + r")\s+\w+", re.I)
SENT_RE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")


def _commas(sent: str) -> list[int]:
    """Positions of commas followed by a space, outside quotes and parentheses."""
    out, depth, quote = [], 0, False
    for i, ch in enumerate(sent):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch in '"“”':
            quote = (not quote) if ch == '"' else (ch == "“")
        elif ch == "," and not depth and not quote and sent[i + 1:i + 2] == " ":
            out.append(i)
    return out


def splices(text: str) -> list[dict]:
    """Comma splices: a comma between two main clauses with no conjunction. The part after the comma must start
    with a subject and a finite verb and not be a parenthetical ("I think"); the part before it (from the previous
    comma or colon) must have a subject or a finite verb, at least 3 words, and not be subordinate (if, when,
    because, a participle...). The comma that closes an introductory clause ("If you want, I can") is right."""
    out = []
    for m in SENT_RE.finditer(text):
        sent = m.group(0)
        if "http" in sent:
            continue
        prev, main = 0, None
        for c in _commas(sent):
            chunk = sent[prev:c]
            left = chunk[chunk.rfind(":") + 1:].strip(" ,")
            if main is None or ":" in chunk:  # a colon starts a new clause
                main = not SUBORD.match(left)
            right = sent[c + 1:].lstrip()
            prev = c + 1
            is_clause = bool(CLAUSE_RE.match(right)) and not PAREN_RE.match(right)
            if not main:  # this comma closes the introductory clause when a main clause follows
                main = is_clause or bool(LOOSE_CLAUSE_RE.match(right))
                continue
            if not is_clause:
                continue
            if SUBORD.match(left) or EMBEDDED_RE.search(left) or not FINITE_RE.search(left) or len(left.split()) < 3:
                continue
            out.append({"rule": "comma-splice", "start": m.start() + c, "sentence": sent.strip(),
                        "why": f"comma splice before \"{' '.join(right.split()[:4])}\": two full sentences joined "
                               "by a comma; make two sentences or join them with and, but or so"})
    return out


CAP = r"[A-Z][\w.+#-]*"
LIST3_RE = re.compile(r"(?<=[a-z,:(] )(" + CAP + ") (" + CAP + ") (?:and|or) (" + CAP + ")" + B)
GER3_RE = re.compile(B + r"(\w+ing) (\w+ing) (?:and|or) (\w+ing)" + B)
LIST_TAIL_RE = re.compile(B + "(" + CAP + "), (" + CAP + ") (" + CAP + ") (?:and|or) (" + CAP + ")" + B)
NOT_GERUND = {"being", "nothing", "something", "anything", "everything", "thing", "morning", "evening", "during",
              "spring", "string", "king", "ring", "bring", "sing", "wing"}


def _known_items(x: str, y: str, ref: str) -> bool:
    """x and y appear in ref as separate items of a list ("x, y" or "x and y")."""
    return bool(re.search(re.escape(x) + r"\s*,\s*" + re.escape(y) + B + "|" + B + re.escape(x) + " (?:and|or) "
                          + re.escape(y) + B, ref))


def list_commas(text: str, ref: str = "") -> list[dict]:
    """Missing list commas (heuristic). Capitalized names can't be told apart from multiword names ("AWS Lambda and
    Docker", "Kyle Giddens and Domenico"), so a run of names counts only when ref (the source, or the text before an
    edit) has the same two names as separate list items. Three -ing words in a row always count."""
    out = []
    for rx in (LIST3_RE, LIST_TAIL_RE):
        for m in rx.finditer(text):
            x, y = (m.group(1), m.group(2)) if rx is LIST3_RE else (m.group(2), m.group(3))
            if not ref or not _known_items(x, y, ref):
                continue
            out.append({"rule": "list-comma", "start": m.start(), "sentence": m.group(0),
                        "why": f"list item without a comma: \"{x} {y}\""})
    for m in GER3_RE.finditer(text):
        if {m.group(1).lower(), m.group(2).lower()} & NOT_GERUND:
            continue
        out.append({"rule": "list-comma", "start": m.start(), "sentence": m.group(0),
                    "why": f"list without commas: \"{m.group(0)}\""})
    return out


def issues(text: str, ref: str = "") -> list[dict]:
    """Comma splices and missing list commas, in text order."""
    return sorted(splices(text) + list_commas(text, ref), key=lambda x: x["start"])


COMMA_RE = re.compile(r",(?=\s|$)")


def per_100w(text: str) -> float:
    return round(100 * len(COMMA_RE.findall(text)) / max(1, len(text.split())), 1)
