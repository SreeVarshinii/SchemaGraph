# SchemaGraph

SchemaGraph is an advanced metadata-driven schema drift detection, tracking, visualization, and auto-resolution system built dynamically on top of versioned Graph persistence layers. 

SchemaGraph purely orchestrates and audits database operations and metadata schema schemas across enterprise organizations without ever needing to read live raw row data natively enforcing zero-trust data safety schemas.

## Key Features

- **Omni-channel Metadata Collection Layer**: Seamlessly binds to external metadata APIs collecting precise column distributions spanning `pyarrow` (S3/Parquet File System), `confluent_kafka` schemas, native `information_schema` integrations dynamically extracted directly from PostgreSQL nodes, alongside full decoupled native integration into **Apache Iceberg**, **DeltaLake** and **dbt manifest** models natively.
- **Drift Scoring Diff Engine**: Dynamically calculates precise structural transitions dynamically scoring +0.9 weights scaling to breaking alterations natively classifying schemas into `SAFE`, `WARNING`, and `BREAKING` bounds mapping precise confidence-intervals mathematically scaling renaming detection heuristic correlations out of the box dynamically.
- **Graph Backed DAG Persistence Lifecycle**: All models bind directly into complex continuous Neo4j graphs allowing infinite horizontal scaling seamlessly capturing independent parallel repository chains mapping deterministic branching and forks utilizing complex path algorithms mathematically measuring Least Common Ancestors and path divergencies across fragmented branches efficiently natively.
- **Multi-Hop Algorithmic Routing**: Utilizes Graph theory Dijkstra algorithms executing shortest migration DDL paths minimizing destructive queries mapping purely dynamically rendered transaction-safe PostgreSQL representations instantly rolling out natively binding safety logic constraints dynamically.
- **Microservice FastAPI Architecture integrated w/ Alert Pipelines**: Deploy independent components asynchronously connecting seamlessly natively parsing Slack webhooks, direct SMTP pipelines, PagerDuty endpoints or CI/CD deployments directly breaking unsafe isolated deployments blocking destructive migrations natively automatically.

## Project Architecture

```
schemagraph/
├── api/                   # FastAPI Endpoints and routes orchestrating dependencies
├── alerting/              # Incident management tracking alerting deployments
├── collector/             # Extraction logic scaling metadata bindings (Kafka, S3, dbt, etc)
├── db/                    # Core PostgreSQL deduplication snapshots caching representations
├── diff/                  # Precision comparison engine modeling mathematical heuristics
├── graph/                 # NetworkX logical prototypes mapping direct Neo4j migrations natively
├── migration/             # SQL Dialect generators
├── models/                # Pydantic V2 structural definitions and typing configurations
└── tests/                 # Core logic mathematical testing engines
```

## Getting Started

### Prerequisites
- Docker & Docker Compose
- Python 3.11+

### Local Docker Orchestration

The easiest way to initialize the platform locally mapping standard integrations is immediately orchestrating via docker-compose:

```bash
docker-compose up --build
```
This single command instantiates:
1. Native dedicated backend Postgres instances.
2. A full scale persistent Neo4j execution environment mapped natively binding volumes directly.
3. The centralized `FastAPI` endpoint architecture.
4. Independent background collector processes continuously snapshotting connections.

### Local Development Flow

To develop models and write components natively outside docker containers:

1. **Setup dedicated Virtual Environment**:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. **Run Tests isolated from databases**:
```bash
PYTHONPATH=. pytest tests/
```

## Core API Interfaces

- `POST /sources`: Connect and authorize secure target collectors scaling domains.
- `GET /sources/{source_id}/history`: Exposes time-series structural graph iterations natively spanning iterations directly.
- `GET /sources/{source_id}/drift`: Generates analytical time-series scaling metrics natively defining total schema transitions dynamically spanning deployments.
- `GET /migrate/{from_id}/{to_id}`: Outputs completely optimized DAG paths generating safe multi-hop cascading DDL Postgres structural implementations matching versions correctly natively.
- `GET /divergence`: Scans global nodes instantly extracting fractured decoupled isolated environments demanding active mitigation logic.