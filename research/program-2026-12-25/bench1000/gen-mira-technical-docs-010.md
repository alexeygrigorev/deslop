Model: mira (Muse Wonder)
Genre: technical-docs
Topic: Kubernetes pods and deployments
Prompt: Write technical documentation about Kubernetes pods and deployments

# Kubernetes Pods and Deployments

Pods and Deployments are two of the most fundamental objects in Kubernetes. This document explains what they are, how they relate to each other, and how to use them to run applications reliably.

## Pods

A **Pod** is the smallest deployable unit in Kubernetes. It represents a single instance of a running process in your cluster and typically contains one container, although it can contain several tightly coupled containers that share storage and a network namespace, including the same IP address. Pods are considered ephemeral: they can be created, destroyed, and replaced at any time, so you should not rely on a specific pod continuing to exist.

## Deployments

A **Deployment** manages a set of identical pods and ensures that the desired number of replicas is always running. If a pod fails or is deleted, the Deployment automatically creates a replacement. Deployments also handle rolling updates, allowing you to release a new version of your application gradually, and rollbacks, allowing you to return to a previous version when something goes wrong.

## Example

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
        - name: web
          image: nginx:1.27
          ports:
            - containerPort: 80
```

Apply the configuration with `kubectl apply -f deployment.yaml`, and check the result with `kubectl get pods` and `kubectl get deployments`.

## Useful commands

- `kubectl describe pod <name>` — detailed information and events for troubleshooting
- `kubectl logs <pod>` — view container output
- `kubectl rollout status deployment/web-app` — watch an update in progress
- `kubectl scale deployment web-app --replicas=5` — change the number of replicas

In practice, you almost always create pods indirectly through a Deployment rather than defining them on their own.
