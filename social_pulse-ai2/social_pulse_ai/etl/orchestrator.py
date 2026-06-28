"""ETL orchestrator that runs a configurable pipeline of ETL stages.

The orchestrator expects a list of instantiated stage objects (sub‑classes of
:class:`ETLStage`). It executes each stage in order, invoking optional
``before_run`` and ``after_run`` hooks, updating the :class:`PipelineContext`
with the current stage name, timing information, and metrics.
"""

import time
from typing import List

from .base import ETLStage
from .context import PipelineContext

# Import stage classes
from .stages.bronze import BronzeStage
from .stages.validation import ValidationStage
from .stages.cleaning import CleaningStage
from .stages.normalization import NormalizationStage
from .stages.feature_engineering import FeatureEngineeringStage
from social_pulse_ai.warehouse.loader import WarehouseLoaderStage


class ETLPipeline:
    """Execute a sequence of ETL stages.

    Parameters
    ----------
    stages:
        Ordered list of stage instances.
    pipeline_version:
        Version identifier for the pipeline (e.g., git tag). It is stored in the
        ``PipelineContext`` and can be used for auditability.
    """

    def __init__(self, stages: List[ETLStage], pipeline_version: str = "v0.1.0"):
        self.stages = stages
        self.pipeline_version = pipeline_version

    def run(self, initial_context: PipelineContext = None) -> PipelineContext:
        """Run the pipeline and return the final ``PipelineContext``.

        If ``initial_context`` is not provided, a fresh ``PipelineContext`` is
        created. The orchestrator updates the context with the pipeline version
        and records the start time.
        """
        if initial_context is None:
            context = PipelineContext(pipeline_version=self.pipeline_version)
        else:
            context = initial_context
            # Ensure the pipeline version is stored for consistency.
            context.pipeline_version = self.pipeline_version

        context.logger.info(
            f"Starting ETL pipeline with {len(self.stages)} stages (pipeline_version={self.pipeline_version})"
        )

        for stage in self.stages:
            stage_name = getattr(stage, "name", stage.__class__.__name__)
            context.set_stage(stage_name)

            # ---- before_run hook ----
            try:
                stage.before_run(context)
            except Exception as exc:
                context.logger.exception(f"Stage {stage_name} before_run failed: {exc}")
                raise

            # ---- main run ----
            start = time.time()
            try:
                context = stage.run(context)
            except Exception as exc:
                context.logger.exception(f"Stage {stage_name} run failed: {exc}")
                raise
            duration = time.time() - start

            # ---- after_run hook ----
            try:
                stage.after_run(context)
            except Exception as exc:
                context.log_warning(f"Stage {stage_name} after_run raised: {exc}")

            # Record generic metrics for the stage (rows processed etc.) if the
            # stage has populated ``context.metrics[stage_name]``; otherwise we
            # add a placeholder with execution time.
            if stage_name not in context.metrics:
                context.metrics[stage_name] = {
                    "duration_seconds": duration,
                    "status": "completed",
                }
            else:
                # Ensure duration is captured even if stage set its own metrics.
                context.metrics[stage_name]["duration_seconds"] = duration

            context.logger.info(f"Completed stage {stage_name} in {duration:.2f}s")

        context.logger.info("ETL pipeline finished successfully")
        print("done")
        return context


if __name__ == "__main__":
    # Assemble the pipeline with the new WarehouseLoaderStage
    pipeline = ETLPipeline(
        stages=[
            BronzeStage(),
            ValidationStage(),
            CleaningStage(),
            NormalizationStage(),
            FeatureEngineeringStage(),
            WarehouseLoaderStage(),
        ],
        pipeline_version="v1.0.0",
    )
    pipeline.run()
