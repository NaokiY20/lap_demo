"""Visualization tab UI."""

import gradio as gr
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from app.services import ViewService


def create_visualize_tab() -> gr.Tab:
    """Create the Visualization tab.

    Returns:
        Gradio Tab component for visualization
    """
    view_service = ViewService()

    def refresh_timeseries_views() -> gr.Dropdown:
        """Refresh the timeseries view dropdown."""
        views = view_service.list_timeseries_views()
        choices = [(v.name, v.id) for v in views]
        return gr.Dropdown(choices=choices, value=None)

    def load_view_columns(view_id: str | None) -> tuple[gr.Dropdown, gr.Dropdown, str]:
        """Load columns for a selected view."""
        if not view_id:
            return (
                gr.Dropdown(choices=[], value=None),
                gr.Dropdown(choices=[], value=None),
                "",
            )

        view = view_service.get_view(view_id)
        if view is None:
            return (
                gr.Dropdown(choices=[], value=None),
                gr.Dropdown(choices=[], value=None),
                "View not found",
            )

        # Get non-timestamp columns for filter and value selection
        columns = [c for c in view.columns if c != view.timestamp_column]
        numeric_columns = []

        table = view_service.get_table(view_id)
        if table is not None:
            numeric_columns = table.select_dtypes(include=["number"]).columns.tolist()
            # Remove timestamp from numeric if present
            if view.timestamp_column in numeric_columns:
                numeric_columns.remove(view.timestamp_column)

        info = f"Timestamp column: {view.timestamp_column}\nTotal rows: {len(table) if table is not None else 0}"

        return (
            gr.Dropdown(choices=columns, value=None),
            gr.Dropdown(choices=numeric_columns, value=None),
            info,
        )

    def get_filter_values(view_id: str | None, filter_column: str | None) -> gr.Dropdown:
        """Get unique values for the filter column."""
        if not view_id or not filter_column:
            return gr.Dropdown(choices=[], value=None)

        table = view_service.get_table(view_id)
        if table is None:
            return gr.Dropdown(choices=[], value=None)

        if filter_column not in table.columns:
            return gr.Dropdown(choices=[], value=None)

        unique_values = table[filter_column].dropna().unique().tolist()
        # Convert to strings for display
        unique_values = [str(v) for v in unique_values]
        return gr.Dropdown(choices=unique_values, value=None, multiselect=True)

    def create_timeseries_plot(
        view_id: str | None,
        filter_column: str | None,
        filter_values: list[str] | None,
        value_columns: list[str] | None,
    ) -> go.Figure:
        """Create a timeseries plot."""
        if not view_id:
            return go.Figure().add_annotation(
                text="Viewを選択してください",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
            )

        view = view_service.get_view(view_id)
        if view is None:
            return go.Figure().add_annotation(
                text="View not found",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
            )

        table = view_service.get_table(view_id)
        if table is None or table.empty:
            return go.Figure().add_annotation(
                text="No data available",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
            )

        if not value_columns:
            return go.Figure().add_annotation(
                text="表示するカラムを選択してください",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
            )

        # Apply filter if specified
        df = table.copy()
        if filter_column and filter_values:
            # Convert column values to string for comparison
            df = df[df[filter_column].astype(str).isin(filter_values)]

        if df.empty:
            return go.Figure().add_annotation(
                text="フィルタ条件に一致するデータがありません",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
            )

        # Ensure timestamp column is datetime
        timestamp_col = view.timestamp_column
        if timestamp_col not in df.columns:
            return go.Figure().add_annotation(
                text=f"Timestamp column not found: {timestamp_col}",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
            )

        df[timestamp_col] = pd.to_datetime(df[timestamp_col], errors="coerce")
        df = df.dropna(subset=[timestamp_col])
        df = df.sort_values(timestamp_col)

        # Create the plot
        fig = go.Figure()

        for col in value_columns:
            if col in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df[timestamp_col],
                        y=df[col],
                        mode="lines+markers",
                        name=col,
                        hovertemplate=f"{col}: %{{y}}<br>Time: %{{x}}<extra></extra>",
                    )
                )

        # Update layout
        filter_info = ""
        if filter_column and filter_values:
            filter_info = f" (Filtered by {filter_column}: {', '.join(filter_values[:3])}{'...' if len(filter_values) > 3 else ''})"

        fig.update_layout(
            title=f"{view.name} - Time Series{filter_info}",
            xaxis_title=timestamp_col,
            yaxis_title="Value",
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
            ),
        )

        return fig

    with gr.Tab("可視化") as tab:
        gr.Markdown("## 可視化")
        gr.Markdown("時系列タイプのViewを折れ線グラフで表示します。")

        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### View選択")
                view_dropdown = gr.Dropdown(
                    choices=[],
                    label="時系列View",
                )
                refresh_btn = gr.Button("View一覧更新")

                view_info = gr.Textbox(
                    label="View情報",
                    interactive=False,
                    lines=2,
                )

                gr.Markdown("### フィルタ設定")
                filter_column = gr.Dropdown(
                    choices=[],
                    label="フィルタカラム（任意）",
                )
                filter_values = gr.Dropdown(
                    choices=[],
                    label="フィルタ値（複数選択可）",
                    multiselect=True,
                )

                gr.Markdown("### 表示カラム")
                value_columns = gr.Dropdown(
                    choices=[],
                    label="表示するカラム（複数選択可）",
                    multiselect=True,
                )

                plot_btn = gr.Button("グラフ描画", variant="primary")

            with gr.Column(scale=2):
                gr.Markdown("### 時系列グラフ")
                plot = gr.Plot(label="Time Series Plot")

        # Event handlers
        refresh_btn.click(
            fn=refresh_timeseries_views,
            outputs=[view_dropdown],
        )

        view_dropdown.change(
            fn=load_view_columns,
            inputs=[view_dropdown],
            outputs=[filter_column, value_columns, view_info],
        )

        filter_column.change(
            fn=get_filter_values,
            inputs=[view_dropdown, filter_column],
            outputs=[filter_values],
        )

        plot_btn.click(
            fn=create_timeseries_plot,
            inputs=[view_dropdown, filter_column, filter_values, value_columns],
            outputs=[plot],
        )

        # Initialize on tab select
        tab.select(
            fn=refresh_timeseries_views,
            outputs=[view_dropdown],
        )

    return tab
