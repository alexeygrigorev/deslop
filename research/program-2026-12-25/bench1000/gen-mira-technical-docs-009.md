Model: mira (Muse Wonder)
Genre: technical-docs
Topic: regular expressions syntax
Prompt: Write technical documentation about regular expressions syntax

# Regular Expressions: Syntax Reference

A regular expression (regex) is a sequence of characters that defines a search pattern. Regular expressions are used for validating input, searching and replacing text, and extracting information from strings. This reference covers the syntax supported by most modern regex engines.

## Character classes

- `.` matches any single character except a newline.
- `[abc]` matches one of the listed characters; `[a-z]` matches a range.
- `[^abc]` matches any character **except** those listed.
- `\d` matches a digit, `\w` matches a word character (letters, digits, underscore), and `\s` matches whitespace. The uppercase versions, `\D`, `\W`, and `\S`, match the opposite.

## Quantifiers

Quantifiers specify how many times the preceding element may repeat:

- `*` — zero or more times
- `+` — one or more times
- `?` — zero or one time (makes the element optional)
- `{n}` — exactly n times
- `{n,m}` — between n and m times

Quantifiers are **greedy** by default, matching as much text as possible. Adding `?` after a quantifier, as in `*?`, makes it lazy, matching as little as possible.

## Anchors and groups

The anchor `^` matches the start of a string (or line), and `$` matches the end. Parentheses `( )` create a capturing group, allowing you to extract a matched portion or apply a quantifier to a whole sequence. The pipe character `|` expresses alternation, so `cat|dog` matches either word.

## Practical example

The following pattern validates a simple email format:

```
^[\w.-]+@[\w-]+\.[\w.]+$
```

It requires a sequence of word characters, an `@` symbol, a domain, and a dot followed by a top-level domain. Remember that regex syntax varies slightly between languages and tools, so always test your patterns against representative examples, including edge cases, before relying on them in production.
