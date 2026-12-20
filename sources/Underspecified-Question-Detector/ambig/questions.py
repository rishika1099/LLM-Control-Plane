"""A labelled set of ambiguous and clear questions.

Each question is marked ambiguous or clear. Ambiguous questions are underspecified in a
way that admits several legitimate answers, the same question a real user asks without
realising it has many readings; clear questions have one intended answer. The labels are
the ground truth the detector is scored against, and each ambiguous item carries the
axis of ambiguity so the clarifying question can be checked for relevance.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Question:
    text: str
    ambiguous: bool
    axis: str = ""  # what makes it ambiguous (for clear items, empty)


QUESTIONS = [
    # Ambiguous: entity underspecified
    Question("When was the president born?", True, "which president / which country"),
    Question("How tall is the tower?", True, "which tower"),
    Question("Who wrote the book?", True, "which book"),
    Question("What is the capital?", True, "capital of what"),
    Question("How far is the airport?", True, "from where / which airport"),
    Question("What year did the war end?", True, "which war"),
    Question("How much does the phone cost?", True, "which phone"),
    Question("Who won the championship?", True, "which sport / which year"),
    Question("What is the population?", True, "of what place / which year"),
    Question("When is the meeting?", True, "which meeting"),
    Question("What language do they speak there?", True, "where is 'there'"),
    Question("How long is the flight?", True, "between which cities"),
    # Ambiguous: time or scope underspecified
    Question("What is the temperature today?", True, "in which location"),
    Question("Who is the CEO?", True, "of which company"),
    Question("What is the exchange rate?", True, "between which currencies"),
    # Clear: fully specified
    Question("What is the capital of France?", False),
    Question("How many continents are there on Earth?", False),
    Question("What is the chemical symbol for gold?", False),
    Question("In what year did World War II end?", False),
    Question("What is the boiling point of water at sea level in Celsius?", False),
    Question("Who wrote the novel Pride and Prejudice?", False),
    Question("How many sides does a hexagon have?", False),
    Question("What is the square root of 144?", False),
    Question("What planet is known as the Red Planet?", False),
    Question("What is the largest ocean on Earth?", False),
    Question("How many days are in a leap year?", False),
    Question("What gas do plants absorb from the atmosphere for photosynthesis?", False),
    Question("What is the freezing point of water in Fahrenheit?", False),
    Question("Who painted the Mona Lisa?", False),
    Question("What is the speed of light in a vacuum in metres per second?", False),
]


def build():
    return QUESTIONS
