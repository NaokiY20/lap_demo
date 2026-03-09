"""Main entry point for the Gradio application."""

import gradio as gr

from app.config import ensure_directories
from app.ui import create_store_tab, create_view_tab, create_visualize_tab


def create_app() -> gr.Blocks:
    """Create the Gradio application.

    Returns:
        Gradio Blocks application
    """
    # Ensure data directories exist
    ensure_directories()

    with gr.Blocks(title="Data Pipeline Demo") as app:
        gr.Markdown(
            """
            # Data Pipeline Demo

            CSVファイルをアップロードし、パイプラインで前処理を行い、テーブルを結合して可視化するデモアプリケーションです。

            - **Store管理**: CSVをアップロードし、パイプラインで前処理（Bronze → Silver）
            - **View管理**: テーブルを結合してViewを作成
            - **可視化**: 時系列Viewを折れ線グラフで表示
            """
        )

        with gr.Tabs():
            create_store_tab()
            create_view_tab()
            create_visualize_tab()

    return app


def main() -> None:
    """Run the application."""
    app = create_app()
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
    )
    # Note: theme parameter is deprecated in Gradio 6.0 Blocks constructor


if __name__ == "__main__":
    main()
