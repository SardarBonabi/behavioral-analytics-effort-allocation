"""Representative choice-set preparation; research under review.

Full research code and data are proprietary. These public checks illustrate
sample preparation, not the confidential eligibility or sampling rules.
"""
import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype, is_complex_dtype

from choice_design import validate_within_group_rank


def _validated_choices(choices: pd.DataFrame, feature_columns: list[str]) -> pd.DataFrame:
    """Apply the same input contract before reporting or filtering choice groups."""
    keys = ["developer", "week", "project"]
    reserved = set(keys + ["entered", "choice_group"])
    if not feature_columns or len(set(feature_columns)) != len(feature_columns):
        raise ValueError("Select nonempty, unique feature names")
    if reserved.intersection(feature_columns):
        raise ValueError("Exclude identifiers, outcomes and generated groups from features")
    required = keys + ["entered"] + feature_columns
    if not choices.columns.is_unique or not set(required).issubset(choices.columns):
        raise ValueError("Expected unique columns and all required fields")
    if choices[required].isna().any().any():
        raise ValueError("Resolve missing identifiers, outcomes and features")
    if choices.duplicated(keys).any():
        raise ValueError("Duplicate project alternatives")
    if not choices["entered"].isin([0, 1]).all():
        raise ValueError("entered must be binary")
    for name in feature_columns:
        values = choices[name]
        if not is_numeric_dtype(values.dtype) or is_complex_dtype(values.dtype):
            raise ValueError("Features must be real numeric values")
        if not np.isfinite(values).all():
            raise ValueError("Features must be finite")
    data = choices.copy()
    data["choice_group"] = data.groupby(["developer", "week"], sort=False, observed=True).ngroup()
    return data


def summarize_choice_support(choices: pd.DataFrame, feature_columns: list[str]) -> pd.DataFrame:
    """Show how many alternatives and entries support each developer-week.

    All-zero and all-one groups drop out of conditional estimation. A mixed
    outcome passes this screen but feature rank still needs a separate check.
    The diagnostic remains available when no group can support a fit.
    """
    data = _validated_choices(choices, feature_columns)
    data["entered"] = data["entered"].astype("int64")
    groups = data.groupby(["developer", "week"], observed=True, sort=False)
    support = groups.agg(alternatives=("project", "size"), entries=("entered", "sum"))
    support["outcome_support"] = np.select(
        [support["entries"].eq(0), support["entries"].eq(support["alternatives"])],
        ["none_entered", "all_entered"],
        default="mixed",
    )
    return support.reset_index()


def prepare_choice_sets(choices: pd.DataFrame, feature_columns: list[str]) -> pd.DataFrame:
    """Return observed groups with binary outcome variation and a usable design.

    Within-group centering is used only to check identification; returned features
    retain their original scale. Full column rank is necessary, not sufficient,
    for reliable fitting: separation and convergence still require model checks.
    """
    data = _validated_choices(choices, feature_columns)
    variation = data.groupby("choice_group")["entered"].transform("nunique")
    eligible = data.loc[variation.eq(2)].copy()
    if eligible.empty:
        raise ValueError("No groups with within-group outcome variation")
    validate_within_group_rank(eligible[feature_columns], eligible["choice_group"])
    return eligible
