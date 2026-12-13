"""Registry importing all 8 core SQLAlchemy ORM models so Base.metadata sees all tables."""

from modules.benchmark.models import Experiment
from modules.evaluation.models import AutomaticMetric, HumanRating, Score
from modules.prompt.models import Task
from modules.run.models import GeneratedProject, Run, Screenshot

__all__ = [
    "AutomaticMetric",
    "Experiment",
    "GeneratedProject",
    "HumanRating",
    "Run",
    "Score",
    "Screenshot",
    "Task",
]
