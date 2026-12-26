"""Deterministic checks. A model proposes; these decide what counts as supported."""
import re
import unicodedata

NUMBER = re.compile(r"(?<![\w.])[$€£₦]?\d[\d,]*(?:\.\d+)?\s?(?:%|percent|bn|billion|mn|million|trillion|thousand|[kmbt]\b|x\b)?", re.I)
UNITS = {"percent": "%", "billion": "b", "bn": "b", "million": "m", "mn": "m", "trillion": "t", "thousand": "k"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = re.sub("[\u2010-\u2015\u2212]", "-", text.translate(str.maketrans("‘’“”", "''\"\"")))
    return re.sub(r"\s+", " ", text).strip()


def quote_in(quote: str, source: str) -> bool:
    quote = normalize(quote).strip(" .\"'")
    return len(quote) >= 20 and quote in normalize(source)


def closest_sentence(quote: str, source: str, minimum: float = 0.7) -> str:
    """The real sentence behind a slightly misquoted one, or nothing. Always returns the source's own words."""
    words = set(re.findall(r"\w{3,}", normalize(quote)))
    best, score = "", 0.0
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", source):
        if 20 <= len(sentence) <= 400 and len(words) >= 4:
            overlap = len(words & set(re.findall(r"\w{3,}", normalize(sentence)))) / len(words)
            if overlap > score:
                best, score = sentence.strip(), overlap
    return best if score >= minimum else ""


def numbers(text: str) -> set[str]:
    found = set()
    text = re.sub(r"https?://\S+", " ", normalize(text))
    for match in NUMBER.finditer(text):
        value = re.sub(r"[$€£₦,\s]", "", match.group())
        for word, unit in UNITS.items():
            value = value.replace(word, unit)
        digits = re.match(r"[\d.]+", value)
        if digits:
            number = digits.group().rstrip(".")
            if "." in number:
                number = number.rstrip("0").rstrip(".")
            unit = value[len(digits.group()):]
            if unit == "k":  # 25k and 25,000 are the same figure.
                number, unit = str(round(float(number) * 1000)), ""
            found.add(number + unit)
    return found


def unsupported_numbers(text: str, evidence: str) -> list[str]:
    """Figures in `text` that never appear in `evidence`. List markers and thread counters are ignored."""
    body = re.sub(r"(?m)^\s*\d{1,2}\s*(?:[.)/:]\s*\d{0,2})(?=\s|$)", " ", text)
    body = re.sub(r"\b\d{1,2}/\d{1,2}\b(?!/)|(?<!\w)\(?\d\)(?=\s)", " ", body)
    known = numbers(evidence)
    bare = {re.match(r"[\d.]+", n).group() for n in known}
    return sorted(n for n in numbers(body) if n not in known and not (n in bare and n.isdigit()))


def finding_text(finding: dict) -> str:
    dates = [finding.get("event_date") or "", *(s.get("published") or "" for s in finding.get("sources", []))]
    return " ".join([finding["title"], finding["summary"], finding.get("evidence", ""), *dates])


ADVICE = re.compile(r"\b(?:(?:consider|think about|time to|worth)\s+(?:\w+\s+){0,2}(?:buying|adding|exposure|accumulating|selling|allocating|allocation|investing|staking|shorting|longing)|(?:buy|accumulate|load up on|ape into|stack|sell|short|long)\s+(?:the dip|more|now|some|sol|btc|eth|\$[a-z]+)|price target|(?:will|could|should) (?:moon|pump|hit \$)|undervalued|don't miss out|get in early)\b", re.I)


CALL_TO_ACTION = re.compile(r"(?:^|[.!?]\s+)(?:check|see|read|learn|watch|keep|stay|follow|explore|discover)\b[^.!?]*[.!?]?\s*$", re.I)


def x_length(text: str) -> int:
    """X counts every link as 23 characters, and most emoji and CJK characters as two."""
    text = re.sub(r"https?://\S+", "x" * 23, text)
    return sum(1 if ord(c) < 0x1100 or 0x2000 <= ord(c) <= 0x200D or 0x2010 <= ord(c) <= 0x201F
               or 0x2032 <= ord(c) <= 0x2037 else 2 for c in text)


def format_problems(draft: dict, avoid: list[str]) -> list[str]:
    problems = []
    if draft["format"] == "x_post" and x_length(draft["text"]) > 280:
        problems.append(f"The post is {x_length(draft['text'])} characters; X allows 280.")
    if draft["format"] == "x_thread":
        for number, part in enumerate(re.split(r"\n\s*\n", draft["text"].strip()), 1):
            if x_length(part) > 280:
                problems.append(f"Thread post {number} is {x_length(part)} characters; X allows 280.")
    if advice := ADVICE.search(normalize(draft["text"])):
        problems.append(f"Reads as financial advice: “{advice.group()}”.")
    if draft["format"].startswith("x_") and (ending := CALL_TO_ACTION.search(draft["text"])):
        problems.append(f"Uses phrases the profile avoids: the call to action “{ending.group().strip('.!? ')}”. End on a fact.")
    lowered = normalize(draft["text"])
    used = [p for p in avoid if re.search(rf"(?<!\w){re.escape(normalize(p))}(?!\w)", lowered)]
    if used:
        problems.append(f"Uses phrases to avoid: {', '.join(used)}.")
    return problems
