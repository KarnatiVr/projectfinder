"""How well a person fits a project. This is the heart of Karma Sphere.

Every point has a reason people can read. If you change a weight, `test_matching.py` checks
that they still add up to 100.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.domain.catalog import LEVELS, name_days

SKILL, HOURS, DAYS, LEVEL, INTEREST, LANGUAGE = 35, 15, 15, 15, 10, 10
ENOUGH_SHARED_DAYS = 2


@dataclass(frozen=True)
class Person:
    skills: Mapping[str, bool]  # skill -> is there proof?
    level: str
    hours: int
    days: Sequence[int]
    languages: Sequence[str]
    interests: Sequence[str]


@dataclass(frozen=True)
class Opening:
    """What a project asks for. `roles` holds the skills of each role that is still open."""

    roles: Sequence[Sequence[str]]
    topic: str
    level: str
    hours: int
    days: Sequence[int]
    languages: Sequence[str]


@dataclass(frozen=True)
class Reason:
    key: str
    text: str
    points: int
    out_of: int
    is_met: bool


@dataclass(frozen=True)
class Fit:
    reasons: tuple[Reason, ...]

    @property
    def score(self) -> int:
        return sum(reason.points for reason in self.reasons)

    @property
    def gaps(self) -> tuple[Reason, ...]:
        """What stands in the way. An interest is a bonus, so missing one is not a gap."""
        return tuple(r for r in self.reasons if not r.is_met and r.key != "interest")

    @property
    def is_strong(self) -> bool:
        return not self.gaps


class Matcher:
    def __init__(self, person: Person) -> None:
        self._person = person

    def fit(self, opening: Opening) -> Fit:
        return Fit(
            (
                self._skill(opening),
                self._hours(opening),
                self._days(opening),
                self._level(opening),
                self._language(opening),
                self._interest(opening),
            )
        )

    def _skill(self, opening: Opening) -> Reason:
        known = self._person.skills

        def worth(role: Sequence[str]) -> float:
            """Proof counts in full, a claim counts half."""
            total = sum(1.0 if known[skill] else 0.5 for skill in role if skill in known)
            return total / len(role)

        best = max(opening.roles, key=worth, default=())
        if not best:
            return Reason("skill", "Every role is taken", 0, SKILL, False)
        points = round(SKILL * worth(best))
        proven = [skill for skill in best if known.get(skill)]
        claimed = [skill for skill in best if skill in known and not known[skill]]
        if proven:
            missing = [skill for skill in best if skill not in proven]
            if not missing:
                return Reason("skill", f"You know {_list(proven)}, with proof", points, SKILL, True)
            text = f"You know {_list(proven)}. Missing or without proof: {_list(missing)}"
            return Reason("skill", text, points, SKILL, len(proven) >= len(missing))
        if claimed:
            return Reason(
                "skill", f"You listed {_list(claimed)}, but without proof", points, SKILL, False
            )
        return Reason("skill", f"It needs {_list(best)}, which you haven’t added", 0, SKILL, False)

    def _hours(self, opening: Opening) -> Reason:
        have, need = self._person.hours, opening.hours
        if have >= need:
            text = f"You have {have} hours, it needs {need}"
            return Reason("hours", text, HOURS, HOURS, True)
        text = f"It needs {need} hours a week, you have {have}"
        return Reason("hours", text, round(HOURS * have / need), HOURS, False)

    def _days(self, opening: Opening) -> Reason:
        shared = sorted(set(self._person.days) & set(opening.days))
        needed = min(ENOUGH_SHARED_DAYS, len(opening.days))
        points = round(DAYS * len(shared) / len(opening.days))
        if len(shared) >= needed:
            return Reason(
                "days", f"You’re free on the same days: {name_days(shared)}", points, DAYS, True
            )
        text = (
            f"You share only one free day: {name_days(shared)}"
            if shared
            else "You’re free on different days"
        )
        return Reason("days", text, points, DAYS, False)

    def _level(self, opening: Opening) -> Reason:
        gap = LEVELS.index(opening.level) - LEVELS.index(self._person.level)
        if gap <= 0:
            return Reason("level", f"Right for your level ({opening.level})", LEVEL, LEVEL, True)
        text = f"Made for {opening.level} level, you’re {self._person.level}"
        return Reason("level", text, LEVEL // 3 if gap == 1 else 0, LEVEL, False)

    def _language(self, opening: Opening) -> Reason:
        shared = [lang for lang in opening.languages if lang in self._person.languages]
        if not shared:
            return Reason("language", "You don’t share a language", 0, LANGUAGE, False)
        spoken = next((lang for lang in shared if lang != "English"), shared[0])
        return Reason("language", f"You both speak {spoken}", LANGUAGE, LANGUAGE, True)

    def _interest(self, opening: Opening) -> Reason:
        if opening.topic in self._person.interests:
            text = f"{opening.topic} is one of your interests"
            return Reason("interest", text, INTEREST, INTEREST, True)
        return Reason("interest", f"{opening.topic} isn’t in your interests", 0, INTEREST, False)


def _list(words: Sequence[str], last: str = "and") -> str:
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} {last} {words[-1]}"
