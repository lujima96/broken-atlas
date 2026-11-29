def slice_decisions(rows, threshold):
    result = {name: {"rows":0, "fp":0, "fn":0} for name in ("prior_contact","no_prior_contact")}
    for history, score, label in rows:
        counts = result["prior_contact" if history else "no_prior_contact"]
        call = score >= threshold
        counts["rows"] += 1
        counts["fp"] += int(call and not label)
        counts["fn"] += int(label and not call)
    return result
