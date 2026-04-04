from datetime import datetime
import pytest

from models.schema import SchemaSnapshot, ColumnMetadata, SourceType, DriftClass
from diff.engine import SchemaDiffEngine

def get_base_snapshot():
    return SchemaSnapshot(
        source_id="test_db",
        source_type=SourceType.POSTGRES,
        columns=[
            ColumnMetadata(column_name="id", data_type="int", is_nullable=False, is_primary_key=True),
            ColumnMetadata(column_name="name", data_type="varchar(50)", is_nullable=True),
            ColumnMetadata(column_name="active", data_type="boolean", is_nullable=False)
        ]
    )

def test_no_change_diff():
    s1 = get_base_snapshot()
    s2 = get_base_snapshot()
    
    diff = SchemaDiffEngine.compute_diff(s1, s2)
    
    assert diff.drift_class == DriftClass.NO_CHANGE
    assert diff.drift_score == 0.0
    assert len(diff.added_columns) == 0
    assert len(diff.removed_columns) == 0

def test_added_column():
    s1 = get_base_snapshot()
    s2 = get_base_snapshot()
    s2.columns.append(ColumnMetadata(column_name="email", data_type="varchar", is_nullable=True))
    
    diff = SchemaDiffEngine.compute_diff(s1, s2)
    
    assert "email" in diff.added_columns
    assert diff.drift_score == 0.1  # added nullable
    assert diff.drift_class == DriftClass.SAFE

def test_added_non_nullable_column():
    s1 = get_base_snapshot()
    s2 = get_base_snapshot()
    s2.columns.append(ColumnMetadata(column_name="created_at", data_type="timestamp", is_nullable=False))
    
    diff = SchemaDiffEngine.compute_diff(s1, s2)
    
    assert diff.drift_score == 0.5  # added non-nullable
    assert diff.drift_class == DriftClass.WARNING

def test_removed_column():
    s1 = get_base_snapshot()
    s2 = get_base_snapshot()
    s2.columns.pop(1) # remove "name"
    
    diff = SchemaDiffEngine.compute_diff(s1, s2)
    
    assert "name" in diff.removed_columns
    assert diff.drift_score == 0.9  # removed
    assert diff.drift_class == DriftClass.BREAKING

def test_type_widening():
    s1 = get_base_snapshot()
    s2 = get_base_snapshot()
    s2.columns[0].data_type = "bigint" # id: int -> bigint
    
    diff = SchemaDiffEngine.compute_diff(s1, s2)
    
    assert len(diff.type_changes) == 1
    assert diff.drift_score == 0.2
    assert diff.drift_class == DriftClass.SAFE

def test_type_narrowing():
    s1 = get_base_snapshot()
    s2 = get_base_snapshot()
    # Let's say we had a float column and turned it into int
    s1.columns.append(ColumnMetadata(column_name="amount", data_type="float", is_nullable=True))
    s2.columns.append(ColumnMetadata(column_name="amount", data_type="int", is_nullable=True))
    
    diff = SchemaDiffEngine.compute_diff(s1, s2)
    
    assert len(diff.type_changes) == 1
    assert diff.drift_score == 0.9
    assert diff.drift_class == DriftClass.BREAKING

def test_rename_heuristic():
    s1 = get_base_snapshot()
    s2 = get_base_snapshot()
    
    # "name" -> "full_name"
    # Keep same data type
    s1.columns[1] = ColumnMetadata(column_name="name", data_type="varchar(50)", is_nullable=True, cardinality=100)
    s2.columns[1] = ColumnMetadata(column_name="full_name", data_type="varchar(50)", is_nullable=True, cardinality=100)
    
    diff = SchemaDiffEngine.compute_diff(s1, s2)
    
    assert len(diff.renamed_columns) == 1
    assert diff.renamed_columns[0].old_name == "name"
    assert diff.renamed_columns[0].new_name == "full_name"
    # Similarity should be high. Type matches (0.5), cardinality matches (0.3). Total 0.8.
    # Drift = 0.8 * (1.0 - confidence) = 0.8 * (1.0 - 0.8) = 0.16
    assert diff.drift_score == pytest.approx(0.16, 0.01)
    assert diff.drift_class == DriftClass.SAFE
