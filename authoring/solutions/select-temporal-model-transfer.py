def choose_candidate(scores):
    return min(scores, key=lambda name: (-sum(scores[name])/len(scores[name]), name)) if scores else None
