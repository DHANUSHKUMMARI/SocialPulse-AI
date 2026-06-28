# Run the ETL pipeline with Bronze and Validation stages

import sys
import pathlib

# Ensure package root is in sys.path
package_root = pathlib.Path(__file__).resolve().parent
if str(package_root) not in sys.path:
    sys.path.append(str(package_root))

from social_pulse_ai.etl.orchestrator import ETLPipeline
from social_pulse_ai.etl.stages.bronze import BronzeStage
from social_pulse_ai.etl.stages.validation import ValidationStage
from social_pulse_ai.etl.stages.cleaning import CleaningStage


def main():
    pipeline = ETLPipeline([BronzeStage(), ValidationStage(), CleaningStage()])
    context = pipeline.run()
    # Print a summary of results
    print("Pipeline completed. Stage metrics:")
    for stage, metrics in context.metrics.items():
        print(f"- {stage}: {metrics}")


if __name__ == "__main__":
    main()
