import pyarrow.parquet as pq
import pyarrow.fs as fs
from typing import List

from models.schema import ColumnMetadata, SourceType
from collector.base import BaseCollector

class ParquetCollector(BaseCollector):
    def __init__(self, source_id: str, file_path_or_uri: str):
        super().__init__(source_id=source_id, source_type=SourceType.S3)
        self.file_path = file_path_or_uri

    async def fetch_schema(self) -> List[ColumnMetadata]:
        # Utilizing pyarrow.parquet.read_schema() to read only metadata
        # Pyarrow can handle s3 URIs natively if passed properly or local paths
        try:
            schema = pq.read_schema(self.file_path)
            columns = []
            
            for index, name in enumerate(schema.names):
                field = schema.field(index)
                columns.append(
                    ColumnMetadata(
                        column_name=name,
                        data_type=str(field.type),
                        is_nullable=field.nullable,
                        is_primary_key=False,  # Hard to infer from pure parquet
                        description=None
                    )
                )
            return columns
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Failed to read parquet schema: {e}")
            raise
