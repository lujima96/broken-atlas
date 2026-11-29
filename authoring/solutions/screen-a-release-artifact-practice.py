def ready_candidate(expected, observed, load_ok):
    return bool(expected and expected == observed and load_ok)
