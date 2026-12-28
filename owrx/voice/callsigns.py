"""
Finds call signs in what was said.

People spell them out, "Whiskey One Alpha Whiskey", and speech recognition
mangles that in ways that repeat. So similar words count too, and the list of
issued licenses sorts out what can not be right.
"""

from owrx.lookup import HamCallsign
from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache

import re

PHONETIC = {
    w[0]: w for w in ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet", "kilo", "lima", "mike", "november", "oscar", "papa", "quebec", "romeo", "sierra", "tango", "uniform", "victor", "whiskey", "xray", "yankee", "zulu"]
}

# Other spelling words that are common on the air
OTHERS = {
    w: w[0] for w in ["america", "boston", "canada", "denmark", "england", "france", "germany", "henry", "italy", "japan", "king", "london", "mexico", "norway", "ontario", "pacific", "portugal", "queen", "radio", "santiago", "sugar", "tokyo", "united", "washington", "yokohama", "zanzibar", "zed"]
}

# What speech recognition makes of spelled letters
MISHEARD = {
    "hero": "k", "hilo": "k", "pelo": "k", "tilo": "k", "plow": "k", "kila": "k", "aquilo": "k", "akilo": "k",
    "aquila": "k", "keylo": "k", "risky": "w", "iski": "w", "gulf": "g", "alfa": "a", "juliette": "j",
    "indian": "i", "indiana": "i", "poppa": "p", "eco": "e", "zeero": "0",
}

DIGITS = {w: str(i) for i, w in enumerate(["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"])}
DIGITS.update({"niner": "9", "fife": "5", "tree": "3"})
# Only a digit if there are spelled letters around it
UNSURE_DIGITS = {"to": "2", "too": "2", "for": "4", "won": "1", "ate": "8", "oh": "0"}

# Written like a part of a call sign, but not one
ABBREVIATIONS = {"CQ", "DX", "OK", "TV", "PM", "AM", "FM", "RF", "HF", "UHF", "VHF", "SSB", "CW", "DC", "AC", "QSL", "QSO", "QRZ", "QRP", "QRM", "QRN", "QSB", "QTH", "QSY", "POTA", "USA", "US", "UK"}

US_CALLSIGN = re.compile(r"(?:[KNW]|A[A-L]|[KNW][A-Z])[0-9][A-Z]{1,3}")
CALLSIGN = re.compile(r"(?:[A-Z]{1,2}|[A-Z][0-9])[0-9][A-Z]{2,3}")
# In pictures, the words around a call sign often look like a part of it:
# "73 de W1AW", or a signal report as in "W1AW 595" and "W1AW P5"
WRITTEN = re.compile(
    r"(?:CQ|DE|73|88|[0-9]{{2,3}})*?({0}|{1})(?:DE|CQ|73|88|P[1-5]|5[0-9]{{1,2}})*".format(
        US_CALLSIGN.pattern, CALLSIGN.pattern
    )
)


@lru_cache(maxsize=4096)
def _symbols(word: str) -> tuple:
    """What a word stands for, and whether that is a guess."""
    if word.isupper() and word not in ABBREVIATIONS and word != "I" and len(word) <= 3:
        return word.lower(), False
    word = word.lower()
    if word in DIGITS:
        return DIGITS[word], False
    if word in UNSURE_DIGITS:
        return UNSURE_DIGITS[word], True
    if PHONETIC.get(word[0]) == word:
        return word[0], False
    if any(c.isdigit() for c in word):
        # A call sign, or a part of one, that is written out already. Longer
        # numbers are signal reports and such.
        return (word, False) if len(word) <= 6 and not re.search("[0-9]{2}", word) else ("", False)
    if word in OTHERS:
        return OTHERS[word], True
    if word in MISHEARD:
        return MISHEARD[word], True
    if len(word) >= 4:
        for letter, name in PHONETIC.items():
            if abs(len(word) - len(name)) <= 2 and SequenceMatcher(None, word, name).ratio() >= 0.8:
                return letter, True
    return "", False


def _runs(text: str):
    """Letters and digits that were spelled in one go, as lists of (character, is a guess)."""
    run = []
    for word in re.findall(r"[A-Za-z0-9]+", re.sub("(?i)x-ray", "xray", text).replace("'", "")):
        symbols, guess = _symbols(word)
        if symbols:
            run += [(c.upper(), guess) for c in symbols]
        elif run:
            yield run
            run = []
    if run:
        yield run


