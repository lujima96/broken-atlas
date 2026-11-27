def clean_charge(text):
    try:
        charge = int(text)
    except ValueError:
        return None
    if charge < 0:
        return None
    return charge
