from dataclasses import dataclass


@dataclass(frozen=True)
class UnifiedScenario:
    scenario_id: int
    label: str
    active: bool | None
    # The panel can report several scenarios as active at once (all those
    # whose areas match); `current` marks the one the panel shows as active.
    # None: the source doesn't say.
    current: bool | None = None

    ### Special methods
    def __hash__(self) -> int:
        return hash(self.scenario_id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, UnifiedScenario):
            return NotImplemented

        return self.scenario_id == other.scenario_id


def current_scenario(scenarios) -> UnifiedScenario | None:
    """The scenario the panel shows as active, else the first active one."""
    values = list((scenarios or {}).values())
    if any(getattr(s, "current", None) is not None for s in values):
        return next((s for s in values if s.current), None)
    return next((s for s in values if s.active), None)
