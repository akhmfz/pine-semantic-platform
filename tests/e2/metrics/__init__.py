# metrics/__init__.py — Metric plugin registry
# Add new metrics by creating a file and importing here.

from .persistence import PersistenceMetric
from .forward_return import ForwardReturnMetric
from .rank_correlation import RankCorrelationMetric
from .whipsaw import WhipsawMetric
from .stability import StabilityMetric
from .churn import ChurnMetric
from .coverage import CoverageMetric

METRICS = [
    PersistenceMetric(),
    ForwardReturnMetric(),
    RankCorrelationMetric(),
    WhipsawMetric(),
    StabilityMetric(),
    ChurnMetric(),
    CoverageMetric(),
]
