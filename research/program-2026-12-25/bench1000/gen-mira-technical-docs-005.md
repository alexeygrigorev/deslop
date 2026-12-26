Model: mira (Muse Wonder)
Genre: technical-docs
Topic: Docker container networking
Prompt: Write technical documentation about Docker container networking

# Docker Container Networking

Networking is what allows containers to communicate with each other, with the host machine, and with the outside world. This document explains the network drivers Docker provides and how to configure communication between containers in practice.

## Network drivers

Docker ships with several built-in network drivers:

- **bridge** — the default driver. Containers on the same bridge network can communicate, and the network is isolated from containers on other networks.
- **host** — the container shares the host's network namespace directly, removing network isolation and eliminating port mapping.
- **none** — the container has no network access at all.
- **overlay** — connects containers running on different Docker hosts, primarily used with Swarm mode.
- **macvlan** — assigns each container its own MAC address, making it appear as a physical device on the network.

## Creating and using a user-defined network

User-defined bridge networks are recommended for most applications because they provide automatic DNS resolution by container name:

```bash
docker network create app-network
docker run -d --name db --network app-network postgres:16
docker run -d --name api --network app-network my-api:latest
```

The `api` container can now reach the database using the hostname `db`, without knowing its IP address.

## Publishing ports

Containers on a bridge network are not reachable from outside by default. Use the `-p` flag to publish a port on the host:

```bash
docker run -d -p 8080:80 --name web nginx
```

This maps port 8080 on the host to port 80 in the container.

## Troubleshooting

Use `docker network inspect <name>` to view connected containers and assigned addresses, and `docker exec <container> ping <target>` to test connectivity from inside a container. The most common problems are containers attached to different networks, unpublished ports, and applications listening only on `127.0.0.1` inside the container, which makes them unreachable from other containers.
