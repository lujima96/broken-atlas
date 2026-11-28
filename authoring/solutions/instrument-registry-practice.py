def find_rating(names: list[str], ratings: list[int], target: str):
    from dataclasses import dataclass

    @dataclass(frozen=True)
    class Instrument:
        name: str
        rating: int

    if len(names) != len(ratings):
        return None
    registry = {}
    for name, rating in zip(names, ratings):
        registry.setdefault(name, Instrument(name, rating))
    instrument = registry.get(target)
    return None if instrument is None else instrument.rating
