"""Store entity model.

A Store represents a data collection point where CSV files are uploaded,
processed through a pipeline, and consolidated into a single silver table.
"""

from datetime import datetime
from pydantic import BaseModel, Field


class RawFileRecord(BaseModel):
    """Record of an uploaded raw CSV file with its meta value.

    Attributes:
        filename: The stored filename (uuid_original.csv)
        meta_value: Value to inject into every row for the store's meta column
    """

    filename: str = Field(..., description="Stored raw filename")
    meta_value: str = Field(default="", description="Value for the store's meta column")


class Store(BaseModel):
    """Store entity for managing CSV uploads and processing pipeline.

    Attributes:
        id: Unique identifier for the store
        name: Human-readable name for the store
        pipeline: Ordered list of pipeline function names to apply
        columns: List of column names (set from first CSV upload)
        meta_column: Optional column name to inject into every row (set at store creation)
        raw_files: Records of uploaded raw CSV files with their meta values
        created_at: Timestamp when the store was created
    """

    id: str = Field(..., description="Unique identifier")
    name: str = Field(..., description="Store name")
    pipeline: list[str] = Field(default_factory=list, description="Pipeline function names")
    columns: list[str] = Field(default_factory=list, description="Column names from CSV")
    meta_column: str | None = Field(default=None, description="Meta column name added to every row")
    raw_files: list[RawFileRecord] = Field(default_factory=list, description="Raw file records with meta values")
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
