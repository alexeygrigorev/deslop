Genre: technical-docs
Topic: Kubernetes pods
Prompt: Write technical documentation explaining Kubernetes pods.

In Kubernetes, a pod is the smallest deployable unit that can be created and managed. A pod represents a single instance of a running process in a cluster and can contain one or more containers that share storage, networking resources, and a specification for how to run together.

Containers within the same pod share an IP address and port space, and they can communicate with each other using localhost. They can also share mounted volumes, which allows them to exchange data efficiently. Because of this tight coupling, containers in a pod should be processes that genuinely need to run together, such as a main application container and a helper container that prepares or serves its data.

Pods are designed to be ephemeral. If a pod fails or the node it runs on becomes unavailable, the pod is not repaired; instead, Kubernetes creates a replacement. For this reason, pods are usually managed indirectly through higher-level controllers such as Deployments, which maintain the desired number of pod replicas and handle updates and scaling.

Understanding pods is the first step toward working effectively with Kubernetes. Nearly every workload in the system, from web applications to background jobs, ultimately runs inside pods, making them the foundation of the entire platform.
