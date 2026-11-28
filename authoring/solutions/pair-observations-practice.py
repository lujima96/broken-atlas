def active_sites(names, charges, minimum):
    if len(names) != len(charges):
        return None
    return [name for name, charge in zip(names, charges) if charge >= minimum]
