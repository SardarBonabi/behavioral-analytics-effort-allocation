"""Representative descriptive aggregation; research under review, full code/data proprietary.

These summaries are workflow examples, not empirical results or causal estimates.
"""
import numpy as np
from allocation_features import build_allocation_features


def summarize_weekly_allocation(panel):
    """Report pooled contribution share and mean active-developer share separately.

    Each input row is one completely observed developer-week. Inactive rows count
    toward observed coverage but have undefined individual shares. No absent rows
    are filled with zeros. The pooled share weights developers by contribution
    volume; the active mean gives equal weight to developers with positive totals.
    """
    features = build_allocation_features(panel)
    with np.errstate(over="ignore", invalid="ignore"):
        summary = features.groupby("week", observed=True).agg(
            observed_developers=("developer", "size"),
            active_developers=("public_share", "count"),
            public_contributions=("public_contributions", "sum"),
            total_contributions=("total_contributions", "sum"),
            mean_active_public_share=("public_share", "mean"),
        )
    if not np.isfinite(summary[["public_contributions", "total_contributions"]].to_numpy()).all():
        raise ValueError("Weekly summary exceeds the supported numeric range")
    summary["pooled_public_share"] = summary.public_contributions.div(
        summary.total_contributions.where(summary.total_contributions.gt(0))
    )
    return summary.reset_index()
