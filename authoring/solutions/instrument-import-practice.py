def accepted_charges(text: str):
    import csv
    from io import StringIO

    reader = csv.DictReader(StringIO(text))
    if reader.fieldnames != ["site", "charge"]:
        return None
    charges = []
    for row in reader:
        site = row["site"]
        charge = row["charge"]
        if None in row or site is None or not site.strip() or charge is None:
            continue
        try:
            parsed = int(charge)
        except ValueError:
            continue
        if parsed >= 0:
            charges.append(parsed)
    return charges