def _match(run: list, licenses) -> list:
    """Call signs in a run, as (call sign, state, number of guesses)."""
    text = "".join(c for c, _ in run)
    found = []
    i = 0
    while i < len(text):
        best = None
        for size in range(6, 2, -1):
            part = text[i:i + size]
            if len(part) < size:
                continue
            if US_CALLSIGN.fullmatch(part):
                state = licenses.find(part)
                if state is None:
                    continue
            elif CALLSIGN.fullmatch(part) and size >= 4 and part[0] not in "AKNW" and HamCallsign.getCountry(part):
                state = None
            else:
                continue
            rest = text[i + size:]
            # Letters that are left over mean that it was cut in the wrong
            # place, unless they begin the next call sign
            clean = rest == "" or not rest[0].isalpha() or re.match(r"[A-Z]{1,2}[0-9]", rest) is not None
            rank = (clean, size)
            if best is None or rank > best[0]:
                best = (rank, part, state, sum(1 for _, guess in run[i:i + size] if guess))
        if best is None or not best[0][0]:
            i += 1
        else:
            found.append(best[1:])
            i += len(best[1])
    return found


def _isSimilar(a: str, b: str) -> bool:
    return SequenceMatcher(None, a, b).ratio() >= 0.75


def _isMistaken(callsign: str, times: Counter) -> bool:
    """Whether this is a part of a longer one, or what one that comes up all the time was mistaken for."""
    n = times[callsign]
    return any(
        o != callsign and times[o] >= n and (callsign in o or (times[o] >= 3 * n and _isSimilar(o, callsign)))
        for o in times
    )


def findCallsigns(text: str, licenses) -> list:
    """Call signs in a text, the most certain ones first."""
    times, guesses, states = Counter(), {}, {}
    for run in _runs(text):
        if len(run) < 3:
            continue
        for callsign, state, guessed in _match(run, licenses):
            times[callsign] += 1
            guesses[callsign] = min(guessed, guesses.get(callsign, 9))
            states[callsign] = state

    found = []
    for callsign, n in times.items():
        if _isMistaken(callsign, times):
            continue
        licensed = states[callsign] is not None
        # Nothing to check these with, so they have to be said twice
        if not licensed and (n < 2 or guesses[callsign] > 0):
            continue
        if guesses[callsign] > 1 and n < 2:
            continue
        found.append({
            "callsign": callsign,
            "place": states[callsign] or HamCallsign.getCountry(callsign)[1],
            "times": n,
            # Every short call sign belongs to someone, so for these it means
            # nothing that they exist. Of the longer ones, only few do.
            "sure": n > 1 or (guesses[callsign] == 0 and re.match("[A-Z]{2}[0-9][A-Z]{2}", callsign) is not None),
        })
    return sorted(found, key=lambda c: (not c["sure"], -c["times"]))


def readCallsigns(passes: list, licenses) -> list:
    """Call signs in a picture, from several attempts to read the text in it."""
    times, scores = Counter(), {}
    for texts in passes:
        seen = {}
        for t in texts:
            for word in re.findall("[A-Z0-9]+", t["text"].upper()):
                match = WRITTEN.fullmatch(word)
                # What everyone writes on these pictures looks like one from Slovenia
                if match and "SSTV" not in word.replace("5", "S"):
                    seen[match.group(1)] = max(t["score"], seen.get(match.group(1), 0))
        for callsign, score in seen.items():
            times[callsign] += 1
            scores[callsign] = max(score, scores.get(callsign, 0))

    found = []
    for callsign, n in times.items():
        if _isMistaken(callsign, times):
            continue
        if US_CALLSIGN.fullmatch(callsign):
            place = licenses.find(callsign)
            if place is None or (n < 2 and scores[callsign] < 0.7):
                continue
        else:
            country = HamCallsign.getCountry(callsign)
            # Nothing to check these with, so they have to be read twice
            if callsign[0] in "AKNW" or not country or n < 2:
                continue
            place = country[1]
        # Reading the same picture again is not seeing it again
        found.append({"callsign": callsign, "place": place, "times": 1, "sure": n > 1})
    return sorted(found, key=lambda c: (not c["sure"], -times[c["callsign"]]))
