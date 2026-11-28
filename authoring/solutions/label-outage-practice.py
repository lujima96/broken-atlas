def has_outage(beacon, cutoff_hour, outages):
    return any(name == beacon and cutoff_hour <= hour < cutoff_hour + 24 for name, hour in outages)
