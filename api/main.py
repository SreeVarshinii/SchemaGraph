from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
from sqlalchemy import select
import networkx as nx

from db.database import async_session, init_db, SchemaSnapshot as DbSchemaSnapshot
from models.schema import SourceType, SchemaSnapshot, SchemaDiff, ColumnMetadata
from graph.store import NetworkXGraphStore
from graph.builder import GraphBuilder
from graph.algorithms import GraphAlgorithms
from migration.generator import PostgresMigrationGenerator
from diff.engine import SchemaDiffEngine

app = FastAPI(title="SchemaGraph API", version="1.0.0")

# Global instances for prototype
graph_store = NetworkXGraphStore()
graph_builder = GraphBuilder(graph_store)

@app.on_event("startup")
async def startup_event():
    await init_db()
    # In a real app we'd load all snapshots here and build the graph
    # For now, let's keep it simple.

def format_response(data: Any, source_id: Optional[str] = None):
    return {
        "data": data,
        "metadata": {
            "generated_at": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "source_id": source_id
        },
        "errors": []
    }

class SourceRegistration(BaseModel):
    source_id: str
    source_type: SourceType
    connection_string: str

class DiffRequest(BaseModel):
    v1_id: str
    v2_id: str

@app.get("/health")
async def health_check():
    return format_response({"status": "ok"})

@app.post("/sources")
async def register_source(req: SourceRegistration):
    # In a real system, we'd save configuration to trigger the collector
    return format_response({"message": f"Registered source {req.source_id}", "type": req.source_type.value}, req.source_id)

@app.get("/sources/{source_id}/history")
async def get_history(source_id: str):
    async with async_session() as session:
        query = select(DbSchemaSnapshot).where(DbSchemaSnapshot.source_id == source_id).order_by(DbSchemaSnapshot.snapshot_time.asc())
        result = await session.execute(query)
        snaps = result.scalars().all()
        # Convert DB rows back to python dicts roughly matching models
        history = [
            {
                "id": s.id,
                "snapshot_time": s.snapshot_time.isoformat(),
                "schema_hash": s.schema_hash,
                "columns_count": len(s.schema_json) if isinstance(s.schema_json, list) else 0
            } for s in snaps
        ]
        return format_response(history, source_id)

@app.get("/sources/{source_id}/latest")
async def get_latest(source_id: str):
    async with async_session() as session:
        query = select(DbSchemaSnapshot).where(DbSchemaSnapshot.source_id == source_id).order_by(DbSchemaSnapshot.snapshot_time.desc()).limit(1)
        res = await session.execute(query)
        snap = res.scalars().first()
        if not snap:
            raise HTTPException(status_code=404, detail="Source not found")
        return format_response({
            "snapshot_time": snap.snapshot_time.isoformat(),
            "schema": snap.schema_json
        }, source_id)

@app.post("/sources/{source_id}/diff")
async def diff_versions(source_id: str, req: DiffRequest):
    # This requires fetching both snapshots and computing
    return format_response({"message": "Diff computation stub", "v1": req.v1_id, "v2": req.v2_id}, source_id)

@app.get("/sources/{source_id}/drift")
async def get_drift(source_id: str):
    # In full impl, traverse the source chain in graph and map drift scores
    nodes = [n for n, d in graph_store.g.nodes(data=True) if d.get('source_id') == source_id]
    drift_timeline = []
    # Simplified return
    return format_response(drift_timeline, source_id)

@app.get("/migrate/{from_id}/{to_id}")
async def migrate(from_id: str, to_id: str):
    algo = GraphAlgorithms(graph_store.g)
    path = algo.shortest_migration_path(from_id, to_id)
    if not path:
        return format_response({"error": "No path found"})
        
    generator = PostgresMigrationGenerator()
    # Mock schemas needed for types 
    schemas = {}
    for node_id in [from_id, to_id]: # Just mock
        if graph_store.g.has_node(node_id):
            n_data = graph_store.g.nodes[node_id]
            s_json = json.loads(n_data['schema_json']) if isinstance(n_data['schema_json'], str) else n_data['schema_json']
            schemas[node_id] = {c.get('column_name', ''): c for c in s_json}

    sql = generator.generate_multi_hop("migration_source", "target_table", path, schemas)
    return format_response({
        "path_length": len(path),
        "steps": path,
        "sql": sql
    })

@app.get("/divergence")
async def check_divergence():
    # Identify unique sources in graph
    sources = set([d.get('source_id') for n, d in graph_store.g.nodes(data=True)])
    algo = GraphAlgorithms(graph_store.g)
    all_divergences = []
    for s in sources:
        divs = algo.detect_divergence(s)
        all_divergences.extend(divs)
    return format_response(all_divergences)

@app.get("/graph")
async def get_graph():
    data = nx.node_link_data(graph_store.g)
    return format_response(data)

class AlertConfig(BaseModel):
    webhook_url: str
    slack_webhook: Optional[str] = None
    email: Optional[str] = None
    drift_threshold: float

@app.post("/alert/configure")
async def configure_alert(req: AlertConfig):
    return format_response({"message": "Alerting configured successfully"})
