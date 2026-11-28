def team_assignments(pairs: list[list[str]]):
    from dataclasses import dataclass, field

    @dataclass
    class Team:
        name: str
        tags: list[str] = field(default_factory=list)

    teams = {}
    for name, tag in pairs:
        if not name or not tag:
            continue
        if name not in teams:
            teams[name] = Team(name)
        teams[name].tags.append(tag)
    return {name: team.tags for name, team in teams.items()}
