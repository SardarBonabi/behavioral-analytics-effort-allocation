"""Representative descriptive aggregation; research under review, full code/data proprietary.

These summaries are workflow examples, not empirical results or causal estimates.
"""
import numpy as np
from allocation_features import PUBLIC_ACTIVITIES, build_allocation_features


def summarize_weekly_allocation(panel, *, segment_columns=()):
    """Report pooled contribution share and mean active-developer share separately.

    Each input row is one completely observed developer-week. Inactive rows count
    toward observed coverage but have undefined individual shares. No absent rows
    are filled with zeros. The pooled share weights developers by contribution
    volume; the active mean gives equal weight to developers with positive totals.
    Optional caller-supplied segment columns preserve the same denominators within
    each observed week/segment combination. Missing segment assignments fail rather
    than silently dropping observations. These are descriptive slices, not segment
    treatment effects; segment definitions and timing remain the caller's concern.
    """
    features = build_allocation_features(panel)
    if not isinstance(segment_columns, (list, tuple)) or any(
        not isinstance(name, str) or not name.strip() for name in segment_columns
    ):
        raise ValueError("Supply segment column names as a list or tuple")
    reserved = set(PUBLIC_ACTIVITIES + [
        "developer", "week", "private_contributions", "public_contributions",
        "total_contributions", "public_share", "observed_developers",
        "active_developers", "mean_active_public_share", "pooled_public_share",
    ])
    if len(set(segment_columns)) != len(segment_columns) or reserved.intersection(segment_columns):
        raise ValueError("Segment names must be unique and separate from identifiers and metrics")
    if not set(segment_columns).issubset(features.columns):
        raise ValueError("Segment column is missing")
    if features[list(segment_columns)].isna().any().any():
        raise ValueError("Segment assignments must be observed")
    keys = ["week", *segment_columns]
    with np.errstate(over="ignore", invalid="ignore"):
        summary = features.groupby(keys, observed=True).agg(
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
