"""View service for managing View entities and joined tables."""

import json
import shutil
import uuid
from pathlib import Path

import pandas as pd

from app.config import VIEWS_DIR
from app.models import View, ViewType, JoinSource, TableReference
from app.services.store_service import StoreService
from app.utils import read_parquet, write_parquet


class ViewService:
    """Service for managing View entities and their joined tables."""

    def __init__(self) -> None:
        """Initialize the view service."""
        VIEWS_DIR.mkdir(parents=True, exist_ok=True)
        self._store_service = StoreService()

    def _get_view_dir(self, view_id: str) -> Path:
        """Get the directory path for a view."""
        return VIEWS_DIR / view_id

    def _get_meta_path(self, view_id: str) -> Path:
        """Get the metadata file path for a view."""
        return self._get_view_dir(view_id) / "meta.json"

    def _get_table_path(self, view_id: str) -> Path:
        """Get the table path for a view."""
        return self._get_view_dir(view_id) / "table.parquet"

    def _save_meta(self, view: View) -> None:
        """Save view metadata to JSON file."""
        meta_path = self._get_meta_path(view.id)
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(view.model_dump_for_save(), f, ensure_ascii=False, indent=2)

    def get_view(self, view_id: str) -> View | None:
        """Get a view by ID.

        Args:
            view_id: The view ID to look up

        Returns:
            The View if found, None otherwise
        """
        meta_path = self._get_meta_path(view_id)
        if not meta_path.exists():
            return None

        with open(meta_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return View.from_saved(data)

    def list_views(self) -> list[View]:
        """List all views.

        Returns:
            List of all View entities
        """
        views = []
        if not VIEWS_DIR.exists():
            return views

        for view_dir in VIEWS_DIR.iterdir():
            if view_dir.is_dir():
                view = self.get_view(view_dir.name)
                if view:
                    views.append(view)

        return sorted(views, key=lambda v: v.created_at, reverse=True)

    def get_table_for_reference(self, ref: TableReference) -> pd.DataFrame | None:
        """Get a table for a table reference.

        Args:
            ref: TableReference pointing to a store or view

        Returns:
            DataFrame containing the table, or None if not found
        """
        if ref.type == "store":
            return self._store_service.get_table(ref.id)
        elif ref.type == "view":
            return self.get_table(ref.id)
        return None

    def get_columns_for_reference(self, ref_type: str, ref_id: str) -> list[str]:
        """Get columns for a table reference.

        Args:
            ref_type: 'store' or 'view'
            ref_id: ID of the store or view

        Returns:
            List of column names
        """
        if ref_type == "store":
            return self._store_service.get_columns(ref_id)
        elif ref_type == "view":
            view = self.get_view(ref_id)
            return view.columns if view else []
        return []

    def create_view(
        self,
        name: str,
        left_type: str,
        left_id: str,
        left_key: str,
        right_type: str,
        right_id: str,
        right_key: str,
        view_type: ViewType,
        timestamp_column: str | None = None,
    ) -> tuple[View | None, str]:
        """Create a new view by joining two tables.

        Args:
            name: Human-readable name for the view
            left_type: Type of left table ('store' or 'view')
            left_id: ID of left table
            left_key: Join key column from left table
            right_type: Type of right table ('store' or 'view')
            right_id: ID of right table
            right_key: Join key column from right table
            view_type: Type of the view (normal or timeseries)
            timestamp_column: Column to use as timestamp (required for timeseries)

        Returns:
            Tuple of (View or None, message)
        """
        # Validate timeseries requirement
        if view_type == ViewType.TIMESERIES and not timestamp_column:
            return None, "Timestamp column is required for timeseries views"

        # Get source tables
        left_ref = TableReference(type=left_type, id=left_id)
        right_ref = TableReference(type=right_type, id=right_id)

        left_df = self.get_table_for_reference(left_ref)
        right_df = self.get_table_for_reference(right_ref)

        if left_df is None:
            return None, f"Left table not found: {left_type}/{left_id}"
        if right_df is None:
            return None, f"Right table not found: {right_type}/{right_id}"

        # Validate join keys
        if left_key not in left_df.columns:
            return None, f"Left join key not found: {left_key}"
        if right_key not in right_df.columns:
            return None, f"Right join key not found: {right_key}"

        try:
            # Perform outer join
            # Add suffix to avoid column name conflicts
            joined_df = pd.merge(
                left_df,
                right_df,
                left_on=left_key,
                right_on=right_key,
                how="outer",
                suffixes=("", "_right"),
            )

            # Validate timestamp column exists in result
            if view_type == ViewType.TIMESERIES:
                if timestamp_column not in joined_df.columns:
                    return None, f"Timestamp column not found in joined result: {timestamp_column}"

            # Create view
            view_id = str(uuid.uuid4())
            source = JoinSource(
                left=left_ref,
                right=right_ref,
                left_key=left_key,
                right_key=right_key,
            )

            view = View(
                id=view_id,
                name=name,
                view_type=view_type,
                timestamp_column=timestamp_column,
                source=source,
                columns=list(joined_df.columns),
            )

            # Create directory and save
            view_dir = self._get_view_dir(view_id)
            view_dir.mkdir(parents=True, exist_ok=True)

            self._save_meta(view)
            write_parquet(joined_df, self._get_table_path(view_id))

            return view, f"Successfully created view: {name}"

        except Exception as e:
            return None, f"Error creating view: {str(e)}"

    def get_table(self, view_id: str) -> pd.DataFrame | None:
        """Get the table for a view.

        Args:
            view_id: The view ID

        Returns:
            DataFrame containing the view table, or None if not found
        """
        table_path = self._get_table_path(view_id)
        if not table_path.exists():
            return None

        return read_parquet(table_path)

    def delete_view(self, view_id: str) -> bool:
        """Delete a view and its data.

        Args:
            view_id: The view ID to delete

        Returns:
            True if deleted successfully, False otherwise
        """
        view_dir = self._get_view_dir(view_id)
        if not view_dir.exists():
            return False

        shutil.rmtree(view_dir)
        return True

    def get_all_tables(self) -> list[tuple[str, str, str]]:
        """Get all available tables (stores and views).

        Returns:
            List of tuples (type, id, name) for each table
        """
        tables = []

        # Add stores
        for store in self._store_service.list_stores():
            if store.columns:  # Only include stores with data
                tables.append(("store", store.id, f"[Store] {store.name}"))

        # Add views
        for view in self.list_views():
            tables.append(("view", view.id, f"[View] {view.name}"))

        return tables

    def list_timeseries_views(self) -> list[View]:
        """List all timeseries type views.

        Returns:
            List of View entities with timeseries type
        """
        return [v for v in self.list_views() if v.view_type == ViewType.TIMESERIES]
