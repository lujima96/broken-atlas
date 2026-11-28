def recent_charges(rows, beacon, cutoff):
    import pandas as pd

    frame = pd.DataFrame(rows, columns=["beacon", "observed_at", "charge"])
    observed = pd.to_datetime(frame["observed_at"], utc=True)
    end = pd.Timestamp(cutoff)
    start = end - pd.Timedelta(minutes=60)
    return frame.loc[
        (frame["beacon"] == beacon) & (observed >= start) & (observed < end),
        "charge",
    ].tolist()
