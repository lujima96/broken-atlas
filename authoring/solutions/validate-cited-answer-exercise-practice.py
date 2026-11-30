def unknown_ids(citations, passages):
    return sorted(set(citations)-set(passages))
