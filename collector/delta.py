from typing import List

from models.schema import ColumnMetadata, SourceType
from collector.base import BaseCollector

class DeltaCollector(BaseCollector):
    def __init__(self, source_id: str, table_uri: str):
        super().__init__(source_id=source_id, source_type=SourceType.DELTA)
        self.table_uri = table_uri

    async def fetch_schema(self) -> List[ColumnMetadata]:
        try:
            from deltalake import DeltaTable
            dt = DeltaTable(self.table_uri)
            schema = dt.schema()
            columns = []
            
            for field in schema.fields:
                columns.append(
                    ColumnMetadata(
                        column_name=field.name,
                        data_type=str(field.type),
                        is_nullable=field.nullable
                    )
                )
            return columns
        except ImportError:
            raise ImportError("Please install deltalake library")
