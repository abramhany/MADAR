from typing import Literal, Optional
from pydantic import BaseModel, Field

class ChartConfig(BaseModel):
    """Structured configuration for plotting SQL query results."""
    graph_type: Literal["bar", "line", "scatter", "pie", "histogram", "none"] = Field(
        description=(
            "The best chart type for the data, or the specific chart type the user requested. "
            "Use 'none' if the data cannot or should not be visualized (e.g., a single scalar value)."
        )
    )
    x_axis: str = Field(
        description="The exact column name from the SQL SELECT clause to use for the X-axis."
    )
    y_axis: str = Field(
        description="The exact column name or alias from the SQL SELECT clause to use for the Y-axis."
    )
    title: str = Field(
        description="A concise, descriptive title for the visualization."
    )

