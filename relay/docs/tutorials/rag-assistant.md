# RAG Assistant Tutorial

Build a Retrieval-Augmented Generation assistant that ingests documents, creates embeddings, retrieves relevant context, and generates grounded answers.

---

## Overview

This tutorial covers:

1. **Document ingestion** — PDF, Markdown, HTML, and structured data
2. **Embedding generation** — Vector representations for semantic search
3. **Retrieval pipeline** — Hybrid search with reranking
4. **Generation** — Grounded responses with citations
5. **Evaluation** — Measuring retrieval and answer quality

### Architecture

```
Documents
    │
    ▼
┌──────────────┐
│  Ingestion   │──▶ Chunking ──▶ Embedding ──▶ Vector Store
└──────────────┘
                        │
Query                   │
  │                     │
  ▼                     ▼
┌──────────────┐   ┌──────────┐
│  Retriever   │◀──│  Search   │
└──────┬───────┘   └──────────┘
       │
       ▼
┌──────────────┐
│  Generator   │──▶ Answer + Citations
└──────────────┘
```

---

## Step 1: Document Ingestion

### Supported Formats

| Format | Extension | Notes |
|--------|-----------|-------|
| PDF | `.pdf` | Extracts text, tables, images (with OCR) |
| Markdown | `.md` | Preserves headings and structure |
| HTML | `.html` | Strips tags, preserves content |
| Text | `.txt` | Plain text |
| CSV | `.csv` | Row-based chunking |
| JSON | `.json` | Nested structure flattening |

### Basic Ingestion

```python
from relay.rag import DocumentStore, IngestionPipeline

store = DocumentStore(
    name="knowledge-base",
    embedding_provider="openai",
    embedding_model="text-embedding-3-small",
    vector_db="chromadb",
    persist_directory="./data/chroma",
)

pipeline = IngestionPipeline(
    store=store,
    chunker="recursive",
    chunk_size=512,
    chunk_overlap=64,
    metadata_extractors=["language", "topic"],
)

# Ingest a directory
pipeline.ingest_directory(
    path="./documents",
    glob="**/*.{pdf,md,html}",
    metadata={"source": "company-docs", "version": "2.0"},
)

# Ingest individual files
pipeline.ingest_file(
    path="./reports/quarterly-report.pdf",
    metadata={"type": "report", "quarter": "Q4-2024"},
)

# Ingest from URL
pipeline.ingest_url(
    url="https://docs.example.com/api-reference",
    metadata={"type": "api-docs"},
)
```

### Advanced Chunking Strategies

```python
from relay.rag.chunking import (
    RecursiveChunker,
    SemanticChunker,
    MarkdownChunker,
    TableAwareChunker,
)

# Semantic chunking — splits by meaning, not fixed size
semantic_chunker = SemanticChunker(
    embedding_model="text-embedding-3-small",
    similarity_threshold=0.75,
    max_chunk_size=1024,
    min_chunk_size=128,
)

# Markdown-aware — preserves heading hierarchy
markdown_chunker = MarkdownChunker(
    split_on=["h2", "h3"],
    merge_small_chunks=True,
    min_chunk_size=200,
)

# Table-aware — keeps tables intact
table_chunker = TableAwareChunker(
    base_chunker=RecursiveChunker(chunk_size=512),
    table_strategy="keep_together",
)
```

---

## Step 2: Embedding Configuration

```yaml
# relay.yaml
embedding:
  default:
    provider: openai
    model: text-embedding-3-small
    dimensions: 1536
    batch_size: 100
    cache:
      enabled: true
      backend: redis
      ttl: 86400

  high_accuracy:
    provider: openai
    model: text-embedding-3-large
    dimensions: 3072
    batch_size: 50

  local:
    provider: sentence-transformers
    model: BAAI/bge-large-en-v1.5
    dimensions: 1024
    device: cuda
```

### Embedding with Metadata

```python
from relay.rag import EmbeddingConfig

config = EmbeddingConfig(
    model="text-embedding-3-small",
    dimensions=1536,
    task_type="retrieval_document",
)

# Embed documents with rich metadata
store.embed_documents(
    documents=chunks,
    metadata_fields=["source", "category", "date", "author"],
    id_prefix="doc",
)
```

---

## Step 3: Retrieval Pipeline

### Hybrid Search

```python
from relay.rag import Retriever, HybridSearch, Reranker

retriever = Retriever(
    store=store,
    search=HybridSearch(
        semantic_weight=0.7,
        keyword_weight=0.3,
        keyword_algorithm="bm25",
    ),
    reranker=Reranker(
        model="cohere-rerank-v3",
        top_n=5,
    ),
    filters={
        "language": "en",
        "status": "published",
    },
    max_results=10,
)

# Basic retrieval
results = retriever.retrieve(
    query="How do I configure rate limiting?",
    top_k=5,
)

for result in results:
    print(f"Score: {result.score:.3f}")
    print(f"Source: {result.metadata['source']}")
    print(f"Content: {result.content[:200]}...")
    print()
```

### Filtered Retrieval

