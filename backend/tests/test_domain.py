"""The rules on their own, with no database."""

from datetime import UTC, datetime, timedelta

import pytest

from app.domain import matching
from app.domain.accountability import QUESTIONS, wrong_answers
from app.domain.catalog import GITHUB_LANGUAGES, SKILLS
from app.domain.checkins import current_week, is_on_trial, is_quiet, missed_in_a_row
from app.domain.levels import Experience, current_level, starting_level
from app.domain.matching import Matcher, Opening, Person
from app.domain.setup import commit_id, live_address, repo_name, scan_key

START = datetime(2027, 1, 1, tzinfo=UTC)


def person(**changes: object) -> Person:
    base = {
        "skills": {"React": True},
        "level": "Beginner",
        "hours": 8,
        "days": [1, 3, 5],
        "languages": ["Telugu", "English"],
        "interests": ["Food"],
    }
    return Person(**{**base, **changes})  # type: ignore[arg-type]


def opening(**changes: object) -> Opening:
    base = {
        "roles": [["React"]],
        "topic": "Food",
        "level": "Beginner",
        "hours": 6,
        "days": [1, 3],
        "languages": ["Telugu"],
    }
    return Opening(**{**base, **changes})  # type: ignore[arg-type]


def test_weights_add_up_to_100() -> None:
    weights = (
        matching.SKILL,
        matching.HOURS,
        matching.DAYS,
        matching.LEVEL,
        matching.INTEREST,
        matching.LANGUAGE,
    )
    assert sum(weights) == 100


def test_a_perfect_fit_scores_100() -> None:
    fit = Matcher(person()).fit(opening())
    assert fit.score == 100
    assert fit.is_strong


def test_a_claimed_skill_counts_half_and_is_a_gap() -> None:
    fit = Matcher(person(skills={"React": False})).fit(opening())
    assert [gap.text for gap in fit.gaps] == ["You listed React, but without proof"]
    assert fit.score == 100 - matching.SKILL + round(matching.SKILL / 2)


def test_a_role_with_several_skills_says_what_is_missing() -> None:
    half = Matcher(person()).fit(opening(roles=[["React", "Node.js"]]))
    assert half.reasons[0].text == "You know React. Missing or without proof: Node.js"
    assert half.is_strong
    third = Matcher(person()).fit(opening(roles=[["React", "Node.js", "SQL"]]))
    assert [gap.key for gap in third.gaps] == ["skill"]


def test_the_best_open_role_counts() -> None:
    fit = Matcher(person()).fit(opening(roles=[["Figma"], ["React"]]))
    assert fit.is_strong


def test_a_missing_interest_is_not_a_gap() -> None:
    fit = Matcher(person(interests=[])).fit(opening())
    assert fit.is_strong
    assert fit.score == 90


@pytest.mark.parametrize(
    ("changes", "gap"),
    [
        ({"hours": 4}, "It needs 6 hours a week, you have 4"),
        ({"days": [3]}, "You share only one free day: Thu"),
        ({"days": [6]}, "You’re free on different days"),
        ({"languages": ["Tamil"]}, "You don’t share a language"),
        ({"skills": {}}, "It needs React, which you haven’t added"),
    ],
)
def test_each_gap_says_what_is_wrong(changes: dict[str, object], gap: str) -> None:
    fit = Matcher(person(**changes)).fit(opening())
    assert [reason.text for reason in fit.gaps] == [gap]


def test_beginners_are_told_when_a_project_is_above_their_level() -> None:
    fit = Matcher(person()).fit(opening(level="Expert"))
    assert [gap.key for gap in fit.gaps] == ["level"]
    assert Matcher(person(level="Expert")).fit(opening()).is_strong


def test_starting_level() -> None:
    assert starting_level(Experience(False, False, False, False)) == "Beginner"
    assert starting_level(Experience(True, True, False, False)) == "Intermediate"
    assert starting_level(Experience(True, False, True, True)) == "Expert"


def test_finished_projects_raise_a_level_and_nothing_lowers_it() -> None:
    assert current_level("Beginner", 1) == "Beginner"
    assert current_level("Beginner", 2) == "Intermediate"
    assert current_level("Beginner", 5) == "Expert"
    assert current_level("Expert", 0) == "Expert"


def test_check_ins_that_were_missed() -> None:
    def missed(days: int, done: set[int]) -> int:
        return missed_in_a_row(START, START + timedelta(days=days), done)

    assert missed(6, set()) == 0  # the first week isn't over
    assert missed(8, set()) == 1
    assert missed(15, set()) == 2
    assert missed(15, {1}) == 0  # last week was done
    assert missed(22, {0}) == 2
    assert missed(22, {0, 3}) == 0  # back this week


def test_quiet_after_two_misses() -> None:
    assert not is_quiet(START, START + timedelta(days=13), set())
    assert is_quiet(START, START + timedelta(days=14), set())


def test_trial_is_the_first_week() -> None:
    assert is_on_trial(START, START + timedelta(days=6, hours=23))
    assert not is_on_trial(START, START + timedelta(days=7))
    assert current_week(START, START + timedelta(days=7)) == 1


def test_accountability_check() -> None:
    right = {question.id: question.answer for question in QUESTIONS}
    assert wrong_answers(right) == []
    assert [q.id for q in wrong_answers({**right, "busy": 0})] == ["busy"]
    assert len(wrong_answers({})) == len(QUESTIONS)
    assert all(0 <= q.answer < len(q.options) for q in QUESTIONS)


def test_github_languages_are_skills_we_know() -> None:
    assert set(GITHUB_LANGUAGES.values()) <= set(SKILLS)


def test_repository_links() -> None:
    assert repo_name("https://github.com/team/map") == "team/map"
    assert repo_name("https://github.com/team/map.git") == "team/map"
    assert repo_name("https://github.com/team/map/tree/main/src") == "team/map"
    for bad in ("https://github.com/team", "https://gitlab.com/a/b", "https://github.com/a/.."):
        assert repo_name(bad) == ""


def test_live_links_only_open_known_hosts() -> None:
    assert live_address("http://map.onrender.com/") == "https://map.onrender.com/"
    assert live_address("https://map.pages.dev/app?x=1") == "https://map.pages.dev/app"
    for bad in (
        "http://localhost",
        "http://169.254.169.254/latest",
        "https://onrender.com.evil.com",
        "https://evilonrender.com",
        "https://map.onrender.com:22/",
    ):
        assert live_address(bad) == "", bad


def test_scan_links() -> None:
    assert scan_key("https://sonarcloud.io/summary/new_code?id=team_map&branch=main") == "team_map"
    assert scan_key("https://sonarcloud.io/projects") == ""
    assert scan_key("https://example.com/?id=team_map") == ""


def test_commit_ids() -> None:
    sha = "a1b2c3d4" * 5
    assert commit_id(f" {sha.upper()} ", "team/map") == sha
    assert commit_id("a1b2c3d", "team/map") == "a1b2c3d"
    assert commit_id(f"github.com/Team/map/commit/{sha}", "team/map") == sha
    assert commit_id(f"https://github.com/other/map/commit/{sha}", "team/map") == ""
    assert commit_id("https://github.com/team/map/pull/4", "team/map") == ""
    assert commit_id("done", "team/map") == ""
