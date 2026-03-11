"""Store service for managing Store entities and their data."""

import json
import shutil
import uuid
from pathlib import Path

import pandas as pd

from app.config import STORES_DIR
from app.models import Store
from app.models.store import RawFileRecord
from app.services.pipeline_service import PipelineService
from app.utils import read_parquet, write_parquet, read_csv


class StoreService:
    """Service for managing Store entities and their associated data."""

    def __init__(self) -> None:
        """Initialize the store service."""
        STORES_DIR.mkdir(parents=True, exist_ok=True)

    def _get_store_dir(self, store_id: str) -> Path:
        """Get the directory path for a store."""
        return STORES_DIR / store_id

    def _get_meta_path(self, store_id: str) -> Path:
        """Get the metadata file path for a store."""
        return self._get_store_dir(store_id) / "meta.json"

    def _get_raw_dir(self, store_id: str) -> Path:
        """Get the raw CSV directory for a store."""
        return self._get_store_dir(store_id) / "raw"

    def _get_table_path(self, store_id: str) -> Path:
        """Get the silver table path for a store."""
        return self._get_store_dir(store_id) / "table.parquet"

    def create_store(
        self, name: str, pipeline: list[str] | None = None, meta_column: str | None = None
    ) -> Store:
        """Create a new store.

        Args:
            name: Human-readable name for the store
            pipeline: Optional list of pipeline function names
            meta_column: Optional column name to inject into every uploaded row

        Returns:
            The created Store entity
        """
        store_id = str(uuid.uuid4())
        store = Store(
            id=store_id,
            name=name,
            pipeline=pipeline or [],
            meta_column=meta_column or None,
        )

        # Create directories
        store_dir = self._get_store_dir(store_id)
        store_dir.mkdir(parents=True, exist_ok=True)
        self._get_raw_dir(store_id).mkdir(exist_ok=True)

        # Save metadata
        self._save_meta(store)

        return store

    def _save_meta(self, store: Store) -> None:
        """Save store metadata to JSON file."""
        meta_path = self._get_meta_path(store.id)
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(store.model_dump_for_save(), f, ensure_ascii=False, indent=2)

    def get_store(self, store_id: str) -> Store | None:
        """Get a store by ID.

        Args:
            store_id: The store ID to look up

        Returns:
            The Store if found, None otherwise
        """
        meta_path = self._get_meta_path(store_id)
        if not meta_path.exists():
            return None

        with open(meta_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return Store.from_saved(data)

    def list_stores(self) -> list[Store]:
        """List all stores.

        Returns:
            List of all Store entities
        """
        stores = []
        if not STORES_DIR.exists():
            return stores

        for store_dir in STORES_DIR.iterdir():
            if store_dir.is_dir():
                store = self.get_store(store_dir.name)
                if store:
                    stores.append(store)

        return sorted(stores, key=lambda s: s.created_at, reverse=True)

    def update_pipeline(self, store_id: str, pipeline: list[str]) -> Store | None:
        """Update the pipeline for a store.

        Args:
            store_id: The store ID to update
            pipeline: New list of pipeline function names

        Returns:
            The updated Store if found, None otherwise
        """
        store = self.get_store(store_id)
        if store is None:
            return None

        store.pipeline = pipeline
        self._save_meta(store)

        # Rebuild the silver table if there are raw files
        self._rebuild_table(store)

        return store

    def upload_csv(
        self,
        store_id: str,
        csv_path: str,
        original_filename: str,
        meta_value: str | None = None,
    ) -> tuple[bool, str]:
        """Upload a CSV file to a store.

        Args:
            store_id: The store ID to upload to
            csv_path: Path to the temporary CSV file
            original_filename: Original filename of the uploaded file
            meta_value: Value to inject into every row for the store's meta column

        Returns:
            Tuple of (success, message)
        """
        store = self.get_store(store_id)
        if store is None:
            return False, "Store not found"

        try:
            # Read the CSV
            df = read_csv(csv_path)

            if df.empty:
                return False, "CSV file is empty"

            # Check column compatibility (native CSV columns only, excluding meta column)
            if store.columns and list(df.columns) != store.columns:
                return False, (
                    f"Column mismatch. Expected: {store.columns}, "
                    f"Got: {list(df.columns)}"
                )

            # Require meta value if store has a meta column
            if store.meta_column and not meta_value:
                return False, f"このStoreはメタカラム '{store.meta_column}' が設定されています。値を入力してください。"

            # Set columns if first upload
            if not store.columns:
                store.columns = list(df.columns)

            # Save raw CSV
            raw_dir = self._get_raw_dir(store_id)
            raw_filename = f"{uuid.uuid4()}_{original_filename}"
            raw_path = raw_dir / raw_filename
            shutil.copy(csv_path, raw_path)

            # Record the file with its meta value
            store.raw_files.append(
                RawFileRecord(filename=raw_filename, meta_value=meta_value or "")
            )
            self._save_meta(store)

            # Rebuild silver table
            self._rebuild_table(store)

            return True, f"Successfully uploaded {original_filename}"

        except Exception as e:
            return False, f"Error uploading CSV: {str(e)}"

    def _rebuild_table(self, store: Store) -> None:
        """Rebuild the silver table from all raw CSV files.

        Args:
            store: The Store to rebuild
        """
        raw_dir = self._get_raw_dir(store.id)
        csv_files = list(raw_dir.glob("*.csv"))

        if not csv_files:
            # Remove table if no CSV files
            table_path = self._get_table_path(store.id)
            if table_path.exists():
                table_path.unlink()
            return

        # Build a lookup from filename to meta value
        meta_lookup = {r.filename: r.meta_value for r in store.raw_files}

        # Concatenate all raw CSVs, injecting meta column per file
        dfs = []
        for f in csv_files:
            df = read_csv(f)
            if store.meta_column:
                df[store.meta_column] = meta_lookup.get(f.name, "")
            dfs.append(df)
        combined = pd.concat(dfs, ignore_index=True)

        # Apply pipeline
        if store.pipeline:
            pipeline_service = PipelineService()
            combined = pipeline_service.execute_pipeline(combined, store.pipeline)

        # Save silver table
        write_parquet(combined, self._get_table_path(store.id))

    def get_table(self, store_id: str) -> pd.DataFrame | None:
        """Get the silver table for a store.

        Args:
            store_id: The store ID

        Returns:
            DataFrame containing the silver table, or None if not found
        """
        table_path = self._get_table_path(store_id)
        if not table_path.exists():
            return None

        return read_parquet(table_path)

    def get_columns(self, store_id: str) -> list[str]:
        """Get the column names for a store's table.

        Args:
            store_id: The store ID

        Returns:
            List of column names
        """
        store = self.get_store(store_id)
        if store is None:
            return []
        return store.columns

    def delete_store(self, store_id: str) -> bool:
        """Delete a store and all its data.

        Args:
            store_id: The store ID to delete

        Returns:
            True if deleted successfully, False otherwise
        """
        store_dir = self._get_store_dir(store_id)
        if not store_dir.exists():
            return False

        shutil.rmtree(store_dir)
        return True

    def get_raw_file_count(self, store_id: str) -> int:
        """Get the number of raw CSV files in a store.

        Args:
            store_id: The store ID

        Returns:
            Number of raw CSV files
        """
        raw_dir = self._get_raw_dir(store_id)
        if not raw_dir.exists():
            return 0
        return len(list(raw_dir.glob("*.csv")))
