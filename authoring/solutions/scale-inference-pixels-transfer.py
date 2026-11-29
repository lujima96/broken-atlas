def format_choice(scores, version):
    if not scores:
        return None
    label = max(range(len(scores)), key=scores.__getitem__)
    return {"version": version, "class_id": label}
