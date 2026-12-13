"""Is this article about AI at all?

AI-native publishers (OpenAI, DeepMind, ...) are taken whole. General tech
feeds are filtered by this list, because a reader who opens an AI news product
should not be handed a story about an airline data breach. The list and the
number of items it dropped are both reported by /api/sources.
"""

import re

AI_NATIVE_SOURCES = {"openai", "deepmind", "googleai", "techmeme", "synced", "aim", "decoder"}

PATTERNS = [
    r"\bai\b",
    r"\bartificial intelligence\b",
    r"\bagentic\b",
    r"\bagents?\b",
    r"\bllms?\b",
    r"\blarge language model",
    r"\bmachine learning\b",
    r"\bdeep learning\b",
    r"\bneural\b",
    r"\btransformers?\b",
    r"\bchatbot",
    r"\bgenerative\b",
    r"\bgenai\b",
    r"\bfoundation model",
    r"\bopenai\b",
    r"\banthropic\b",
    r"\bclaude\b",
    r"\bchatgpt\b",
    r"\bgemini\b",
    r"\bdeepmind\b",
    r"\bllama\b",
    r"\bmistral\b",
    r"\bdeepseek\b",
    r"\bqwen\b",
    r"\bnvidia\b",
    r"\bgpus?\b",
    r"\bdatacent(er|re)s?\b",
    r"\binference\b",
    r"\btraining run",
    r"\bbenchmark",
    r"\bprompt injection\b",
    r"\bmodel weights\b",
    r"\bfine-?tun",
    r"\bembeddings?\b",
    r"\brag\b",
    r"\bcomputer vision\b",
    r"\brobotics?\b",
    r"\bhumanoid\b",
    r"\bautonomous\b",
    r"\bself-driving\b",
    r"\bcopilot\b",
    r"\bmodel context protocol\b",
    r"\bmcp\b",
    r"\bdiffusion model",
    r"\bmultimodal\b",
    r"\breasoning model",
    r"\bai (chip|model|startup|company|lab|safety|regulation|act|bill|policy|research|tool|assistant|system)",
]

COMPILED = [re.compile(pattern) for pattern in PATTERNS]


def is_ai_article(source_id: str, title: str, summary: str) -> bool:
    if source_id in AI_NATIVE_SOURCES:
        return True
    text = f"{title} {summary}".lower()
    return any(pattern.search(text) for pattern in COMPILED)
