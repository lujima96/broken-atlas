def available_fields(record):
    return {name: record[name] for name in ("job", "previous", "poutcome") if name in record}
