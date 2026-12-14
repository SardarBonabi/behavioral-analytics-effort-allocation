"""Representative project history. Research under review. Full code and data are proprietary."""
import pandas as pd

from project_activity import project_week_activity


def build_project_history(records) -> pd.DataFrame:
    """Separate first observed participation from subsequent active weeks.

    Supply the available history before restricting the analysis window.
    Earlier activity outside the observation period can make a returning
    contributor look new. Counts refer to active weeks, including across gaps.
    """
    activity = project_week_activity(records)
    # The collection contract requires calendar dates in YYYY-MM-DD order.
    history = activity.sort_values(["developer", "project", "week"], ignore_index=True)
    pairs = history.groupby(["developer", "project"], sort=False)
    history["prior_active_weeks"] = pairs.cumcount()
    history["first_observed_entry"] = history["prior_active_weeks"].eq(0)
    return history
