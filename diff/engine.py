from typing import List, Dict, Any
from models.schema import (
    SchemaSnapshot, 
    SchemaDiff, 
    ColumnMetadata, 
    TypeChange, 
    NullabilityChange, 
    RenamedColumn, 
    DriftClass
)

def classify_drift(score: float) -> DriftClass:
    if score == 0.0:
        return DriftClass.NO_CHANGE
    elif 0.0 < score < 0.3:
        return DriftClass.SAFE
    elif 0.3 <= score < 0.7:
        return DriftClass.WARNING
    else:
        return DriftClass.BREAKING

def is_type_widening(old_type: str, new_type: str) -> bool:
    # A simplified heuristic map for type widening
    old = old_type.lower()
    new = new_type.lower()
    widening_map = {
        'int': ['bigint', 'float', 'double', 'text', 'varchar'],
        'float': ['double', 'text', 'varchar'],
        'timestamp': ['text', 'varchar'],
        'date': ['timestamp', 'text', 'varchar'],
        'varchar': ['text'],
        'int32': ['int64', 'float64', 'string'],
        'float32': ['float64', 'string']
    }
    
    # Strip precision/length for simpler matching if needed, e.g., varchar(50) -> varchar
    old_base = old.split('(')[0]
    new_base = new.split('(')[0]
    
    return new_base in widening_map.get(old_base, [])

def is_type_narrowing(old_type: str, new_type: str) -> bool:
    # A simplified heuristic map for type narrowing
    old = old_type.lower()
    new = new_type.lower()
    narrowing_map = {
        'bigint': ['int', 'smallint'],
        'double': ['float', 'int'],
        'float': ['int'],
        'text': ['varchar', 'char'],
        'varchar': ['char'],
        'timestamp': ['date'],
        'int64': ['int32'],
        'float64': ['float32']
    }
    old_base = old.split('(')[0]
    new_base = new.split('(')[0]
    
    if old_base == 'varchar' and new_base == 'varchar':
        # check length
        try:
            old_len = int(old.split('(')[1].strip(')'))
            new_len = int(new.split('(')[1].strip(')'))
            return new_len < old_len
        except:
            pass

    return new_base in narrowing_map.get(old_base, [])

class SchemaDiffEngine:
    @staticmethod
    def _calculate_similarity(col1: ColumnMetadata, col2: ColumnMetadata) -> float:
        score = 0.0
        if col1.data_type == col2.data_type:
            score += 0.5
        if col1.cardinality is not None and col2.cardinality is not None:
            if col1.cardinality == col2.cardinality:
                score += 0.3
            else:
                diff = abs(col1.cardinality - col2.cardinality)
                score += max(0, 0.3 - (diff / max(col1.cardinality, col2.cardinality) * 0.3))
        if col1.min_value == col2.min_value and col1.min_value is not None:
            score += 0.1
        if col1.max_value == col2.max_value and col1.max_value is not None:
            score += 0.1
            
        return min(1.0, score)

    @classmethod
    def compute_diff(cls, snapshot_v_old: SchemaSnapshot, snapshot_v_new: SchemaSnapshot) -> SchemaDiff:
        old_cols = {c.column_name: c for c in snapshot_v_old.columns}
        new_cols = {c.column_name: c for c in snapshot_v_new.columns}

        old_names = set(old_cols.keys())
        new_names = set(new_cols.keys())

        potentially_added = new_names - old_names
        potentially_removed = old_names - new_names
        
        added_columns = list(potentially_added)
        removed_columns = list(potentially_removed)
        
        type_changes: List[TypeChange] = []
        nullability_changes: List[NullabilityChange] = []
        renamed_columns: List[RenamedColumn] = []

        drift_score = 0.0

        # Heuristic for Renamed columns
        # For every removed column, check if there's a highly similar added column
        renamed_mapped_new = set()
        renamed_mapped_old = set()
        
        for r_col in removed_columns:
            best_match = None
            best_score = 0.0
            
            for a_col in added_columns:
                if a_col in renamed_mapped_new:
                    continue
                score = cls._calculate_similarity(old_cols[r_col], new_cols[a_col])
                if score > 0.6:  # Threshold for rename
                    if score > best_score:
                        best_score = score
                        best_match = a_col
            
            if best_match:
                renamed_columns.append(RenamedColumn(old_name=r_col, new_name=best_match, confidence_score=best_score))
                renamed_mapped_new.add(best_match)
                renamed_mapped_old.add(r_col)
                drift_score += 0.8 * (1.0 - best_score)

        # Update actual added/removed based on rename findings
        actual_added = [c for c in added_columns if c not in renamed_mapped_new]
        actual_removed = [c for c in removed_columns if c not in renamed_mapped_old]

        for a_col in actual_added:
            if new_cols[a_col].is_nullable:
                drift_score += 0.1
            else:
                drift_score += 0.5

        for r_col in actual_removed:
            drift_score += 0.9

        # Check existing columns for type or nullability changes
        common_cols = old_names.intersection(new_names)
        
        for c in common_cols:
            old_c = old_cols[c]
            new_c = new_cols[c]
            
            if old_c.data_type != new_c.data_type:
                type_changes.append(TypeChange(column=c, old_type=old_c.data_type, new_type=new_c.data_type))
                if is_type_widening(old_c.data_type, new_c.data_type):
                    drift_score += 0.2
                elif is_type_narrowing(old_c.data_type, new_c.data_type):
                    drift_score += 0.9
                else:
                    # Generic type change
                    drift_score += 0.5

            if old_c.is_nullable != new_c.is_nullable:
                nullability_changes.append(NullabilityChange(column=c, old_nullable=old_c.is_nullable, new_nullable=new_c.is_nullable))
                drift_score += 0.4

        # Let's not forget renames can also have nullability/type changes but usually rename logic covers drift score.
        # But for correctness, we might log them, but the prompt doesn't explicitly mention type changes on renamed.

        # Round drift score to avoid unseemly floating point dust
        drift_score = round(drift_score, 4)

        return SchemaDiff(
            added_columns=actual_added,
            removed_columns=actual_removed,
            type_changes=type_changes,
            nullability_changes=nullability_changes,
            renamed_columns=renamed_columns,
            drift_score=drift_score,
            drift_class=classify_drift(drift_score)
        )
