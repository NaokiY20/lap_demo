"""Store management tab UI."""

import gradio as gr
import pandas as pd

from app.services import StoreService, PipelineService


def create_store_tab() -> gr.Tab:
    """Create the Store management tab.

    Returns:
        Gradio Tab component for store management
    """
    store_service = StoreService()
    pipeline_service = PipelineService()

    # Get available pipeline functions
    pipeline_choices = [
        (f"{desc} ({name})", name)
        for name, desc in pipeline_service.get_available_functions()
    ]

    def refresh_store_list() -> gr.Dropdown:
        """Refresh the store dropdown list."""
        stores = store_service.list_stores()
        choices = [(f"{s.name} ({s.id[:8]}...)", s.id) for s in stores]
        return gr.Dropdown(choices=choices, value=None)

    def create_store(name: str, pipeline: list[str], meta_column: str) -> tuple[str, gr.Dropdown]:
        """Create a new store."""
        if not name.strip():
            return "Error: Store name is required", gr.Dropdown()

        store = store_service.create_store(
            name.strip(),
            pipeline or [],
            meta_column=meta_column.strip() or None,
        )
        return f"Store '{store.name}' created successfully", refresh_store_list()

    def load_store_info(store_id: str | None) -> tuple[str, list[str], pd.DataFrame | None, str, dict]:
        """Load store information when selected."""
        if not store_id:
            return "", [], None, "", gr.update(label="メタカラム値", value="", interactive=False, placeholder="")

        store = store_service.get_store(store_id)
        if store is None:
            return "", [], None, "Store not found", gr.update(label="メタカラム値", value="", interactive=False, placeholder="")

        table = store_service.get_table(store_id)
        file_count = store_service.get_raw_file_count(store_id)

        meta_info = f"メタカラム: {store.meta_column}" if store.meta_column else "メタカラム: なし"
        info = f"Name: {store.name}\nID: {store.id}\nCSV Files: {file_count}\nColumns: {', '.join(store.columns) if store.columns else 'None'}\n{meta_info}"

        if store.meta_column:
            meta_value_update = gr.update(
                label=f"メタカラム値 ({store.meta_column})",
                placeholder=f"{store.meta_column} の値を入力（例: sample1）",
                value="",
                interactive=True,
            )
        else:
            meta_value_update = gr.update(
                label="メタカラム値（このStoreには設定なし）",
                placeholder="",
                value="",
                interactive=False,
            )

        return info, store.pipeline, table, "", meta_value_update

    def update_pipeline(store_id: str | None, pipeline: list[str]) -> str:
        """Update the pipeline for a store."""
        if not store_id:
            return "Please select a store first"

        store = store_service.update_pipeline(store_id, pipeline)
        if store is None:
            return "Store not found"

        return f"Pipeline updated successfully. Table has been rebuilt."

    def upload_csv(
        store_id: str | None, file, meta_value: str
    ) -> tuple[str, pd.DataFrame | None, str]:
        """Upload a CSV file to a store."""
        if not store_id:
            return "Please select a store first", None, ""

        if file is None:
            return "No file uploaded", None, ""

        success, message = store_service.upload_csv(
            store_id,
            file.name,
            file.orig_name if hasattr(file, "orig_name") else "uploaded.csv",
            meta_value=meta_value.strip() or None,
        )

        table = store_service.get_table(store_id)
        store = store_service.get_store(store_id)
        file_count = store_service.get_raw_file_count(store_id)

        meta_info = f"メタカラム: {store.meta_column}" if store.meta_column else "メタカラム: なし"
        info = f"Name: {store.name}\nID: {store.id}\nCSV Files: {file_count}\nColumns: {', '.join(store.columns) if store.columns else 'None'}\n{meta_info}"

        return message, table, info

    def delete_store(store_id: str | None) -> tuple[str, gr.Dropdown]:
        """Delete a store."""
        if not store_id:
            return "Please select a store first", gr.Dropdown()

        success = store_service.delete_store(store_id)
        if success:
            return "Store deleted successfully", refresh_store_list()
        return "Failed to delete store", gr.Dropdown()

    with gr.Tab("Store管理") as tab:
        gr.Markdown("## Store管理")
        gr.Markdown("CSVファイルをアップロードし、パイプラインで前処理を行います。")

        with gr.Row():
            # Left column: Store creation and selection
            with gr.Column(scale=1):
                gr.Markdown("### 新規Store作成")
                new_store_name = gr.Textbox(
                    label="Store名",
                    placeholder="Store名を入力",
                )
                new_store_pipeline = gr.Dropdown(
                    choices=pipeline_choices,
                    label="Pipeline関数（複数選択可、順序が実行順）",
                    multiselect=True,
                    value=[],
                )
                new_store_meta_column = gr.Textbox(
                    label="メタカラム名（任意）",
                    placeholder="例: sample_id　※全CSVの全行に付与されるカラム",
                )
                create_btn = gr.Button("Store作成", variant="primary")
                create_result = gr.Textbox(label="結果", interactive=False)

                gr.Markdown("---")
                gr.Markdown("### Store選択")
                store_dropdown = gr.Dropdown(
                    choices=[],
                    label="Store",
                    value=None,
                )
                refresh_btn = gr.Button("リスト更新")

            # Right column: Store details and operations
            with gr.Column(scale=2):
                gr.Markdown("### Store詳細")
                store_info = gr.Textbox(
                    label="Store情報",
                    interactive=False,
                    lines=5,
                )

                gr.Markdown("### Pipeline設定")
                current_pipeline = gr.Dropdown(
                    choices=pipeline_choices,
                    label="現在のPipeline（変更すると再構築されます）",
                    multiselect=True,
                    value=[],
                )
                update_pipeline_btn = gr.Button("Pipeline更新")
                pipeline_result = gr.Textbox(label="更新結果", interactive=False)

                gr.Markdown("### CSVアップロード")
                csv_upload = gr.File(
                    label="CSVファイル",
                    file_types=[".csv"],
                )
                meta_value_input = gr.Textbox(
                    label="メタカラム値（このStoreには設定なし）",
                    placeholder="",
                    interactive=False,
                )
                upload_btn = gr.Button("アップロード", variant="primary")
                upload_result = gr.Textbox(label="アップロード結果", interactive=False)

                gr.Markdown("### テーブルプレビュー")
                table_preview = gr.Dataframe(
                    label="Silver Table",
                    interactive=False,
                )

                gr.Markdown("---")
                delete_btn = gr.Button("Store削除", variant="stop")
                delete_result = gr.Textbox(label="削除結果", interactive=False)

        # Event handlers
        create_btn.click(
            fn=create_store,
            inputs=[new_store_name, new_store_pipeline, new_store_meta_column],
            outputs=[create_result, store_dropdown],
        )

        refresh_btn.click(
            fn=refresh_store_list,
            outputs=[store_dropdown],
        )

        store_dropdown.change(
            fn=load_store_info,
            inputs=[store_dropdown],
            outputs=[store_info, current_pipeline, table_preview, upload_result, meta_value_input],
        )

        update_pipeline_btn.click(
            fn=update_pipeline,
            inputs=[store_dropdown, current_pipeline],
            outputs=[pipeline_result],
        ).then(
            fn=load_store_info,
            inputs=[store_dropdown],
            outputs=[store_info, current_pipeline, table_preview, upload_result, meta_value_input],
        )

        upload_btn.click(
            fn=upload_csv,
            inputs=[store_dropdown, csv_upload, meta_value_input],
            outputs=[upload_result, table_preview, store_info],
        )

        delete_btn.click(
            fn=delete_store,
            inputs=[store_dropdown],
            outputs=[delete_result, store_dropdown],
        )

        # Initialize store list on load
        tab.select(
            fn=refresh_store_list,
            outputs=[store_dropdown],
        )

    return tab
