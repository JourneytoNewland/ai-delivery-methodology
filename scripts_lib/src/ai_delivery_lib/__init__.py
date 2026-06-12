"""ai-delivery-lib: AI 项目交付方法论 — 共享评分与推荐核心库"""

__version__ = "1.5.0"

from .scoring import (
    ScoreResult,
    ScoringError,
    ALL_KEYS,
    VALUE_KEYS,
    MATURITY_KEYS,
    VALUE_LABELS,
    MATURITY_LABELS,
    QUADRANTS,
    LANE_ORDER,
    validate_scores,
    determine_quadrant,
    compute,
    parse_score_seq,
)
from .architecture import (
    ArchDecision,
    LAYERS,
    pick_layer,
    recommend,
)

__all__ = [
    "__version__",
    # scoring
    "ScoreResult", "ScoringError",
    "ALL_KEYS", "VALUE_KEYS", "MATURITY_KEYS",
    "VALUE_LABELS", "MATURITY_LABELS",
    "QUADRANTS", "LANE_ORDER",
    "validate_scores", "determine_quadrant", "compute", "parse_score_seq",
    # architecture
    "ArchDecision", "LAYERS", "pick_layer", "recommend",
]
