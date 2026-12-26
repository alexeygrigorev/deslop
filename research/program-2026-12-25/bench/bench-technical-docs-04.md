Genre: technical-docs
Topic: REST API authentication
Prompt: Write technical documentation about authentication methods for REST APIs.

Authentication is the process of verifying the identity of a client that accesses a REST API. Because REST APIs are stateless, each request must contain all the information necessary for the server to identify and authorize the client. Choosing an appropriate authentication method is essential for both security and usability.

One of the simplest methods is the API key. The client includes a unique key in the request header, and the server validates it before processing the request. API keys are easy to implement and work well for server-to-server communication, but they should always be transmitted over HTTPS and treated like passwords, since anyone who obtains a key can use it.

Token-based authentication, particularly with JSON Web Tokens (JWT), is widely used in modern applications. After a user logs in, the server issues a signed token that the client includes in subsequent requests. The server can verify the token's signature without storing session state, which makes this approach highly scalable.

For scenarios involving third-party access, OAuth 2.0 provides a robust authorization framework. It allows users to grant applications limited access to their resources without sharing their credentials. In practice, combining secure transport, short-lived tokens, and proper key management provides strong protection for API resources.
