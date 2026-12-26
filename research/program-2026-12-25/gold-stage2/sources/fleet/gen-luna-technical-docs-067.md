Model: gpt-6-luna
Genre: technical-docs
Topic: configuring health checks for a web service
Prompt: Write a technical documentation section about configuring health checks for a web service

A web service should expose a lightweight endpoint that lets an orchestrator determine whether the process can receive traffic. Keep liveness separate from readiness. Liveness answers whether the process should be restarted; readiness answers whether it should receive requests now.

The liveness endpoint should avoid checking every downstream dependency. If a database is briefly unavailable, restarting every healthy application instance can make recovery harder. A readiness check may verify required dependencies, but use short timeouts and avoid expensive queries.

Return a simple status code and small response body. Do not include hostnames, credentials, stack traces or internal topology in a public response. Set startup delays to match the service, and monitor repeated readiness failures so operators can distinguish a dependency issue from a broken deployment.
