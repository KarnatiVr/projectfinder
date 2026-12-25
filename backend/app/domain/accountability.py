"""The accountability check people pass before they can start a project.

It is short on purpose. It sets expectations, so every wrong answer explains itself.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    options: tuple[str, ...]
    answer: int
    explanation: str


QUESTIONS = (
    Question(
        "busy",
        "Exams start next week and you can’t work on the project. What do you do?",
        (
            "Come back after the exams and explain then",
            "Tell the team now, and agree who covers your tasks",
            "Do a little each night and hope nobody notices",
        ),
        1,
        "Teams can plan around almost anything they hear about early.",
    ),
    Question(
        "quiet",
        "A teammate has missed two weekly updates. What do you do first?",
        (
            "Message them and ask if everything is all right",
            "Reopen their role straight away",
            "Do their work and say nothing",
        ),
        0,
        "Ask first. If there’s still no answer, you can reopen the role.",
    ),
    Question(
        "scope",
        "Halfway through, you have a great idea that doubles the work. What do you do?",
        (
            "Start building it, because it makes the project better",
            "Ask the newest member to build it",
            "Finish the first version, and write the idea down for later",
        ),
        2,
        "A small finished project is worth more to everyone than a big unfinished one.",
    ),
    Question(
        "credit",
        "The project is done. What do you confirm on a teammate’s profile?",
        (
            "Whatever they ask for, to be nice",
            "What they really did",
            "Nothing, because the project was yours",
        ),
        1,
        "Confirmed work is only worth something if people can trust it.",
    ),
)


def wrong_answers(answers: dict[str, int]) -> list[Question]:
    return [question for question in QUESTIONS if answers.get(question.id) != question.answer]
