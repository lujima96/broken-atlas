def missing_by_site(rows):
    import pandas as pd

    frame = pd.DataFrame(rows, columns=["beacon", "charge"])
    frame["missing"] = frame["charge"].isna() | (frame["charge"] == "")
    return [
        [name, len(group), int(group["missing"].sum())]
        for name, group in frame.groupby("beacon", sort=True)
    ]
