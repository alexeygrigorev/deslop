Model: mira (Muse Wonder)
Genre: technical-docs
Topic: environment variables and configuration management
Prompt: Write technical documentation about environment variables and configuration management

# Environment Variables and Configuration Management

Environment variables are key-value pairs provided by the operating system or runtime environment that configure an application's behavior without changing its code. Following the principles of the twelve-factor app methodology, configuration that varies between deployments, such as credentials, hostnames, and feature settings, should be stored in the environment rather than in the codebase.

## Setting environment variables

On Linux and macOS, set a variable for a single command:

```bash
DATABASE_URL=postgres://localhost:5432/app node server.js
```

To set it for the whole shell session, use `export`:

```bash
export DATABASE_URL=postgres://localhost:5432/app
```

During local development, variables are commonly stored in a `.env` file and loaded by a library such as `dotenv`. A typical file looks like this:

```
PORT=3000
DATABASE_URL=postgres://localhost:5432/app
LOG_LEVEL=debug
```

## Security rules

- **Never commit `.env` files or real secrets to version control.** Add them to `.gitignore` and commit a `.env.example` file with placeholder values instead.
- In production, inject secrets using your platform's secret management system or a dedicated tool such as a vault, rather than plain files.
- Give each environment (development, staging, production) its own set of values, and never reuse production credentials locally.

## Reading configuration in code

Read variables once at startup, validate them, and fail fast with a clear error message if a required variable is missing. This is far better than discovering a misconfiguration during the first request that needs it. Provide sensible defaults only for values that are safe to guess, such as a port number, and document every variable your application expects, including its purpose, format, and whether it is required.
