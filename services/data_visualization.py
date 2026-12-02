
from services.data_processing import load_dataset

from services.dataset_service import (
    get_dataset_path,
    DatasetError
)

from flask import current_app

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

import json
import time


# ==========================================
# MARKETNOVA AI - VISUALIZATION ENGINE
# Intelligence Beyond Data
# ==========================================

MAX_CHART_ROWS = 1000

MAX_CATEGORIES = 15

MAX_NUMERIC_COLUMNS = 20

CHART_COLORS = [

    "#06B6D4",
    "#6366F1",
    "#14B8A6",
    "#8B5CF6",
    "#22C55E",
    "#F59E0B",
    "#EC4899",
    "#3B82F6"

]


# ==========================================
# CUSTOM VISUALIZATION ERROR
# ==========================================

class VisualizationError(Exception):

    pass


# ==========================================
# PROFESSIONAL CHART THEME
# ==========================================

def apply_chart_theme(figure, title):

    figure.update_layout(

        title={
            "text": title,
            "x": 0.03,
            "font": {
                "size": 18
            }
        },

        template="plotly_dark",

        paper_bgcolor="#111827",

        plot_bgcolor="#111827",

        font={
            "family": "Arial",
            "color": "#CBD5E1",
            "size": 12
        },

        colorway=CHART_COLORS,

        margin={
            "l": 55,
            "r": 30,
            "t": 65,
            "b": 60
        },

        height=380,

        autosize=True,

        hoverlabel={
            "bgcolor": "#1E293B",
            "font_color": "#FFFFFF"
        },

        legend={
            "orientation": "h",
            "y": -0.2
        }

    )

    figure.update_xaxes(

        gridcolor="#263449",

        zerolinecolor="#334155",

        automargin=True

    )

    figure.update_yaxes(

        gridcolor="#263449",

        zerolinecolor="#334155",

        automargin=True

    )

    return figure


# ==========================================
# CONVERT CHART TO JSON
# ==========================================

def serialize_chart(figure):

    return json.loads(
        figure.to_json()
    )


# ==========================================
# VALIDATE DATASET COLUMN
# ==========================================

def validate_column(
    dataframe,
    column,
    numeric=False
):

    if column not in dataframe.columns:

        raise VisualizationError(
            "Selected column does not exist."
        )

    if numeric:

        if not pd.api.types.is_numeric_dtype(
            dataframe[column]
        ):

            raise VisualizationError(
                "A numeric column is required."
            )


# ==========================================
# BAR CHART
# ==========================================

def create_bar_chart(
    dataframe,
    category,
    value
):

    validate_column(dataframe, category)

    validate_column(
        dataframe,
        value,
        numeric=True
    )

    if category == value:

        raise VisualizationError(
            "Select two different columns."
        )

    grouped = (

        dataframe.groupby(
            category,
            observed=True
        )[value]

        .sum(min_count=1)

        .dropna()

        .nlargest(MAX_CATEGORIES)

        .reset_index()

    )

    figure = px.bar(

        grouped,

        x=category,

        y=value,

        color=category,

        color_discrete_sequence=CHART_COLORS

    )

    figure.update_traces(

        marker_line_width=0

    )

    figure.update_layout(

        showlegend=False

    )

    return apply_chart_theme(

        figure,

        f"{value} by {category}"

    )


# ==========================================
# LINE CHART
# ==========================================

def create_line_chart(
    dataframe,
    x_column,
    y_column
):

    validate_column(dataframe, x_column)

    validate_column(
        dataframe,
        y_column,
        numeric=True
    )

    data = dataframe[
        [x_column, y_column]
    ].dropna().head(MAX_CHART_ROWS)

    figure = px.line(

        data,

        x=x_column,

        y=y_column,

        markers=True

    )

    figure.update_traces(

        line={
            "color": "#06B6D4",
            "width": 3
        }

    )

    return apply_chart_theme(

        figure,

        f"{y_column} by {x_column} (row order)"

    )


# ==========================================
# PIE CHART
# ==========================================

