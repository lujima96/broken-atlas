def choose_call_policy(labels, scores, capacity):
    options = []
    for cutoff in (.25, .50, .75, 1.01):
        calls = [score >= cutoff for score in scores]
        if sum(calls) > capacity:
            continue
        fp = sum(call and not y for y, call in zip(labels, calls))
        fn = sum(y and not call for y, call in zip(labels, calls))
        options.append((fp + 9 * fn, -cutoff))
    return f"{-min(options)[1]:.2f}"
