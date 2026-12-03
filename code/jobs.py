"""Background-job convenience functions."""
from pipelines import execute_pipeline
from process_manager import reap_background_jobs


def execute_background(commands, state, source: str = "") -> int:
    return execute_pipeline(commands, state, background=True, source=source)


__all__ = ["execute_background", "reap_background_jobs"]
