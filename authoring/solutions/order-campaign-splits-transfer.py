def normalize_history(rows):
    import pandas as pd

    frame = pd.DataFrame(rows, columns=["previous", "pdays"])
    days = frame["pdays"].replace(999, pd.NA)
    return [[int(previous), None if pd.isna(value) else int(value)]
            for previous, value in zip(frame["previous"], days)]
