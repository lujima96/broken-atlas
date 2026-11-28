def read_sites(text: str):
    import csv
    from io import StringIO

    return [row["site"] for row in csv.DictReader(StringIO(text))]
