"""Dated population cards, resolved locally from Insee's municipal reference table."""

from functools import lru_cache
import gzip, json, re, unicodedata
from pathlib import Path

PLACE = r"([\w' -]{1,85}?)"
PATTERNS = [
    re.compile(p, re.I)
    for p in (
        rf"(?:what(?: is|'s|s| was) the population of|how many people (?:live|lived) in) (?:the city of )?{PLACE}",
        rf"what(?: is|'s|s| was) {PLACE}'s population",
    )
]
FAMILIAR = {
    "paris",
    "marseille",
    "lyon",
    "toulouse",
    "bordeaux",
    "nantes",
    "nice",
    "lille",
    "strasbourg",
    "montpellier",
    "rennes",
}


def clean(s):
    folded = unicodedata.normalize("NFKD", s.casefold())
    return " ".join(
        "".join(c for c in folded if not unicodedata.combining(c))
        .replace("-", " ")
        .replace("’", "'")
        .split()
    )


def place(words):
    q = words.strip(" .?!").lower().replace("’", "'").replace(",", "")
    for pattern in PATTERNS:
        m = pattern.fullmatch(q)
        if m:
            return clean(m[1])
    return ""


@lru_cache(maxsize=1)
def index():
    data = {}
    with gzip.open(Path(__file__).parent / "data/communes-2023.json.gz", "rt") as f:
        for name, code, count in json.load(f):
            data.setdefault(clean(name), []).append((name, code, count))
    return data


def lookup(words):
    query = place(words)
    if not query:
        return None
    city = re.sub(r" (?:in )?france$", "", query)
    if city == query and city not in FAMILIAR:
        return None
    rows = index().get(city, [])
    if len(rows) != 1:
        return None
    name, code, count = rows[0]
    display = (
        f"{count / 1_000_000:.1f} million"
        if count >= 1_000_000
        else f"{round(count / 1000):,} thousand"
        if count >= 10000
        else f"{count:,}"
    )
    prefix = "About " if count >= 10000 else ""
    answer = f"{prefix}{display} people lived in {name} in 2023. That count is for the city itself."
    return answer, dict(
        scope=f"{name} (commune {code})",
        year=2023,
        residents=count,
        publisher="Insee",
        url=f"https://www.insee.fr/fr/statistiques/8643952?geo=COM-{code}",
    )


def clarify(words):
    city = place(words)
    if not city:
        return None
    if not city.endswith(" france") and not city.endswith(" in france"):
        return "Which city and country do you mean? I can check the city counts for France."
    return "I couldn't find one matching town in my census table. Can you give me another name?"
