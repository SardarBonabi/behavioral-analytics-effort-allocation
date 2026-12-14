"""Representative breadth metrics. Research under review. Full code and data are proprietary."""
import pandas as pd
from pandas.api.types import is_bool_dtype

from collection_transforms import validate_date, validate_text
from project_history import build_project_history


def covered_project_history(records, coverage: pd.DataFrame):
    """Require explicit project-detail coverage for every supplied developer-week.

    The caller supplies a calendar of verified detail collection. Weekly
    aggregate coverage alone cannot establish whether project detail is complete.
    """
    keys = ["developer", "week"]
    required = [*keys, "detail_complete"]
    if not coverage.columns.is_unique or not set(required).issubset(coverage.columns):
        raise ValueError("Expected developer, week and detail_complete")
    complete = coverage["detail_complete"]
    if not is_bool_dtype(complete) or complete.isna().any() or not complete.all():
        raise ValueError("Resolve incomplete project detail before measuring breadth")
    for developer in coverage["developer"].unique():
        validate_text(developer)
    for week in coverage["week"].unique():
        validate_date(week)
    calendar = pd.MultiIndex.from_frame(coverage[keys])
    if not calendar.is_unique:
        raise ValueError("Duplicate developer-week in coverage calendar")

    history = build_project_history(records)
    observed = pd.MultiIndex.from_frame(history[keys])
    if not observed.isin(calendar).all():
        raise ValueError("Project activity falls outside verified coverage")
    return history, calendar


def summarize_project_breadth(records, coverage: pd.DataFrame) -> pd.DataFrame:
    """Count distinct active, new and returning projects per covered week.

    A verified week with no participation gets zero counts. Weeks absent
    from the calendar stay absent. New means first observed in supplied history.
    """
    history, calendar = covered_project_history(records, coverage)
    counts = history.groupby(["developer", "week"]).agg(
        active_projects=("project", "size"),
        new_projects=("first_observed_entry", "sum"),
    )
    weekly = counts.reindex(calendar, fill_value=0)
    weekly["returning_projects"] = weekly["active_projects"] - weekly["new_projects"]
    weekly["entered_any_project"] = weekly["new_projects"].gt(0)
    return weekly.reset_index()
