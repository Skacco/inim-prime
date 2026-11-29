from dataclasses import dataclass


@dataclass(frozen=True)
class UnifiedScenario:
    scenario_id: int
    label: str
    active: bool | None
    # The panel can report several scenarios as active at once (all those
    # whose areas match); `current` marks the one last activated.
    current: bool = False

    ### Special methods
    def __hash__(self) -> int:
        return hash(self.scenario_id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, UnifiedScenario):
            return NotImplemented

        return self.scenario_id == other.scenario_id


def current_scenario(scenarios) -> UnifiedScenario | None:
    """The scenario marked current, else the first active one."""
    active = [s for s in (scenarios or {}).values() if s.active]
    return next((s for s in active if getattr(s, "current", False)), active[0] if active else None)
