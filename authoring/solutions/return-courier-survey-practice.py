def courier_survey(sites, charges):
    if len(sites) != len(charges):
        return None
    accepted = {}
    skipped = 0
    for site, charge in zip(sites, charges):
        if not site or charge < 0:
            skipped += 1
            continue
        if site in accepted:
            skipped += 1
            continue
        accepted[site] = charge
    mean = None
    if accepted:
        mean = f"{sum(accepted.values()) / len(accepted):.2f}"
    return {"sites": list(accepted), "skipped": skipped, "mean": mean}
