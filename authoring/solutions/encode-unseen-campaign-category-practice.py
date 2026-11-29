def encode_jobs(training, later):
    from sklearn.preprocessing import OneHotEncoder

    if not later:
        return []
    encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    encoder.fit([[value] for value in training])
    result = encoder.transform([[value] for value in later])
    return result.astype(int).tolist()