def create_pie_chart(
    dataframe,
    category
):

    validate_column(dataframe, category)

    counts = dataframe[
        category
    ].value_counts(dropna=True)

    top = counts.head(10)

    labels = [
        str(value)
        for value in top.index
    ]

    values = [
        int(value)
        for value in top.values
    ]

    remaining = int(
        counts.iloc[10:].sum()
    )

    if remaining > 0:

        labels.append("Other categories")

        values.append(remaining)

    figure = go.Figure(

        data=[

            go.Pie(

                labels=labels,

                values=values,

                hole=0.45,

                textinfo="percent",

                marker={
                    "colors": CHART_COLORS
                }

            )

        ]

    )

    return apply_chart_theme(

        figure,

        f"{category} Distribution"

    )


# ==========================================
# HISTOGRAM
# ==========================================

def create_histogram(
    dataframe,
    column
):

    validate_column(
        dataframe,
        column,
        numeric=True
    )

    values = dataframe[column].dropna()

    counts, edges = np.histogram(

        values.to_numpy(dtype=float),

        bins=30

    )

    centers = (
        edges[:-1] + edges[1:]
    ) / 2

    figure = go.Figure(

        data=[

            go.Bar(

                x=centers.tolist(),

                y=counts.tolist(),

                width=np.diff(edges).tolist(),

                marker_color="#06B6D4"

            )

        ]

    )

    figure.update_layout(

        xaxis_title=column,

        yaxis_title="Frequency",

        bargap=0.05

    )

    return apply_chart_theme(

        figure,

        f"{column} Distribution"

    )


# ==========================================
# SCATTER PLOT
# ==========================================

def create_scatter_plot(
    dataframe,
    x_column,
    y_column
):

    validate_column(
        dataframe,
        x_column,
        numeric=True
    )

    validate_column(
        dataframe,
        y_column,
        numeric=True
    )

    data = dataframe[
        [x_column, y_column]
    ].dropna()

    if len(data) > MAX_CHART_ROWS:

        data = data.sample(

            MAX_CHART_ROWS,

            random_state=42

        )

    figure = px.scatter(

        data,

        x=x_column,

        y=y_column,

        opacity=0.75

    )

    figure.update_traces(

        marker={
            "color": "#06B6D4",
            "size": 8
        }

    )

    return apply_chart_theme(

        figure,

        f"{x_column} vs {y_column}"

    )


# ==========================================
# BOX PLOT
# ==========================================

def create_box_plot(
    dataframe,
    column
):

    validate_column(
        dataframe,
        column,
        numeric=True
    )

    series = dataframe[column].dropna()

    if series.empty:

        raise VisualizationError(
            "Column has no usable values."
        )

    q1 = float(series.quantile(0.25))

    median = float(series.median())

    q3 = float(series.quantile(0.75))

    iqr = q3 - q1

    valid = series[

        (series >= q1 - 1.5 * iqr)

        & (series <= q3 + 1.5 * iqr)

    ]

    figure = go.Figure(

        data=[

            go.Box(

                name=column,

                q1=[q1],

                median=[median],

                q3=[q3],

                lowerfence=[float(valid.min())],

                upperfence=[float(valid.max())],

                marker_color="#8B5CF6"

            )

        ]

    )

    return apply_chart_theme(

        figure,

        f"{column} Statistical Distribution"

    )


# ==========================================
# CORRELATION HEATMAP
# ==========================================

def create_correlation_heatmap(dataframe):

    numeric = dataframe.select_dtypes(

        include="number"

    ).iloc[:, :MAX_NUMERIC_COLUMNS]

    if len(numeric.columns) < 2:

        raise VisualizationError(
            "At least two numeric columns "
            "are required."
        )

    correlation = numeric.corr(

        method="pearson",

        min_periods=3

    )

    figure = go.Figure(

        data=[

            go.Heatmap(

                z=correlation.to_numpy(),

                x=list(correlation.columns),

                y=list(correlation.index),

                colorscale="RdBu",

                zmin=-1,

                zmax=1,

                zmid=0,

                text=np.round(
                    correlation.to_numpy(),
                    2
                ),

                texttemplate="%{text}",

                colorbar={
                    "title": "Correlation"
                }

            )

        ]

    )

    return apply_chart_theme(

        figure,

        "Correlation Heatmap"

    )


