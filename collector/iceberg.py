from typing import List

from models.schema import ColumnMetadata, SourceType
from collector.base import BaseCollector

class IcebergCollector(BaseCollector):
    def __init__(self, source_id: str, table_name: str, catalog_name: str = "default"):
        super().__init__(source_id=source_id, source_type=SourceType.ICEBERG)
        self.table_name = table_name
        self.catalog_name = catalog_name

    async def fetch_schema(self) -> List[ColumnMetadata]:
        try:
            from pyiceberg.catalog import load_catalog
            catalog = load_catalog(self.catalog_name)
            table = catalog.load_table(self.table_name)
            schema = table.schema()
            
            columns = []
            for field in schema.fields:
                columns.append(
                    ColumnMetadata(
                        column_name=field.name,
                        data_type=str(field.field_type),
                        is_nullable=not field.required
                    )
                )
            return columns
        except ImportError:
            raise ImportError("Please install pyiceberg library")
