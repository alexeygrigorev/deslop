Model: gemini-4-hydrogen-medium
Genre: wiki-definition
Topic: vector database
Prompt: Write a short wiki-style definition article about vector database

# Vector Database

A **vector database** is a specialized database management system designed to store, index, and query high-dimensional numerical vectors—commonly called **embeddings**—that represent unstructured data such as text, images, audio, or user behavior. Unlike traditional relational databases that search for exact value matches or range filters, vector databases retrieve records based on **semantic similarity** using mathematical distance metrics.

## How It Works
Unstructured inputs are first passed through an embedding model (such as a transformer neural network) that maps each item to a fixed-length floating-point array, often containing hundreds or thousands of dimensions. Items with similar meanings or visual features cluster near one another in this vector space.

When a user submits a query, the query is converted into a vector using the same model, and the database computes similarity using metrics such as:
- **Cosine similarity** (measuring the angle between two vectors)
- **Euclidean distance ($L_2$)** (measuring straight-line distance)
- **Dot product** (inner product)

## Indexing Algorithms
Because computing exact distances across millions of vectors is too slow for real-time applications, vector databases rely on **Approximate Nearest Neighbor (ANN)** indexing structures—most notably **Hierarchical Navigable Small World (HNSW)** graphs and **Inverted File Index (IVF)** partitioning—to return highly accurate matches in milliseconds.

## Common Applications
Vector databases are foundational to **Retrieval-Augmented Generation (RAG)** pipelines for large language models, semantic document search, reverse image lookup, fraud anomaly detection, and personalized product recommendations. Many modern systems also support hybrid search, combining vector similarity with traditional keyword (BM25) and metadata filtering.
