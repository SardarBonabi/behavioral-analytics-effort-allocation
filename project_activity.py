"""Representative participation adapter. Research under review. Full code and data are proprietary."""
from collections import Counter

import pandas as pd

from collection_transforms import normalize_page


def project_week_activity(records) -> pd.DataFrame:
    """Collapse normalized activity categories into active developer-project-weeks.

    Supply one snapshot with event references already deduplicated. Each
    category has one count per project and week. A zero count provides no
    evidence of participation. Project detail can cover less than weekly totals.
    """
    rows = ({**record.values, "record_key": record.key} for record in records)
    totals = Counter()
    seen = set()
    for record in normalize_page("participation", rows):
        values = record.values
        key = (values["developer_key"], values["repository_key"], values["week"])
        category = (*key, values["activity_type"])
        if category in seen:
            raise ValueError("Duplicate activity category for a developer-project-week")
        seen.add(category)
        if values["count"]:
            totals[key] += values["count"]

    return pd.DataFrame.from_records(
        [(*key, count) for key, count in totals.items()],
        columns=["developer", "project", "week", "contributions"],
    )
