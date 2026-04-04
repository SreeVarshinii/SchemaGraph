from typing import List
import httpx

from models.schema import ColumnMetadata, SourceType
from collector.base import BaseCollector

class KafkaCollector(BaseCollector):
    def __init__(self, source_id: str, registry_url: str, subject: str):
        super().__init__(source_id=source_id, source_type=SourceType.KAFKA)
        self.registry_url = registry_url
        self.subject = subject

    async def fetch_schema(self) -> List[ColumnMetadata]:
        # Utilizing Schema Registry REST API
        # GET /subjects/{subject}/versions/latest
        url = f"{self.registry_url}/subjects/{self.subject}/versions/latest"
        columns = []
        
        async with httpx.AsyncClient() as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
            
            # The schema string is returned in 'schema' key, usually AVRO or JSON Schema
            schema_str = data.get("schema", "{}")
            import json
            try:
                schema_dict = json.loads(schema_str)
                # Avro schema parsing (simplified)
                if schema_dict.get("type") == "record":
                    fields = schema_dict.get("fields", [])
                    for f in fields:
                        f_type = f.get("type", "string")
                        is_nullable = False
                        if isinstance(f_type, list) and "null" in f_type:
                            is_nullable = True
                            f_type = [t for t in f_type if t != "null"][0]
                            
                        columns.append(
                            ColumnMetadata(
                                column_name=f.get("name"),
                                data_type=str(f_type),
                                is_nullable=is_nullable
                            )
                        )
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"Failed to parse Kafka schema for {self.subject}: {e}")
                
        return columns
