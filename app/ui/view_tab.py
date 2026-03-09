"""View management tab UI."""

import gradio as gr
import pandas as pd

from app.models import ViewType
from app.services import ViewService


def create_view_tab() -> gr.Tab:
    """Create the View management tab.

    Returns:
        Gradio Tab component for view management
    """
    view_service = ViewService()

    def refresh_view_list() -> gr.Dropdown:
        """Refresh the view dropdown list."""
        views = view_service.list_views()
        choices = [(f"{v.name} ({v.view_type.value})", v.id) for v in views]
        return gr.Dropdown(choices=choices, value=None)

    def refresh_table_list() -> tuple[gr.Dropdown, gr.Dropdown]:
        """Refresh the table dropdowns for joining."""
        tables = view_service.get_all_tables()
        choices = [(name, f"{t_type}:{t_id}") for t_type, t_id, name in tables]
        return (
            gr.Dropdown(choices=choices, value=None),
            gr.Dropdown(choices=choices, value=None),
        )

    def get_columns_for_table(table_ref: str | None) -> gr.Dropdown:
        """Get columns for a selected table."""
        if not table_ref:
            return gr.Dropdown(choices=[], value=None)

        t_type, t_id = table_ref.split(":", 1)
        columns = view_service.get_columns_for_reference(t_type, t_id)
        return gr.Dropdown(choices=columns, value=None)

    def create_view(
        name: str,
        left_table: str | None,
        left_key: str | None,
        right_table: str | None,
        right_key: str | None,
        view_type: str,
        timestamp_column: str | None,
    ) -> tuple[str, gr.Dropdown]:
        """Create a new view by joining tables."""
        if not name.strip():
            return "Error: View name is required", gr.Dropdown()
        if not left_table or not left_key:
            return "Error: Left table and key are required", gr.Dropdown()
        if not right_table or not right_key:
            return "Error: Right table and key are required", gr.Dropdown()

        left_type, left_id = left_table.split(":", 1)
        right_type, right_id = right_table.split(":", 1)

        vtype = ViewType.TIMESERIES if view_type == "時系列" else ViewType.NORMAL

        view, message = view_service.create_view(
            name=name.strip(),
            left_type=left_type,
            left_id=left_id,
            left_key=left_key,
            right_type=right_type,
            right_id=right_id,
            right_key=right_key,
            view_type=vtype,
            timestamp_column=timestamp_column,
        )

        return message, refresh_view_list()

    def load_view_info(view_id: str | None) -> tuple[str, pd.DataFrame | None]:
        """Load view information when selected."""
        if not view_id:
            return "", None

        view = view_service.get_view(view_id)
        if view is None:
            return "View not found", None

        table = view_service.get_table(view_id)

        info = f"""Name: {view.name}
ID: {view.id}
Type: {view.view_type.value}
Timestamp Column: {view.timestamp_column or 'N/A'}
Columns: {len(view.columns)}
Left Source: {view.source.left.type}/{view.source.left.id[:8]}... (key: {view.source.left_key})
Right Source: {view.source.right.type}/{view.source.right.id[:8]}... (key: {view.source.right_key})"""

        return info, table

    def download_csv(view_id: str | None) -> str | None:
        """Generate a CSV file for download."""
        if not view_id:
            return None

        table = view_service.get_table(view_id)
        if table is None:
            return None

        # Save to temporary file
        import tempfile
        import os

        view = view_service.get_view(view_id)
        filename = f"{view.name}.csv" if view else "view.csv"

        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, filename)
        table.to_csv(temp_path, index=False)

        return temp_path

    def delete_view(view_id: str | None) -> tuple[str, gr.Dropdown]:
        """Delete a view."""
        if not view_id:
            return "Please select a view first", gr.Dropdown()

        success = view_service.delete_view(view_id)
        if success:
            return "View deleted successfully", refresh_view_list()
        return "Failed to delete view", gr.Dropdown()

    def update_timestamp_visibility(view_type: str) -> gr.Dropdown:
        """Update timestamp column visibility based on view type."""
        if view_type == "時系列":
            return gr.Dropdown(visible=True)
        return gr.Dropdown(visible=False)

    def get_combined_columns(
        left_table: str | None, right_table: str | None
    ) -> gr.Dropdown:
        """Get combined columns from both tables for timestamp selection."""
        columns = []
        if left_table:
            t_type, t_id = left_table.split(":", 1)
            columns.extend(view_service.get_columns_for_reference(t_type, t_id))
        if right_table:
            t_type, t_id = right_table.split(":", 1)
            right_cols = view_service.get_columns_for_reference(t_type, t_id)
            # Add right columns with potential suffix
            for col in right_cols:
                if col not in columns:
                    columns.append(col)
                else:
                    columns.append(f"{col}_right")
        return gr.Dropdown(choices=columns, value=None)

    with gr.Tab("View管理") as tab:
        gr.Markdown("## View管理")
        gr.Markdown("Storeテーブルまたは既存のViewを結合して新しいViewを作成します。")

        with gr.Row():
            # Left column: View creation
            with gr.Column(scale=1):
                gr.Markdown("### 新規View作成（テーブル結合）")

                new_view_name = gr.Textbox(
                    label="View名",
                    placeholder="View名を入力",
                )

                gr.Markdown("#### 結合元テーブル1（左）")
                left_table = gr.Dropdown(
                    choices=[],
                    label="テーブル",
                )
                left_key = gr.Dropdown(
                    choices=[],
                    label="結合キー",
                )

                gr.Markdown("#### 結合元テーブル2（右）")
                right_table = gr.Dropdown(
                    choices=[],
                    label="テーブル",
                )
                right_key = gr.Dropdown(
                    choices=[],
                    label="結合キー",
                )

                gr.Markdown("#### View設定")
                view_type_radio = gr.Radio(
                    choices=["ノーマル", "時系列"],
                    label="Viewタイプ",
                    value="ノーマル",
                )
                timestamp_column = gr.Dropdown(
                    choices=[],
                    label="タイムスタンプカラム",
                    visible=False,
                )

                create_btn = gr.Button("View作成（OUTER JOIN）", variant="primary")
                create_result = gr.Textbox(label="結果", interactive=False)

                refresh_tables_btn = gr.Button("テーブルリスト更新")

            # Right column: View details
            with gr.Column(scale=2):
                gr.Markdown("### View一覧")
                view_dropdown = gr.Dropdown(
                    choices=[],
                    label="View選択",
                )
                refresh_views_btn = gr.Button("View一覧更新")

                gr.Markdown("### View詳細")
                view_info = gr.Textbox(
                    label="View情報",
                    interactive=False,
                    lines=7,
                )

                gr.Markdown("### テーブルプレビュー")
                table_preview = gr.Dataframe(
                    label="View Table",
                    interactive=False,
                )

                download_btn = gr.Button("CSVダウンロード")
                download_file = gr.File(label="ダウンロードファイル")

                gr.Markdown("---")
                delete_btn = gr.Button("View削除", variant="stop")
                delete_result = gr.Textbox(label="削除結果", interactive=False)

        # Event handlers
        left_table.change(
            fn=get_columns_for_table,
            inputs=[left_table],
            outputs=[left_key],
        ).then(
            fn=get_combined_columns,
            inputs=[left_table, right_table],
            outputs=[timestamp_column],
        )

        right_table.change(
            fn=get_columns_for_table,
            inputs=[right_table],
            outputs=[right_key],
        ).then(
            fn=get_combined_columns,
            inputs=[left_table, right_table],
            outputs=[timestamp_column],
        )

        view_type_radio.change(
            fn=update_timestamp_visibility,
            inputs=[view_type_radio],
            outputs=[timestamp_column],
        )

        create_btn.click(
            fn=create_view,
            inputs=[
                new_view_name,
                left_table,
                left_key,
                right_table,
                right_key,
                view_type_radio,
                timestamp_column,
            ],
            outputs=[create_result, view_dropdown],
        ).then(
            fn=refresh_table_list,
            outputs=[left_table, right_table],
        )

        refresh_tables_btn.click(
            fn=refresh_table_list,
            outputs=[left_table, right_table],
        )

        refresh_views_btn.click(
            fn=refresh_view_list,
            outputs=[view_dropdown],
        )

        view_dropdown.change(
            fn=load_view_info,
            inputs=[view_dropdown],
            outputs=[view_info, table_preview],
        )

        download_btn.click(
            fn=download_csv,
            inputs=[view_dropdown],
            outputs=[download_file],
        )

        delete_btn.click(
            fn=delete_view,
            inputs=[view_dropdown],
            outputs=[delete_result, view_dropdown],
        )

        # Initialize on tab select
        tab.select(
            fn=lambda: (refresh_view_list(), *refresh_table_list()),
            outputs=[view_dropdown, left_table, right_table],
        )

    return tab
