# metrics/base.py — Abstract base for all metric plugins

class MetricPlugin:
    """Base class for all KPI metric plugins.
    
    Subclasses must define:
        name (str): unique identifier
        description (str): human-readable description
        run(self, dataset: dict) -> dict: compute and return KPI results
    """

    name = ''
    description = ''

    def run(self, dataset: dict) -> dict:
        raise NotImplementedError