# ==========================================
# MISSING VALUE CHART
# ==========================================

def create_missing_value_chart(dataframe):

    missing = dataframe.isna().sum()

    missing = missing[
        missing > 0
    ].nlargest(20)

    figure = go.Figure(

        data=[

            go.Bar(

                x=missing.index.tolist(),

                y=missing.tolist(),

                marker_color="#F59E0B"

            )

        ]

    )

    if missing.empty:

        figure.add_annotation(

            text="No missing values detected",

            x=0.5,

            y=0.5,

            xref="paper",

            yref="paper",

            showarrow=False,

            font={
                "size": 16,
                "color": "#22C55E"
            }

        )

    figure.update_layout(

        xaxis_title="Columns",

        yaxis_title="Missing Values"

    )

    return apply_chart_theme(

        figure,

        "Missing Value Analysis"

    )


# ==========================================
# AUTOMATIC CHART GENERATION
# ==========================================

def generate_visualizations(dataframe):

    started = time.perf_counter()

    numeric_columns = [

        column

        for column in dataframe.select_dtypes(
            include="number"
        ).columns

        if dataframe[column].notna().any()

    ]

    categorical_columns = [

        column

        for column in dataframe.columns

        if column not in numeric_columns

        and 1 <= dataframe[column].nunique() <= 50

    ]

    charts = {}


    # MISSING VALUE CHART

    charts["missing_values"] = serialize_chart(

        create_missing_value_chart(dataframe)

    )


    # NUMERIC VISUALIZATIONS

    if numeric_columns:

        first_numeric = numeric_columns[0]

        charts["histogram"] = serialize_chart(

            create_histogram(

                dataframe,

                first_numeric

            )

        )

        charts["box_plot"] = serialize_chart(

            create_box_plot(

                dataframe,

                first_numeric

            )

        )


        # LINE CHART USING RECORD ORDER

        line_data = pd.DataFrame({

            "Record": np.arange(
                1,
                len(dataframe) + 1
            ),

            "Value": dataframe[
                first_numeric
            ].to_numpy()

        })

        figure = create_line_chart(

            line_data,

            "Record",

            "Value"

        )

        figure.update_layout(

            title_text=(
                f"{first_numeric} by Record"
            ),

            yaxis_title=first_numeric

        )

        charts["line_chart"] = serialize_chart(

            figure

        )


    # CATEGORICAL VISUALIZATIONS

    if categorical_columns:

        first_category = categorical_columns[0]

        charts["pie_chart"] = serialize_chart(

            create_pie_chart(

                dataframe,

                first_category

            )

        )

        if numeric_columns:

            charts["bar_chart"] = serialize_chart(

                create_bar_chart(

                    dataframe,

                    first_category,

                    numeric_columns[0]

                )

            )


    # NUMERIC RELATIONSHIPS

    if len(numeric_columns) >= 2:

        charts["scatter_plot"] = serialize_chart(

            create_scatter_plot(

                dataframe,

                numeric_columns[0],

                numeric_columns[1]

            )

        )

        charts["correlation_heatmap"] = (

            serialize_chart(

                create_correlation_heatmap(
                    dataframe[numeric_columns]
                )

            )

        )


    return {

        "total_charts": len(charts),

        "numeric_columns": numeric_columns,

        "categorical_columns":
            categorical_columns,

        "charts": charts,

        "processing_time": round(

            time.perf_counter() - started,

            4

        )

    }


# ==========================================
# REGISTERED USER VISUALIZATIONS
# ==========================================

def generate_user_visualizations(
    user_id,
    public_id
):

    try:

        path = get_dataset_path(

            user_id,

            public_id

        )

        dataframe = load_dataset(path)

        report = generate_visualizations(

            dataframe

        )

        return (

            True,

            report,

            "Visualizations generated successfully."

        )

    except (
        DatasetError,
        VisualizationError
    ) as error:

        return False, None, str(error)

    except Exception:

        current_app.logger.exception(

            "Visualization generation failed."

        )

        return (

            False,

            None,

            "Unable to generate visualizations."

        )
