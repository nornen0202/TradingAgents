"""Preregistered C5 grid and selection parameters. Order breaks Sharpe ties."""
from dataclasses import dataclass
from datetime import date
from itertools import product


TRAIN_START = date(2026, 9, 1)
TRAIN_END = date(2026, 10, 31)
EVALUATION_START = date(2026, 11, 1)
ATR_SESSIONS = 14
MIN_SHARPE_SESSIONS = 4
SHARPE_TIE_DECIMALS = 12


@dataclass(frozen=True)
class ExitDesign:
    stop: str
    atr_multiple: float | None
    target: str
    time_stop_sessions: int

    @property
    def key(self) -> str:
        return f"{self.stop}/{self.target}/{self.time_stop_sessions}"


EXIT_DESIGNS = tuple(
    ExitDesign(stop, multiple, target, sessions)
    for (stop, multiple), target, sessions in product(
        (("policy", None), ("atr1.5", 1.5), ("atr2.0", 2.0), ("atr2.5", 2.5)),
        ("policy", "none"),
        (10, 20),
    )
)
