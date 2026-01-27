"""SOC Detection Pipeline."""

from .schemas import Alert, Incident, NormalizedEvent, Rule, RuleMatch, SeverityLevel
from .utils import (
    count_matches,
    ensure_path,
    format_timestamp,
    get_logger,
    safe_get,
    setup_logging,
    time_in_window,
)

__version__ = "0.0.1"

__all__ = [
    "NormalizedEvent",
    "Rule",
    "RuleMatch",
    "Alert",
    "Incident",
    "SeverityLevel",
    "setup_logging",
    "get_logger",
    "ensure_path",
    "safe_get",
    "format_timestamp",
    "time_in_window",
    "count_matches",
]