```python
# Filter by metadata
results = retriever.retrieve(
    query="quarterly revenue",
    filters={
        "type": "report",
        "date": {"$gte": "2024-01-01"},
        "category": {"$in": ["finance", "executive"]},
    },
    top_k=3,
)

# Multi-query retrieval
results = retriever.retrieve_multi(
    queries=[
        "rate limiting configuration",
        "API throttling settings",
        "request rate controls",
    ],
    strategy="rrf",  # Reciprocal Rank Fusion
    top_k=5,
)
```

### Query Rewriting

```python
from relay.rag import QueryRewriter

rewriter = QueryRewriter(
    model="gpt-4o-mini",
    num_variants=3,
)

# Expand query into multiple search queries
expanded = rewriter.rewrite("How to fix auth errors?")

# Returns:
# [
#   "authentication error troubleshooting",
#   "login failure resolution steps",
#   "auth token validation errors",
# ]
```

---

## Step 4: Generation with Citations

### RAG Agent

```python
from relay.agents import Agent, RAGConfig

rag_agent = Agent(
    name="rag-assistant",
    rag=RAGConfig(
        retriever=retriever,
        prompt_template="""Answer the question using only the provided context.

Rules:
1. Cite sources using [1], [2], etc.
2. If the context doesn't contain the answer, say so.
3. Be concise and accurate.
4. Include relevant code examples when applicable.

Context:
{context}

Question: {question}""",
        citation_style="inline",
        max_context_tokens=4096,
        streaming=True,
    ),
    config=AgentConfig(
        model="gpt-4o",
        temperature=0.1,
        system_prompt="You are a helpful assistant that answers questions based on provided documentation.",
    ),
)
```

### Response Format

```json
{
  "answer": "To configure rate limiting, add the following to your `relay.yaml` configuration...",
  "citations": [
    {
      "id": 1,
      "source": "docs/rate-limiting.md",
      "chunk_id": "chunk_123",
      "score": 0.94,
      "excerpt": "Rate limiting can be configured per-endpoint..."
    },
    {
      "id": 2,
      "source": "docs/api-reference.md",
      "chunk_id": "chunk_456",
      "score": 0.87,
      "excerpt": "The rate_limit parameter accepts..."
    }
  ],
  "confidence": 0.91,
  "model": "gpt-4o"
}
```

---

## Step 5: Evaluation

### Retrieval Evaluation

```python
from relay.rag.evaluation import RetrievalEvaluator

evaluator = RetrievalEvaluator(
    metrics=["precision@k", "recall@k", "ndcg@k", "mrr"],
    k_values=[1, 3, 5, 10],
)

# Load evaluation dataset
test_cases = [
    {
        "query": "How to set up webhooks?",
        "relevant_doc_ids": ["doc_001", "doc_045", "doc_102"],
    },
    {
        "query": "Database connection pooling",
        "relevant_doc_ids": ["doc_023", "doc_067"],
    },
    # ... more test cases
]

results = evaluator.evaluate(
    retriever=retriever,
    test_cases=test_cases,
)

# Output:
# precision@5: 0.82
# recall@5:    0.91
# ndcg@5:      0.88
# mrr:         0.95
```

### End-to-End Evaluation

```python
from relay.rag.evaluation import RAGEvaluator

rag_eval = RAGEvaluator(
    metrics=["answer_relevance", "context_relevance", "faithfulness"],
    judge_model="gpt-4o",
)

test_qa = [
    {
        "question": "How do I configure rate limiting?",
        "expected_answer": "Add rate_limit to relay.yaml...",
        "context_doc_ids": ["doc_001"],
    },
]

results = rag_eval.evaluate(
    agent=rag_agent,
    test_cases=test_qa,
)

# Output:
# answer_relevance:   0.89
# context_relevance:  0.93
# faithfulness:       0.96
```

---

## Step 6: Production Deployment

```python
from relay.server import create_rag_app

app = create_rag_app(
    agent=rag_agent,
    store=store,
    cors_origins=["https://your-app.com"],
    rate_limit="100/minute",
    cache_ttl=300,
)

# Run with uvicorn
# uvicorn relay_app:app --host 0.0.0.0 --port 8000 --workers 4
```

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/query` | Submit a question |
| POST | `/query/stream` | Submit with SSE streaming |
| POST | `/ingest` | Add documents |
| GET | `/search` | Semantic search |
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

---

## Optimization Tips

### Chunking

- **Small chunks (256)**: Better precision, worse context
- **Large chunks (1024)**: Better context, worse precision
- **Sweet spot**: 512 with 64 overlap for most use cases

### Retrieval

- Enable **query rewriting** for ambiguous questions
- Use **hybrid search** (semantic + keyword) for better recall
- Apply **metadata filters** to narrow scope before embedding search
- Use **reranking** to improve final relevance ranking

### Generation

- Limit context to **top 5 chunks** to reduce noise
- Use **citation prompting** to ground responses
- Set **low temperature (0.1)** for factual answers
- Enable **streaming** for better UX

---

## Next Steps

- [Customer Support Tutorial](customer-support.md) — Multi-agent support system
- [Knowledge Base Tuning](../guides/knowledge-base.md) — Optimize chunking and retrieval
- [Evaluation Deep Dive](../guides/rag-evaluation.md) — Advanced evaluation techniques
