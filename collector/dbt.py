from typing import List
import json
import os

from models.schema import ColumnMetadata, SourceType
from collector.base import BaseCollector

class DbtCollector(BaseCollector):
    def __init__(self, source_id: str, manifest_path: str, catalog_path: str):
        super().__init__(source_id=source_id, source_type=SourceType.DBT)
        self.manifest_path = manifest_path
        self.catalog_path = catalog_path

    async def fetch_schema(self) -> List[ColumnMetadata]:
        if not os.path.exists(self.manifest_path) or not os.path.exists(self.catalog_path):
            return []
            
        columns = []
        with open(self.catalog_path, 'r') as f:
            catalog = json.load(f)
            
        with open(self.manifest_path, 'r') as f:
            manifest = json.load(f)
            
        nodes = catalog.get("nodes", {})
        # Simplified: we look for the node matching source_id (e.g. model.jaffle_shop.customers)
        if self.source_id in nodes:
            node_data = nodes[self.source_id]
            cols = node_data.get("columns", {})
            for col_name, col_data in cols.items():
                data_type = col_data.get("type", "TEXT")
                # DBT catalog might not carry accurate nullability out of the box without DB hits
                columns.append(
                    ColumnMetadata(
                        column_name=col_name,
                        data_type=data_type,
                        description=col_data.get("comment", "")
                    )
                )
        return columns
