Model: gpt-6-luna
Genre: technical-docs
Topic: redacting secrets from command-line output
Prompt: Write a technical documentation section about redacting secrets from command-line output

A command-line tool should not print access tokens, passwords, private keys or full session cookies during normal operation. When a command returns configuration, mask secret values and show whether a value is present without displaying its contents. For example, print `token: configured` rather than the token itself.

Apply the same rule to error messages and debug modes. A failed request may include headers or a URL containing credentials. Before rendering a diagnostic, remove known sensitive fields and avoid dumping raw request objects.

Do not ask users to paste secrets into issue reports. Include a request ID or safe error category so maintainers can locate server-side details without receiving credentials. Add tests that supply fake credentials and assert they do not appear in standard output or standard error.
