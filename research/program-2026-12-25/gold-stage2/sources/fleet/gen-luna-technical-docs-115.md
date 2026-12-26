Model: gpt-6-luna
Genre: technical-docs
Topic: versioning a public JSON API
Prompt: Write a technical documentation section about versioning a public JSON API

A public JSON API should make compatibility expectations clear. Add a version when a change removes a field, changes its meaning, alters a type or requires clients to update their behavior. Additive fields can often be introduced without a new major version if clients are expected to ignore unknown properties.

Keep version selection consistent across endpoints. A version may be specified in the URL or a request header; document the choice and return the active version in an appropriate response header. Avoid supporting multiple implicit defaults that depend on the date a client was created.

Publish a deprecation window with a specific end date and migration notes. Include examples that show the old and new response shapes. Monitor usage by version and contact registered integrators when a version is approaching retirement.
