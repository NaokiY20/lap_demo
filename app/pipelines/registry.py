"""Pipeline function registry.

Provides a decorator-based registration system for pipeline functions.
Each function takes a pandas DataFrame and returns a transformed DataFrame.
"""

from dataclasses import dataclass
from typing import Callable

import pandas as pd


@dataclass
class PipelineFunction:
    """Registered pipeline function with metadata.

    Attributes:
        name: Unique identifier for the function
        description: Human-readable description shown in UI
        func: The actual transformation function
    """

    name: str
    description: str
    func: Callable[[pd.DataFrame], pd.DataFrame]


# Global registry for pipeline functions
_REGISTRY: dict[str, PipelineFunction] = {}


def register(name: str, description: str) -> Callable:
    """Decorator to register a pipeline function.

    Args:
        name: Unique identifier for the function
        description: Human-readable description for the UI

    Returns:
        Decorator function that registers the wrapped function

    Example:
        @register("drop_nulls", "NULL値を含む行を削除")
        def drop_nulls(df: pd.DataFrame) -> pd.DataFrame:
            return df.dropna()
    """

    def decorator(func: Callable[[pd.DataFrame], pd.DataFrame]) -> Callable:
        _REGISTRY[name] = PipelineFunction(
            name=name,
            description=description,
            func=func,
        )
        return func

    return decorator


def get_function(name: str) -> PipelineFunction | None:
    """Get a registered pipeline function by name.

    Args:
        name: The function name to look up

    Returns:
        The PipelineFunction if found, None otherwise
    """
    return _REGISTRY.get(name)


def get_all_functions() -> dict[str, PipelineFunction]:
    """Get all registered pipeline functions.

    Returns:
        Dictionary mapping function names to PipelineFunction objects
    """
    return _REGISTRY.copy()
