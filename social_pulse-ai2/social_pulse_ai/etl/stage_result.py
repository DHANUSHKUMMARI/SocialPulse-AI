"""StageResult dataclass used by ETL stages to communicate metrics and data.

Attributes
----------
dataframe : pandas.DataFrame
    The DataFrame produced by the stage (or passed through).
rows_in : int
    Number of rows entering the stage.
rows_out : int
    Number of rows after processing.
rows_removed : int
    Number of rows removed/dropped during the stage.
warnings : list[str]
    List of warning messages produced.
errors : list[str]
    List of error messages produced.
execution_time : float
    Duration in seconds for the stage execution.
status : str
    Execution status, e.g., "completed", "failed".
"""

from dataclasses import dataclass, field
from typing import List, Dict
import pandas as pd


@dataclass
class StageResult:
    dataframe: pd.DataFrame = field(default_factory=pd.DataFrame)
    rows_in: int = 0
    rows_out: int = 0
    rows_removed: int = 0
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    status: str = "pending"
    # New field – holds arbitrary key/value pairs useful for downstream stages.
    metadata: Dict[str, object] = field(default_factory=dict)
