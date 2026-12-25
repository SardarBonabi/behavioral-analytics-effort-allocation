"""Representative descriptive aggregation; research under review, full code/data proprietary.

These summaries are workflow examples, not empirical results or causal estimates.
"""
import numpy as np
import pandas as pd

from allocation_features import PUBLIC_ACTIVITIES, build_allocation_features


def _summary_inputs(panel, segment_columns):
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
    return features, ["week", *segment_columns]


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
    features, keys = _summary_inputs(panel, segment_columns)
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


def summarize_activity_mix(panel, *, segment_columns=()):
    """Break pooled weekly activity into seven public categories and a private total.

    Each row reports one category within a week and optional segment. Its share
    uses all contributions in that group, so the seven public shares sum to the
    pooled public share. Zero-volume groups have undefined shares. A developer
    may contribute to multiple categories, so contributor counts can overlap.
    """
    features, keys = _summary_inputs(panel, segment_columns)
    if {"activity", "contributions", "contributors", "share_of_total"}.intersection(keys):
        raise ValueError("Segment names must be separate from activity mix fields")

    activities = [*PUBLIC_ACTIVITIES, "private_contributions"]
    counts = features[[*activities, "total_contributions"]].astype("float64")
    groups = [features[key] for key in keys]
    with np.errstate(over="ignore", invalid="ignore"):
        volumes = counts.groupby(groups, observed=True).sum()
    if not np.isfinite(volumes.to_numpy()).all():
        raise ValueError("Weekly summary exceeds the supported numeric range")

    # Aggregate before reshaping to avoid expanding every developer-week eightfold.
    contributors = features[activities].gt(0).groupby(groups, observed=True).sum()
    total = volumes["total_contributions"]
    denominator = total.where(total.gt(0))
    parts = []
    for activity in activities:
        parts.append(pd.DataFrame({
            "activity": activity,
            "contributions": volumes[activity],
            "contributors": contributors[activity],
            "total_contributions": total,
            "share_of_total": volumes[activity].div(denominator),
        }))
    return pd.concat(parts).reset_index()


def summarize_visibility(panel, *, segment_columns=()):
    """Count developers by public and private participation in each observed week.

    The four groups are mutually exclusive. A developer with zero contributions
    is inactive only when the input week is complete. Compare the counts with
    weekly allocation shares to distinguish participation from volume.
    """
    features, keys = _summary_inputs(panel, segment_columns)
    categories = ["public_only", "private_only", "both", "inactive"]
    if set(categories).intersection(keys):
        raise ValueError("Segment names must be separate from visibility counts")

    public = features["public_contributions"].gt(0)
    private = features["private_contributions"].gt(0)
    flags = pd.DataFrame({
        "public_only": public & ~private,
        "private_only": private & ~public,
        "both": public & private,
        "inactive": ~public & ~private,
    })
    groups = [features[key] for key in keys]
    counts = flags.groupby(groups, observed=True).sum()
    counts["observed_developers"] = counts[categories].sum(axis=1)
    return counts.reset_index()
