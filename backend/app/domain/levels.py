"""How somebody's level is decided: a short questionnaire to start, finished projects after that."""

from dataclasses import dataclass

from app.domain.catalog import LEVELS


@dataclass(frozen=True)
class Experience:
    """Answers from the questionnaire."""

    has_finished_alone: bool
    has_worked_in_team: bool
    has_put_live: bool
    has_been_paid: bool

    @property
    def score(self) -> int:
        return sum((self.has_finished_alone, self.has_worked_in_team, self.has_put_live)) + 2 * int(
            self.has_been_paid
        )


FINISHED_FOR_INTERMEDIATE = 2
FINISHED_FOR_EXPERT = 5


def starting_level(experience: Experience) -> str:
    if experience.score >= 4:
        return "Expert"
    return "Intermediate" if experience.score >= 2 else "Beginner"


def current_level(starting: str, finished_projects: int) -> str:
    """Finished projects can raise a level. Nothing lowers it."""
    earned = "Beginner"
    if finished_projects >= FINISHED_FOR_EXPERT:
        earned = "Expert"
    elif finished_projects >= FINISHED_FOR_INTERMEDIATE:
        earned = "Intermediate"
    return max(starting, earned, key=LEVELS.index)
