Model: gpt-6-luna
Genre: technical-docs
Topic: rate limiting a password reset endpoint
Prompt: Write a technical documentation section about rate limiting a password reset endpoint

Apply rate limits to password reset requests by both account identifier and source network, while avoiding account enumeration. Return the same general response whether an account exists or not, and keep response timing close enough that it does not reveal which case occurred.

Set limits that slow automated abuse without blocking a legitimate person who mistypes an email address. Use a short window for repeated requests and a longer threshold for sustained activity. If the limit is reached, show a neutral message that explains when the person can try again without confirming whether the account is registered.

Store reset tokens securely, give them a short expiration period and invalidate them after use. Monitor request patterns; per-IP limits alone are insufficient. Test legitimate retries and high-volume abuse.
