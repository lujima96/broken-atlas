def versions_match(expected, actual):
    return all(actual.get(k)==v for k,v in expected.items())
