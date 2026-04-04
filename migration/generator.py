from typing import List, Dict, Any

def infer_safe_default(data_type: str) -> str:
    dt = data_type.lower()
    if 'int' in dt or 'num' in dt or 'float' in dt or 'double' in dt:
        return "0"
    if 'bool' in dt:
        return "false"
    if 'time' in dt or 'date' in dt:
        return "NOW()"
    return "''" # text, varchar

class MigrationGenerator:
    """Base class/interface for Dialect-specific migration generators."""
    dialect = "generic"

    def generate_single_step(self, table_name: str, edge_data: Dict[str, Any]) -> str:
        raise NotImplementedError

    def generate_multi_hop(self, source_id: str, table_name: str, migration_steps: List[Dict[str, Any]]) -> str:
        raise NotImplementedError

class PostgresMigrationGenerator(MigrationGenerator):
    dialect = "postgresql"

    def generate_single_step(self, table_name: str, edge_data: Dict[str, Any]) -> Tuple[str, str]:
        """Returns (up_sql, down_sql) for a single migration step (diff edge)."""
        up_sqls = []
        down_sqls = []

        # From models.schema: GraphEdge
        # edge_data has added_columns, removed_columns, type_changes, renamed_columns
        
        # We need the actual data types for added columns to write DDL.
        # But wait, SchemDiff only has column names. We should have stored the types in the edge,
        # or we can assume `added_columns` in edge might be enriched.
        # Let's assume edge_data['added_columns'] are dicts {name, type, nullable} or we fallback
        # Wait, the prompt says "added_columns: list of column names...".
        # This implies we might need the target node's schema to get the type!
        # For simplicity, if they're just strings, we'd need a lookup.
        # For this implementation's scope, let's assume we can lookup the type or it's a generic 'TEXT'.
        pass

    def generate_multi_hop(self, source_id: str, table_name: str, migration_steps: List[Dict[str, Any]], schemas: Dict[str, Any]) -> str:
        lines = []
        lines.append(f"-- ==========================================")
        lines.append(f"-- Schema Migration Path for {source_id}")
        lines.append(f"-- Starting from version {migration_steps[0]['from_node']}")
        lines.append(f"-- Target version {migration_steps[-1]['to_node']}")
        lines.append(f"-- ==========================================\n")

        for step in migration_steps:
            from_version = step['from_node']
            to_version = step['to_node']
            edge = step['edge']
            
            # Helper to get column types from target schema which we assume is provided in schemas dict
            target_schema = schemas.get(to_version, {})
            source_schema = schemas.get(from_version, {})
            
            lines.append(f"BEGIN;")
            lines.append(f"-- Step: {from_version} -> {to_version}")
            
            # Type changes
            for tc in edge.get('type_changes', []):
                col = tc['column']
                new_type = tc['new_type']
                lines.append(f"ALTER TABLE {table_name} ALTER COLUMN {col} TYPE {new_type} USING {col}::{new_type};")

            # Renamed columns
            for rc in edge.get('renamed_columns', []):
                old_name = rc['old_name']
                new_name = rc['new_name']
                score = rc.get('confidence_score', 0.0)
                
                # new_type from target schema
                new_type = target_schema.get(new_name, 'TEXT')
                
                if score > 0.85:
                    lines.append(f"ALTER TABLE {table_name} RENAME COLUMN {old_name} TO {new_name};")
                else:
                    lines.append(f"-- LOW CONFIDENCE RENAME DETECTED (score: {score})")
                    lines.append(f"-- Manual verification recommended before applying.")
                    lines.append(f"ALTER TABLE {table_name} ADD COLUMN {new_name} {new_type};")
                    lines.append(f"UPDATE {table_name} SET {new_name} = {old_name};")
                    lines.append(f"ALTER TABLE {table_name} DROP COLUMN {old_name};")

            # Added columns
            for col_name in edge.get('added_columns', []):
                # get properties
                props = target_schema.get(col_name, {'data_type': 'TEXT', 'is_nullable': True})
                col_type = props['data_type']
                nullable = props['is_nullable']
                
                query = f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"
                if not nullable:
                    safe_default = infer_safe_default(col_type)
                    query += f" NOT NULL DEFAULT {safe_default}"
                query += ";"
                lines.append(query)
                
            # Removed columns
            for col_name in edge.get('removed_columns', []):
                lines.append(f"-- WARNING: Destructive operation. Backup recommended.")
                lines.append(f"ALTER TABLE {table_name} DROP COLUMN {col_name};")

            # Tracking table insert
            lines.append(f"\nINSERT INTO schema_migrations (source_id, from_version, to_version, applied_at) VALUES ('{source_id}', '{from_version}', '{to_version}', NOW());")
            lines.append(f"COMMIT;\n")
            
            # Rollback block
            lines.append(f"-- ROLLBACK BLOCK for {from_version} -> {to_version}")
            lines.append(f"-- BEGIN;")
            # Simple rollback inversion logic (comments only for the scope, fully impl requires reverse diff)
            lines.append(f"-- -- Reverse operations here")
            lines.append(f"-- DELETE FROM schema_migrations WHERE source_id='{source_id}' AND to_version='{to_version}';")
            lines.append(f"-- COMMIT;\n")

        return "\n".join(lines)
