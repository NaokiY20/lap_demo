"""Pipeline service for executing data transformation pipelines."""

import pandas as pd

from app.pipelines import get_function, get_all_functions, PipelineFunction


class PipelineService:
    """Service for managing and executing data transformation pipelines."""

    @staticmethod
    def get_available_functions() -> list[tuple[str, str]]:
        """Get list of available pipeline functions.

        Returns:
            List of tuples (name, description) for each function
        """
        functions = get_all_functions()
        return [(f.name, f.description) for f in functions.values()]

    @staticmethod
    def execute_pipeline(df: pd.DataFrame, function_names: list[str]) -> pd.DataFrame:
        """Execute a pipeline of functions on a DataFrame.

        Args:
            df: Input DataFrame to transform
            function_names: Ordered list of function names to apply

        Returns:
            Transformed DataFrame after applying all functions

        Raises:
            ValueError: If a function name is not found in the registry
        """
        result = df.copy()

        for name in function_names:
            func = get_function(name)
            if func is None:
                raise ValueError(f"Pipeline function not found: {name}")
            result = func.func(result)

        return result
