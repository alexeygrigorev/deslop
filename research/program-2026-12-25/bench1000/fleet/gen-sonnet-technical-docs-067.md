Model: claude-sonnet-5-6
Genre: technical-docs
Topic: feature flags in a web application
Prompt: Write a technical documentation section about feature flags in a web application

# Feature Flags

Feature flags let you deploy code without immediately releasing it. This section describes how to define, evaluate and retire flags.

## Defining a flag

Flags are declared in `flags.yaml`:

```yaml
new_checkout:
  description: "Redesigned checkout flow"
  default: false
  owner: payments-team
  expires: 2027-03-01
```

Every flag requires an **owner** and an **expiry date**.

## Evaluating a flag

```python
if flags.is_enabled("new_checkout", user=current_user):
    return render_new_checkout()
return render_legacy_checkout()
```

Evaluation is deterministic per user: a user who sees a feature keeps seeing it as the rollout percentage increases.

## Rollout strategy

1. Enable for internal staff.
2. Roll out to 5% of users and watch error rates.
3. Increase to 25%, then 50%, then 100%.

## Failure behaviour

If the flag service is unreachable, the client returns the `default` value. Choose defaults so that the fallback is **safe**, which usually means the old behaviour.

## Cleanup

Flags are temporary. Once a feature reaches 100% and has been stable for two weeks:

1. Delete the old code path.
2. Remove the flag check.
3. Remove the entry from `flags.yaml`.

CI fails when a flag passes its expiry date, so stale flags can't quietly accumulate.
