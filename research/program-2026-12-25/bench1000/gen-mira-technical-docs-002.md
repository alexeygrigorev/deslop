Model: mira (Muse Wonder)
Genre: technical-docs
Topic: configuring a reverse proxy with Nginx
Prompt: Write technical documentation about configuring a reverse proxy with Nginx

# Configuring a Reverse Proxy with Nginx

A reverse proxy sits in front of one or more backend servers and forwards client requests to them. This guide walks you through configuring Nginx as a reverse proxy, a setup commonly used for load balancing, TLS termination, and serving multiple applications from a single domain.

## Prerequisites

- A server with Nginx installed (version 1.18 or later recommended)
- A backend application running on a known port, for example `http://127.0.0.1:3000`
- Sudo access to modify configuration files in `/etc/nginx/`

## Basic configuration

Create or edit a server block in `/etc/nginx/sites-available/example.com`:

```nginx
server {
    listen 80;
    server_name example.com;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

The `proxy_pass` directive defines the backend destination. The `proxy_set_header` directives ensure that the backend receives the original host, the client's IP address, and the request scheme, which are essential for logging, redirects, and security checks.

## Applying the configuration

Test the configuration for syntax errors and reload Nginx:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

## Important considerations

Increase `proxy_read_timeout` for applications with long-running requests, and configure `client_max_body_size` if clients upload large files. For production deployments, you should also enable HTTPS, typically with certificates from Let's Encrypt, and redirect all HTTP traffic to HTTPS. If the backend is unavailable, Nginx returns a `502 Bad Gateway` error, so verify that the application is running and listening on the expected port before troubleshooting the proxy itself.
