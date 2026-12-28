"""Representative breadth metrics. Research under review. Full code and data are proprietary."""
import numpy as np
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


def summarize_project_concentration(records, coverage: pd.DataFrame) -> pd.DataFrame:
    """Measure how evenly weekly contributions are spread across projects.

    The effective project count is the reciprocal of the sum of squared
    project shares. Two equally active projects count as two. With activity
    concentrated in one project, the measure approaches one. Shares use
    verified project detail only and remain undefined for inactive weeks.
    """
    history, calendar = covered_project_history(records, coverage)
    keys = ["developer", "week"]
    volume = history["contributions"].astype("float64")
    groups = [history[key] for key in keys]
    total = volume.groupby(groups).transform("sum")
    if not np.isfinite(total).all():
        raise ValueError("Weekly project volume exceeds the supported numeric range")

    # Project activity already combines categories and excludes zero counts.
    share = volume.div(total)
    summary = history.assign(share=share, squared=share.pow(2)).groupby(keys).agg(
        active_projects=("project", "size"),
        largest_project_share=("share", "max"),
        concentration=("squared", "sum"),
    )
    summary["effective_projects"] = 1 / summary["concentration"]
    weekly = summary.reindex(calendar)
    weekly["active_projects"] = weekly["active_projects"].fillna(0).astype("int64")
    return weekly.reset_index()
