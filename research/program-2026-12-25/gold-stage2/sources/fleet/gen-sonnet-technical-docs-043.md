Model: claude-sonnet-5-6
Genre: technical-docs
Topic: environment variables in a deployment pipeline
Prompt: Write a technical documentation section about environment variables in a deployment pipeline

# Configuration with Environment Variables

The application reads all environment-specific settings from environment variables. No configuration values are baked into the container image, so the same image can be promoted from staging to production unchanged.

## Required variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | Connection string | `postgres://app@db:5432/app` |
| `APP_ENV` | Runtime environment | `staging`, `production` |
| `LOG_LEVEL` | Logging verbosity | `info` |
| `SECRET_KEY` | Session signing key | *(secret)* |

The application **fails at startup** if a required variable is missing. This is intentional: a clear boot error is preferable to a failure at request time.

## Local development

Copy `.env.example` to `.env` and fill in the values. The `.env` file is listed in `.gitignore` and must never be committed.

## In the pipeline

Define non-sensitive values as pipeline variables and sensitive values in your CI provider's secret store. Secrets are masked in logs, but masking is not foolproof, so avoid printing the environment in build steps.

## Precedence

1. Variables set on the running container
2. Values from the deployment manifest
3. Defaults defined in code

## Adding a new variable

Add it to the settings module, `.env.example` and this table in the same pull request. Deploy the variable to each environment **before** merging code that depends on it.
