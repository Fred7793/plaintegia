import re

# Each tuple: (pattern, replacement)
PII_RULES = [
    # Email
    (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', '[EMAIL]'),
    # French phone (06/07/01-05/08/09, with spaces or dots or dashes)
    (r'\b(?:\+33|0033|0)[1-9](?:[\s.\-]?\d{2}){4}\b', '[TEL]'),
    # French postal code (5 digits standalone)
    (r'\b(?:0[1-9]|[1-9]\d)\d{3}\b', '[CODE_POSTAL]'),
    # IBAN
    (r'\bFR\d{2}[\s]?(?:\d{4}[\s]?){5}\d{3}\b', '[IBAN]'),
    # French social security number
    (r'\b[12]\s?\d{2}\s?\d{2}\s?\d{5}\s?\d{3}\s?\d{2}\b', '[NIR]'),
    # Licence plate (French format)
    (r'\b[A-Z]{2}[-\s]?\d{3}[-\s]?[A-Z]{2}\b', '[PLAQUE]'),
    # Explicit name with civility
    (r'\b(?:M\.|Mme\.?|Monsieur|Madame|Mademoiselle)\s+[A-ZÀ-Ÿ][a-zà-ÿ\-]+(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ\-]+)*\b', '[PERSONNE]'),
    # URLs
    (r'https?://\S+', '[URL]'),
]

_compiled = [(re.compile(pattern, re.IGNORECASE), repl) for pattern, repl in PII_RULES]


def anonymize(text: str) -> str:
    for pattern, replacement in _compiled:
        text = pattern.sub(replacement, text)
    return text


def count_pii(text: str) -> dict:
    """Returns count of detected PII entities by type (for audit)."""
    counts = {}
    for (pattern, repl), (orig_pattern, _) in zip(_compiled, PII_RULES):
        label = repl.strip("[]")
        matches = pattern.findall(text)
        if matches:
            counts[label] = len(matches)
    return counts
