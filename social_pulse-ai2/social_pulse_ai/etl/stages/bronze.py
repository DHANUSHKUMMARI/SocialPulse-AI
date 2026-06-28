"""BronzeStage – enterprise data ingestion layer.

Responsibilities:
* Discover raw CSV files under `data/raw/`.
* Validate existence, non‑emptiness, extension, size, encoding, duplicate names.
* Collect metadata (size, checksum, timestamps, schema fingerprint, profiling).
* Load each file into a pandas DataFrame (concatenated into a single DataFrame).
* Return a :class:`StageResult` with the loaded DataFrame and all metrics.

The implementation follows a small, functional decomposition – each step is a
separate method that the `run` method orchestrates.
"""



# Absolute imports for ETL components
from social_pulse_ai.etl.context import PipelineContext
from social_pulse_ai.etl.stage_result import StageResult
from social_pulse_ai.etl.base import ETLStage
from social_pulse_ai.etl.data_quality_report import DataQualityReport

import hashlib
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple

import pandas as pd

RAW_DATA_DIR = Path("data/raw")


class BronzeStage(ETLStage):
    """Enterprise‑grade ingestion stage.

    Loads raw CSV files, gathers metadata, profiles the data and returns a
    :class:`StageResult`. The stage does **not** alter the data – it simply
    provides a faithful representation of the source files.
    """

    name = "BronzeStage"

    def __init__(self, raw_dir: Path = RAW_DATA_DIR):
        self.raw_dir = raw_dir
        # Store discovered file paths for later use.
        self._files: List[Path] = []
        self._file_metadata: List[Dict] = []

    # ---------------------------------------------------------------------
    # Helper methods – each performs a focused sub‑task.
    # ---------------------------------------------------------------------
    def discover_files(self) -> List[Path]:
        """Return a list of CSV files under ``self.raw_dir``.

        Only files with a ``.csv`` suffix are considered.
        Sub‑directories are ignored for now but can be added later.
        """
        if not self.raw_dir.exists():
            raise FileNotFoundError(f"Raw data directory not found: {self.raw_dir}")
        self._files = [
            p
            for p in self.raw_dir.iterdir()
            if p.is_file() and p.suffix.lower() == ".csv"
        ]
        return self._files

    def validate_files(self) -> List[str]:
        """Validate discovered files and collect per‑file metadata.

        Returns a list of warning messages produced during validation.
        """
        warnings: List[str] = []
        seen_names: set = set()
        for file_path in self._files:
            # Duplicate filename detection (ignoring path)
            if file_path.name in seen_names:
                warnings.append(f"Duplicate filename detected: {file_path.name}")
            else:
                seen_names.add(file_path.name)

            if not file_path.exists():
                warnings.append(f"File does not exist: {file_path}")
                continue
            if file_path.stat().st_size == 0:
                warnings.append(f"File is empty: {file_path.name}")
                continue
            # Basic encoding detection – try UTF‑8 first, fallback to latin‑1.
            try:
                with open(file_path, "r", encoding="utf-8", newline="") as f:
                    f.read(1024)
                encoding = "utf-8"
            except UnicodeDecodeError:
                encoding = "latin-1"
                warnings.append(
                    f"File {file_path.name} is not UTF‑8 encoded; using latin-1 fallback."
                )

            # Compute SHA‑256 checksum.
            checksum = self._checksum(file_path)

            meta = {
                "source_name": file_path.stem,
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
                "encoding": encoding,
                "checksum_sha256": checksum,
                "load_timestamp": datetime.utcnow().isoformat(),
                # Row and column counts will be filled after loading.
            }
            self._file_metadata.append(meta)
        return warnings

    def _checksum(self, file_path: Path, block_size: int = 65536) -> str:
        """Return the SHA‑256 checksum of a file."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for block in iter(lambda: f.read(block_size), b""):
                sha256.update(block)
        return sha256.hexdigest()

    def load_dataframe(self) -> Tuple[pd.DataFrame, List[str]]:
        """Load all discovered CSV files into a single DataFrame.

        Returns the concatenated DataFrame and a list of warnings (e.g., when a
        file could not be parsed).
        """
        warnings: List[str] = []
        df_list: List[pd.DataFrame] = []
        for meta, path_str in zip(
            self._file_metadata, [m["file_path"] for m in self._file_metadata]
        ):
            file_path = Path(path_str)
            try:
                # Prepare for future chunked loading – currently load whole file.
                df = pd.read_csv(
                    file_path,
                    encoding=meta["encoding"],
                    dtype=str,  # preserve raw values; downstream stages will cast.
                    parse_dates=False,
                    # chunksize=None  # placeholder for future chunked reads
                )
                # Add source lineage columns immediately after loading.
                df["source_file"] = file_path.name
                df["source_name"] = meta.get("source_name", "unknown")
                df["ingested_at"] = datetime.utcnow().isoformat()
                # Record row/column counts for this file.
                meta["row_count"] = len(df)
                meta["column_count"] = len(df.columns)
                df_list.append(df)
            except Exception as exc:
                warnings.append(f"Failed to read {file_path.name}: {exc}")
        if df_list:
            combined = pd.concat(df_list, ignore_index=True, sort=False)
        else:
            combined = pd.DataFrame()
        return combined, warnings

    def profile_dataframe(self, df: pd.DataFrame) -> Dict:
        """Generate a profiling report for the DataFrame.

        Includes row/column counts, null statistics, duplicate count,
        memory usage, unique row count, duplicate percentage and average row size.
        """
        if df.empty:
            return {}
        row_count = len(df)
        duplicate_count = int(df.duplicated().sum())
        profile = {
            "row_count": row_count,
            "column_count": len(df.columns),
            "null_counts": df.isnull().sum().to_dict(),
            "duplicate_count": duplicate_count,
            "duplicate_percent": (
                round(duplicate_count / row_count * 100, 2) if row_count else 0
            ),
            "unique_rows": row_count - duplicate_count,
            "memory_usage_mb": round(
                df.memory_usage(deep=True).sum() / (1024 * 1024), 2
            ),
        }
        if row_count:
            avg_row_bytes = df.memory_usage(deep=True).sum() / row_count
            profile["average_row_size_kb"] = round(avg_row_bytes / 1024, 3)
        return profile

    def generate_schema_fingerprint(self, df: pd.DataFrame) -> str:
        """Create a fingerprint hash based on column names and dtypes.

        This helps detect schema drift between runs.
        """
        if df.empty:
            return ""
        schema_str = ",".join(
            [f"{col}:{dtype}" for col, dtype in zip(df.columns, df.dtypes)]
        )
        return hashlib.sha256(schema_str.encode("utf-8")).hexdigest()

    def build_stage_result(
        self,
        df: pd.DataFrame,
        profiling: Dict,
        warnings: List[str],
        errors: List[str],
        execution_time: float,
    ) -> StageResult:
        """Construct the StageResult for this stage, including a DataQualityReport."""
        rows_in = sum(meta.get("row_count", 0) for meta in self._file_metadata)
        rows_out = len(df)
        rows_removed = rows_in - rows_out
        # Assemble a reusable quality report.
        quality_report = DataQualityReport(
            total_rows=rows_in,
            rows_out=rows_out,
            duplicate_rows=profiling.get("duplicate_count", 0),
            null_counts=profiling.get("null_counts", {}),
            warnings=warnings,
            errors=errors,
            stage_status=(
                "failed"
                if errors
                else ("completed_with_warnings" if warnings else "completed")
            ),
        )
        result = StageResult(
            dataframe=df,
            rows_in=rows_in,
            rows_out=rows_out,
            rows_removed=rows_removed,
            warnings=warnings,
            errors=errors,
            execution_time=execution_time,
            status=(
                "failed"
                if errors
                else ("completed_with_warnings" if warnings else "completed")
            ),
            metadata={
                "file_metadata": self._file_metadata,
                "profiling": profiling,
                "schema_fingerprint": self.generate_schema_fingerprint(df),
                "data_quality_report": quality_report,
            },
        )
        return result

    # ---------------------------------------------------------------------
    # ETLStage interface implementation
    # ---------------------------------------------------------------------
    def run(self, context: PipelineContext) -> PipelineContext:
        """Execute the Bronze ingestion workflow and update the context."""
        start = time.time()
        context.set_stage(self.name)
        warnings: List[str] = []
        errors: List[str] = []
        df: pd.DataFrame = pd.DataFrame()
        try:
            # 1. Discover files
            self.discover_files()
            # 2. Validate files (populates self._file_metadata)
            warnings.extend(self.validate_files())
            # 3. Load DataFrame
            df, load_warnings = self.load_dataframe()
            warnings.extend(load_warnings)
            # 4. Profile dataframe
            profiling = self.profile_dataframe(df)
            # 5. Detect schema drift if previous fingerprint exists
            prev_fp = context.metadata.get("previous_schema_fingerprint")
            curr_fp = self.generate_schema_fingerprint(df)
            if prev_fp and prev_fp != curr_fp:
                warnings.append("Schema drift detected between runs.")
            context.metadata["previous_schema_fingerprint"] = curr_fp
        except Exception as exc:
            errors.append(str(exc))
            context.logger.exception(str(exc))
            profiling = {}
        finally:
            exec_time = time.time() - start
            stage_result = self.build_stage_result(
                df, profiling, warnings, errors, exec_time
            )
            # Store result in context for downstream stages
            context.metadata["bronze"] = stage_result  # type: ignore[index]
            context.dataframe = df
            # Record generic metrics in the context
            context.update_metrics(self.name, profiling.get("row_count", 0), 0.0, 0.0)
            # Structured logging
            context.logger.info(
                "BronzeStage completed",
                extra={
                    "stage": self.name,
                    "rows_in": stage_result.rows_in,
                    "rows_out": stage_result.rows_out,
                    "execution_time_s": round(exec_time, 2),
                    "status": stage_result.status,
                },
            )
            return context


if __name__ == "__main__":
    import sys
    import pathlib

    # Ensure package root is on sys.path when this file is executed directly
    package_root = pathlib.Path(__file__).resolve().parents[4]
    if str(package_root) not in sys.path:
        sys.path.append(str(package_root))
    # Import using absolute package path
    from social_pulse_ai.etl.context import PipelineContext
    from social_pulse_ai.etl.stages.bronze import BronzeStage

    # Initialize context and run the stage
    ctx = PipelineContext()
    stage = BronzeStage()
    ctx = stage.run(ctx)
    print(
        "BronzeStage execution completed. Rows loaded:",
        (
            ctx.metadata.get("bronze", {}).rows_out
            if isinstance(ctx.metadata.get("bronze"), object)
            else "N/A"
        ),
    )
