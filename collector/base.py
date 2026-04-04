from abc import ABC, abstractmethod
from typing import List
from sqlalchemy import select
import json
import logging
from datetime import datetime, timezone

from models.schema import ColumnMetadata, SchemaSnapshot, SourceType
from db.database import async_session, SchemaSnapshot as DbSchemaSnapshot

logger = logging.getLogger(__name__)

class BaseCollector(ABC):
    def __init__(self, source_id: str, source_type: SourceType):
        self.source_id = source_id
        self.source_type = source_type

    @abstractmethod
    async def fetch_schema(self) -> List[ColumnMetadata]:
        """Fetch the latest schema metadata from the source"""
        pass

    async def run(self):
        """Execute the collection logic"""
        try:
            columns = await self.fetch_schema()
            if not columns:
                logger.warning(f"No columns found for source {self.source_id}")
                return
            
            # Create snapshot object to utilize its logic
            snapshot = SchemaSnapshot(
                source_id=self.source_id,
                source_type=self.source_type,
                columns=columns
            )
            
            current_hash = snapshot.schema_hash
            raw_json = snapshot.schema_json
            
            async with async_session() as session:
                # Find the latest stored snapshot for this source
                query = select(DbSchemaSnapshot).where(
                    DbSchemaSnapshot.source_id == self.source_id
                ).order_by(DbSchemaSnapshot.snapshot_time.desc()).limit(1)
                
                result = await session.execute(query)
                latest_db_snapshot = result.scalars().first()
                
                if latest_db_snapshot and latest_db_snapshot.schema_hash == current_hash:
                    logger.info(f"Schema unchanged for {self.source_id}")
                    return
                
                # Schema has changed or it's the first time, store it
                logger.info(f"New schema detected for {self.source_id}, saving to DB.")
                # We save JSON string parsed back to dict, because SQLAlchemy JSON column expects dict/list
                new_db_snapshot = DbSchemaSnapshot(
                    source_id=self.source_id,
                    source_type=self.source_type.value,
                    snapshot_time=datetime.now(timezone.utc),
                    schema_json=json.loads(raw_json),
                    schema_hash=current_hash
                )
                session.add(new_db_snapshot)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error collecting schema for {self.source_id}: {e}", exc_info=True)
