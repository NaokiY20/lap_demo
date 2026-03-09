"""View entity model.

A View represents a joined table created from Store tables or other Views.
Views can be typed (normal or timeseries) for different visualization options.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class ViewType(str, Enum):
    """Types of views for different visualization support."""

    NORMAL = "normal"
    TIMESERIES = "timeseries"


class TableReference(BaseModel):
    """Reference to a source table (Store or View)."""

    type: str = Field(..., description="'store' or 'view'")
    id: str = Field(..., description="ID of the referenced table")


class JoinSource(BaseModel):
    """Information about the join operation that created this view."""

    left: TableReference = Field(..., description="Left table reference")
    right: TableReference = Field(..., description="Right table reference")
    left_key: str = Field(..., description="Join key column from left table")
    right_key: str = Field(..., description="Join key column from right table")


class View(BaseModel):
    """View entity for managing joined tables.

    Attributes:
        id: Unique identifier for the view
        name: Human-readable name for the view
        view_type: Type of view (normal or timeseries)
        timestamp_column: Column to use as timestamp (required for timeseries)
        source: Information about the join operation
        columns: List of column names in the resulting table
        created_at: Timestamp when the view was created
    """

    id: str = Field(..., description="Unique identifier")
    name: str = Field(..., description="View name")
    view_type: ViewType = Field(default=ViewType.NORMAL, description="View type")
    timestamp_column: Optional[str] = Field(None, description="Timestamp column for timeseries")
    source: JoinSource = Field(..., description="Join source information")
    columns: list[str] = Field(default_factory=list, description="Column names")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")

    def model_dump_for_save(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        data = self.model_dump()
        data["created_at"] = self.created_at.isoformat()
        data["view_type"] = self.view_type.value
        return data

    @classmethod
    def from_saved(cls, data: dict) -> "View":
        """Create instance from saved JSON data."""
        if isinstance(data.get("created_at"), str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if isinstance(data.get("view_type"), str):
            data["view_type"] = ViewType(data["view_type"])
        return cls(**data)
