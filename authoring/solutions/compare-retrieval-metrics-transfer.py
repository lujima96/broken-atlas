def safe_cutoff(negative_scores):
    if not negative_scores:
        return None
    scores = [score for score in negative_scores if score is not None]
    for candidate in [step / 100 for step in range(0, 101, 5)] + [1.01]:
        if all(score < candidate for score in scores):
            return f"{candidate:.2f}"
