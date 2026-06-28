"""ETL base module defining the stage interface.

Every concrete ETL stage should inherit from :class:`ETLStage` and implement the
``run`` method. Optional ``before_run`` and ``after_run`` hooks allow stages to
perform setup/teardown and metric collection.
"""

from abc import ABC, abstractmethod

from .context import PipelineContext


class ETLStage(ABC):
    """Abstract base class for all ETL stages.

    Sub‑classes must provide a ``name`` attribute and implement the ``run``
    method. ``before_run`` and ``after_run`` are optional hooks that receive the
    current :class:`PipelineContext` and may mutate it.
    """

    name: str

    def before_run(self, context: PipelineContext) -> None:
        """Hook executed before the main ``run`` method.

        Default implementation does nothing. Stages can override this to
        perform validation, logging, or metric preparation.
        """
        pass

    @abstractmethod
    def run(self, context: PipelineContext) -> PipelineContext:
        """Execute the stage logic.

        Must return the (potentially modified) ``PipelineContext`` so that the
        orchestrator can pass it to the next stage.
        """
        raise NotImplementedError

    def after_run(self, context: PipelineContext) -> None:
        """Hook executed after the main ``run`` method.

        Default implementation does nothing. Use to finalize metrics, clean up
        resources, or log status.
        """
        pass
