from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
import hashlib
import json

from pydantic import BaseModel, Field, field_validator, model_validator


class SourceType(str, Enum):
    KAFKA = "kafka"
    S3 = "s3"
    POSTGRES = "postgres"
    DELTA = "delta"
    ICEBERG = "iceberg"
    DBT = "dbt"

class DriftClass(str, Enum):
    NO_CHANGE = "NO_CHANGE"
    SAFE = "SAFE"
    WARNING = "WARNING"
    BREAKING = "BREAKING"

# -----------------------------------------------------------------------------
# Metadata Collection Layer Models
# -----------------------------------------------------------------------------

class ColumnMetadata(BaseModel):
    column_name: str
    data_type: str
    is_nullable: bool = True
    is_primary_key: bool = False
    cardinality: Optional[int] = None
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    description: Optional[str] = None


class SchemaSnapshot(BaseModel):
    source_id: str
    source_type: SourceType
    snapshot_time: datetime = Field(default_factory=datetime.utcnow)
    columns: List[ColumnMetadata]
    
    @property
    def schema_json(self) -> str:
        # Dump to JSON with sorted keys for consistency
        return json.dumps([c.model_dump() for c in self.columns], sort_keys=True)

    @property
    def schema_hash(self) -> str:
        # SHA256 of the schema_json
        return hashlib.sha256(self.schema_json.encode('utf-8')).hexdigest()

# -----------------------------------------------------------------------------
# Diff Engine Models
# -----------------------------------------------------------------------------

class TypeChange(BaseModel):
    column: str
    old_type: str
    new_type: str

class NullabilityChange(BaseModel):
    column: str
    old_nullable: bool
    new_nullable: bool

class RenamedColumn(BaseModel):
    old_name: str
    new_name: str
    confidence_score: float

class SchemaDiff(BaseModel):
    added_columns: List[str] = Field(default_factory=list)
    removed_columns: List[str] = Field(default_factory=list)
    type_changes: List[TypeChange] = Field(default_factory=list)
    nullability_changes: List[NullabilityChange] = Field(default_factory=list)
    renamed_columns: List[RenamedColumn] = Field(default_factory=list)
    
    drift_score: float = 0.0
    drift_class: DriftClass = DriftClass.NO_CHANGE

# -----------------------------------------------------------------------------
# Graph Models
# -----------------------------------------------------------------------------

class GraphNode(BaseModel):
    node_id: str
    source_id: str
    source_type: SourceType
    snapshot_time: datetime
    schema_json: str
    schema_hash: str
    column_count: int
    version_number: int

    @model_validator(mode='before')
    @classmethod
    def generate_node_id(cls, values: dict) -> dict:
        if values.get('node_id'):
            return values
        # SHA256 of (source_id + snapshot_time)
        source_id = values.get('source_id', '')
        snapshot_time = values.get('snapshot_time')
        if snapshot_time:
            if isinstance(snapshot_time, datetime):
                time_str = snapshot_time.isoformat()
            else:
                time_str = str(snapshot_time)
            unique_str = f"{source_id}_{time_str}"
            values['node_id'] = hashlib.sha256(unique_str.encode('utf-8')).hexdigest()
        else:
            values['node_id'] = ""
        return values


class GraphEdge(BaseModel):
    edge_id: str
    source_node_id: str
    target_node_id: str
    drift_score: float
    drift_class: DriftClass
    
    # Store JSON strings or lists of dicts
    added_columns: List[str] = Field(default_factory=list)
    removed_columns: List[str] = Field(default_factory=list)
    type_changes: List[Dict[str, Any]] = Field(default_factory=list)
    renamed_columns: List[Dict[str, Any]] = Field(default_factory=list)
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)
