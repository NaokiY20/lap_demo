"""Store entity model.

A Store represents a data collection point where CSV files are uploaded,
processed through a pipeline, and consolidated into a single silver table.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Store(BaseModel):
    """Store entity for managing CSV uploads and processing pipeline.

    Attributes:
        id: Unique identifier for the store
        name: Human-readable name for the store
        pipeline: Ordered list of pipeline function names to apply
        columns: List of column names (set from first CSV upload)
        created_at: Timestamp when the store was created
    """

    id: str = Field(..., description="Unique identifier")
    name: str = Field(..., description="Store name")
    pipeline: list[str] = Field(default_factory=list, description="Pipeline function names")
    columns: list[str] = Field(default_factory=list, description="Column names from CSV")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")

    def model_dump_for_save(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        data = self.model_dump()
        data["created_at"] = self.created_at.isoformat()
        return data

    @classmethod
    def from_saved(cls, data: dict) -> "Store":
        """Create instance from saved JSON data."""
        if isinstance(data.get("created_at"), str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        return cls(**data)
