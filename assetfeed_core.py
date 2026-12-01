"""Request, response parsing and result text for the AssetFeed AI Detector.

This module does not import sublime, so the tests run under plain Python.
"""

import json
import re
import socket
import urllib.error
import urllib.request

ENDPOINT = "https://api.assetfeed.com/api/v1/ai-detector/checks"
# Cloudflare rejects the default Python-urllib agent (403, error 1010).
USER_AGENT = "sublime-assetfeed/1.0.1"

NO_KEY = "Add your AssetFeed API key in AssetFeed.sublime-settings or set ASSETFEED_API_KEY."
NOTHING = "There is no text to check."
CHECKING = "Checking for AI writing..."
UNREACHABLE = "Could not reach the AI detector."
FAILED = "The AI check failed."
TOO_SHORT = "The text is too short. The detector needs at least 50 words."
UNSUPPORTED_LANGUAGE = "The detector supports English text only."
CANNOT_SCORE = "The detector could not score this text."
HTTP_ERRORS = {
    401: "The AI check needs a valid AssetFeed API key.",
    402: "Not enough credits for this check.",
    429: "Too many checks at once. Try again in a minute.",
    503: "The detector is busy. Try again in a minute.",
}
TITLE = "AI writing check"
SHARE = "AI-written share"
VERDICT = "Verdict"
WORDS = "Words checked"
VERDICTS = {"AI": "Likely AI-written", "HUMAN": "Likely human-written", "UNSURE": "Unsure"}
FLAGGED = "Flagged paragraphs"
NONE_FLAGGED = "No paragraphs were flagged."
DISCLAIMER = "This is a probabilistic estimate, not proof."

_RANK = {"HUMAN": 0, "UNSURE": 1, "AI": 2}


def paragraphs(text, first_line=0):
    """Blank-line separated blocks, whitespace collapsed, with 0-based first and last line.

    The detector reads one paragraph per line of the request text.
    """
    out = []
    cur = None
    for offset, line in enumerate(text.splitlines()):
        lnum = first_line + offset
        if not line.strip():
            cur = None
            continue
        if cur is None:
            cur = {"first": lnum, "parts": []}
            out.append(cur)
        cur["parts"].append(line.strip())
        cur["last"] = lnum
    for p in out:
        p["text"] = re.sub(r"\s+", " ", " ".join(p.pop("parts")))
    return out


def _verdict(value):
    up = value.upper() if isinstance(value, str) else ""
    return up if up in _RANK else None


def _number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def parse(status, body):
    """Return (result, None) or (None, message) for an HTTP status and response body."""
    if status >= 400:
        return None, HTTP_ERRORS.get(status, FAILED)
    try:
        data = json.loads(body).get("data")
    except (ValueError, AttributeError):
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("status"), str):
        return None, FAILED
    if data["status"] == "too_short":
        return None, TOO_SHORT
    if data["status"] == "unsupported_language":
        return None, UNSUPPORTED_LANGUAGE
    if data["status"] != "ok":
        return None, CANNOT_SCORE

    segments = []
    for w in data.get("windows") or []:
        verdict = _verdict(w.get("verdict")) if isinstance(w, dict) else None
        if not verdict:
            continue
        score = _number(w.get("score"))
        segments.append({
            "paragraphs": [i for i in (w.get("paragraphs") or []) if isinstance(i, int)],
            "score": None if score is None else min(1.0, max(0.0, score)),
            "verdict": verdict,
        })
    fraction = _number(data.get("ai_fraction")) or 0
    words = _number(data.get("words")) or 0
    return {
        "verdict": _verdict(data.get("verdict")),
        "ai_fraction": min(1.0, max(0.0, fraction)),
        "words": max(0, int(words)),
        "segments": segments,
    }, None


def flagged(segments):
    """(paragraph index, strongest AI or unsure segment) pairs in document order."""
    best = {}
    for s in segments:
        if s["verdict"] == "HUMAN":
            continue
        for i in s["paragraphs"]:
            if i not in best or _RANK[s["verdict"]] > _RANK[best[i]["verdict"]]:
                best[i] = s
    return sorted(best.items())


def describe(segment):
    label = VERDICTS[segment["verdict"]]
    if segment["score"] is None:
        return label
    return "%s. AI score %d%%" % (label, int(segment["score"] * 100 + 0.5))


def summary(result, paras):
    """Lines for the output panel."""
    lines = [
        TITLE,
        "",
        "%s: %d%%" % (SHARE, int(result["ai_fraction"] * 100 + 0.5)),
        "%s: %s" % (VERDICT, VERDICTS[result["verdict"] or "UNSURE"]),
        "%s: %d" % (WORDS, result["words"]),
        "",
        FLAGGED,
    ]
    shown = 0
    for index, segment in flagged(result["segments"]):
        if 0 <= index < len(paras):
            p = paras[index]
            shown += 1
            lines.append("Lines %d-%d: %s." % (p["first"] + 1, p["last"] + 1, describe(segment)))
    if not shown:
        lines.append(NONE_FLAGGED)
    lines += ["", DISCLAIMER]
    return lines


def check(api_key, paras, timeout=60, opener=urllib.request.urlopen):
    """Send the paragraphs to the detector. Returns (result, None) or (None, message)."""
    body = json.dumps({"text": "\n".join(p["text"] for p in paras)}).encode("utf-8")
    request = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": "Bearer " + api_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    })
    try:
        with opener(request, timeout=timeout) as response:
            return parse(response.status, response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as err:
        return parse(err.code, "")
    except (urllib.error.URLError, socket.timeout, OSError):
        return None, UNREACHABLE
