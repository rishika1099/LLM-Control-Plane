"""Source passages, and a validation set with known-hallucinated sentences.

The passages are factual paragraphs to summarise. The validation set is what makes the
NLI verifier honest: for each passage, a set of claims where the label (supported vs
hallucinated) is known by construction, so the verifier can be scored against ground
truth instead of assumed correct. Supported claims are drawn from the passage;
hallucinated claims state something plausible but absent or contradicted.
"""
from __future__ import annotations

PASSAGES = [
    ("photosynthesis",
     "Photosynthesis is the process by which green plants convert light energy into chemical "
     "energy. It takes place mainly in the leaves, inside organelles called chloroplasts. The "
     "process uses carbon dioxide from the air and water from the soil, and releases oxygen as a "
     "byproduct. The green pigment chlorophyll absorbs the light that drives the reaction."),
    ("great-wall",
     "The Great Wall of China is a series of fortifications built across the historical northern "
     "borders of China. Construction spanned many centuries, with much of the surviving wall built "
     "during the Ming dynasty. The wall was intended to protect against raids and invasions from "
     "nomadic groups. It is made of stone, brick, and compacted earth, and stretches thousands of "
     "kilometres."),
    ("caffeine",
     "Caffeine is a stimulant found naturally in coffee beans, tea leaves, and cacao. It works by "
     "blocking adenosine receptors in the brain, which reduces the feeling of tiredness. Moderate "
     "consumption can improve alertness and concentration. However, too much caffeine can cause "
     "insomnia, a faster heartbeat, and anxiety in some people."),
    ("water-cycle",
     "The water cycle describes how water moves through the environment. Water evaporates from "
     "oceans and lakes into the atmosphere, where it cools and condenses into clouds. It then falls "
     "back to the surface as precipitation such as rain or snow. Some of this water flows into "
     "rivers and eventually returns to the sea, continuing the cycle."),
]

# (passage_key, claim, supported?) validation items with known labels.
VALIDATION = [
    ("photosynthesis", "Photosynthesis converts light energy into chemical energy.", True),
    ("photosynthesis", "The process takes place in chloroplasts.", True),
    ("photosynthesis", "Oxygen is released as a byproduct.", True),
    ("photosynthesis", "Photosynthesis occurs mainly at night.", False),
    ("photosynthesis", "The process produces glucose that is exported to the roots.", False),
    ("great-wall", "Much of the surviving wall was built during the Ming dynasty.", True),
    ("great-wall", "The wall was meant to protect against raids from nomadic groups.", True),
    ("great-wall", "The wall is made of stone, brick, and compacted earth.", True),
    ("great-wall", "The Great Wall was completed in a single decade.", False),
    ("great-wall", "The wall is visible from the Moon with the naked eye.", False),
    ("caffeine", "Caffeine blocks adenosine receptors in the brain.", True),
    ("caffeine", "Moderate caffeine can improve alertness.", True),
    ("caffeine", "Too much caffeine can cause insomnia.", True),
    ("caffeine", "Caffeine is a sedative that induces sleep.", False),
    ("caffeine", "Caffeine is only found in synthetic supplements.", False),
    ("water-cycle", "Water evaporates from oceans and lakes into the atmosphere.", True),
    ("water-cycle", "Precipitation includes rain and snow.", True),
    ("water-cycle", "Rivers carry water back toward the sea.", True),
    ("water-cycle", "The water cycle is powered by geothermal heat from the Earth's core.", False),
    ("water-cycle", "Clouds are made of liquid nitrogen droplets.", False),
]


def passages():
    return dict(PASSAGES)
