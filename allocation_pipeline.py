"""Representative collection-to-feature adapter; research under review.

Full research code/data are proprietary. Only normalized, de-identified weekly
records are accepted; private source adapters and identity mappings are absent.
"""
import pandas as pd
from allocation_features import PUBLIC_ACTIVITIES, build_allocation_features
from collection_transforms import normalize_page


def allocation_features_from_records(records):
    """Validate coverage and map collection fields into the analysis interface.

    Pass records from one study snapshot. Cross-snapshot reconciliation remains
    the caller's responsibility. Duplicate developer-weeks fail rather than being
    summed, and incomplete collection never becomes an inactive observation.
    """
    rows = ({**record.values, "record_key": record.key} for record in records)
    validated = normalize_page("weekly_activity", rows)
    columns = ["developer_key", "week", *PUBLIC_ACTIVITIES, "private_contributions"]
    panel = pd.DataFrame([record.values for record in validated], columns=columns)
    # An empty result still carries the numeric schema expected by feature code.
    if panel.empty:
        panel[PUBLIC_ACTIVITIES + ["private_contributions"]] = panel[
            PUBLIC_ACTIVITIES + ["private_contributions"]
        ].astype("int64")
    panel = panel.rename(columns={"developer_key": "developer"})
    return build_allocation_features(panel)
