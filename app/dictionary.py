"""Word-replacement dictionary applied after LLM cleanup.

Dictionary entries are stored in config.json under the "dictionary" key,
as a plain dict mapping heard-word(s) to correct-word(s).

Example:
    {"groq": "Groq", "pka": "PKA", "wispr": "Wispr Flow"}

Replacement is case-insensitive on the heard side, and preserves the
exact casing of the correct side. Whole-word boundaries are NOT enforced
by default — longer multi-word entries should be listed first to avoid
partial-match shadowing.
"""
import re


def apply_dictionary(text: str, dictionary: dict) -> str:
    """Replace heard words with correct spellings.

    Args:
        text: The transcribed (and optionally LLM-cleaned) text.
        dictionary: Mapping of heard → correct strings.

    Returns:
        Text with all dictionary substitutions applied.
    """
    if not dictionary or not text:
        return text

    # Sort entries by length descending so longer phrases match before
    # shorter ones (avoids "PKA" eating "PKA system" entries).
    for heard in sorted(dictionary.keys(), key=len, reverse=True):
        correct = dictionary[heard]
        if not heard:
            continue
        pattern = re.compile(re.escape(heard), re.IGNORECASE)
        text = pattern.sub(correct, text)

    return text
