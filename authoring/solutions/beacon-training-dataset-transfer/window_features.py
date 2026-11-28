import numpy as np
import pandas as pd

from clean_events import EVENT_FIELDS

WINDOW_MINUTES = 120
FEATURE_FIELDS = ("beacon", "cutoff", "count", "mean_charge", "std_charge")


def build_features(events, cutoffs):
    frame = pd.DataFrame(events, columns=list(EVENT_FIELDS))
    observed_at = pd.to_datetime(frame["observed_at"], utc=True)
    window = pd.Timedelta(minutes=WINDOW_MINUTES)
    rows = []
    for anchor in cutoffs:
        cutoff = pd.Timestamp(anchor["cutoff"])
        selected = frame.loc[
            (frame["beacon"] == anchor["beacon"])
            & (observed_at >= cutoff - window)
            & (observed_at < cutoff),
            "charge",
        ].to_numpy(dtype="float64")
        rows.append({
            **anchor,
            "count": len(selected),
            "mean_charge": f"{np.mean(selected):.2f}" if len(selected) else "",
            "std_charge": f"{np.std(selected, ddof=0):.2f}" if len(selected) else "",
        })
    return rows
