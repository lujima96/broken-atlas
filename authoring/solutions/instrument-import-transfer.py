def export_sites(rows: list[list]):
    import csv
    from io import StringIO

    target = StringIO(newline="")
    writer = csv.writer(target, lineterminator="\n")
    writer.writerow(["site", "charge"])
    writer.writerows(rows)
    return target.getvalue()
