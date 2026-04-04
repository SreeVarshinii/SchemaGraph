from typing import List
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

from models.schema import ColumnMetadata, SourceType
from collector.base import BaseCollector

class PostgresCollector(BaseCollector):
    def __init__(self, source_id: str, db_url: str, schema: str, table: str):
        super().__init__(source_id=source_id, source_type=SourceType.POSTGRES)
        self.db_url = db_url
        self.schema = schema
        self.table = table

    async def fetch_schema(self) -> List[ColumnMetadata]:
        engine = create_async_engine(self.db_url)
        columns = []
        try:
            async with engine.connect() as conn:
                query = text("""
                    SELECT column_name, data_type, is_nullable
                    FROM information_schema.columns 
                    WHERE table_schema = :schema AND table_name = :table
                    ORDER BY ordinal_position;
                """)
                result = await conn.execute(query, {"schema": self.schema, "table": self.table})
                rows = result.fetchall()
                
                for row in rows:
                    col_name = row[0]
                    data_type = row[1]
                    is_nullable = True if row[2] == 'YES' else False
                    
                    columns.append(
                        ColumnMetadata(
                            column_name=col_name,
                            data_type=data_type,
                            is_nullable=is_nullable
                        )
                    )
        finally:
            await engine.dispose()
        return columns
