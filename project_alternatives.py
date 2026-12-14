"""Representative entry labels. Research under review. Full code and data are proprietary."""
import pandas as pd

from collection_transforms import validate_date, validate_text
from project_breadth import covered_project_history


def build_entry_choices(records, coverage, alternatives: pd.DataFrame) -> pd.DataFrame:
    """Label a preselected set of potential new projects for conditional logit.

    Each row contains developer, project, week, as_of and pre-decision features.
    Supply canonical calendar dates and freeze eligibility and features before
    the week starts. The caller defines the candidate universe and sampling
    design. Entries outside that universe never expand the set after the fact.
    """
    keys = ["developer", "project", "week"]
    required = [*keys, "as_of"]
    reserved = {"entered", "choice_group", "first_observed_week"}
    if not alternatives.columns.is_unique or not set(required).issubset(alternatives):
        raise ValueError("Expected unique columns and dated project alternatives")
    if reserved.intersection(alternatives) or alternatives.duplicated(keys).any():
        raise ValueError("Supply unique alternatives without generated labels or groups")
    for project in alternatives["project"].unique():
        validate_text(project)
    for date in alternatives["as_of"].unique():
        validate_date(date)

    history, calendar = covered_project_history(records, coverage)
    weeks = pd.MultiIndex.from_frame(alternatives[["developer", "week"]])
    if not weeks.isin(calendar).all():
        raise ValueError("Every decision week requires verified project coverage")
    if not alternatives["as_of"].astype("string").lt(alternatives["week"].astype("string")).all():
        raise ValueError("Candidate information must precede the decision week")

    first = history.loc[history["first_observed_entry"], keys].rename(
        columns={"week": "first_observed_week"}
    )
    choices = alternatives.merge(first, on=["developer", "project"], how="left", validate="m:1")
    first_week = choices.pop("first_observed_week").astype("string")
    decision_week = choices["week"].astype("string")
    if first_week.lt(decision_week).any():
        raise ValueError("A previously joined project is in the new-project choice set")
    choices["entered"] = first_week.eq(decision_week).fillna(False).astype(int)
    return choices
