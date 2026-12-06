"""Run from the repository root: python3 -m unittest discover -s tests"""

import io
import json
import os
import sys
import unittest
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from assetfeed_lib import core

OK = json.dumps({"success": True, "data": {
    "status": "ok", "verdict": "AI", "ai_fraction": 0.6, "words": 120,
    "windows": [
        {"paragraphs": [0], "words": 60, "score": 0.91, "verdict": "AI"},
        {"paragraphs": [1], "words": 60, "score": 0.2, "verdict": "HUMAN"},
        {"paragraphs": [1, 2], "words": 60, "score": 0.5, "verdict": "UNSURE"},
    ],
}})


class FakeResponse(io.BytesIO):
    def __init__(self, status, body):
        super().__init__(body.encode())
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class CoreTest(unittest.TestCase):
    def test_paragraphs(self):
        p = core.paragraphs("a  b\nc\n\n\nd", 10)
        self.assertEqual([(x["text"], x["first"], x["last"]) for x in p], [("a b c", 10, 11), ("d", 14, 14)])

    def test_parse_ok(self):
        result, err = core.parse(200, OK)
        self.assertIsNone(err)
        self.assertEqual((result["ai_fraction"], result["verdict"], result["words"]), (0.6, "AI", 120))
        self.assertEqual([(i, s["verdict"]) for i, s in core.flagged(result["segments"])], [(0, "AI"), (1, "UNSURE"), (2, "UNSURE")])

    def test_errors(self):
        for code in (401, 402, 429):
            self.assertEqual(core.parse(code, "")[1], core.HTTP_ERRORS[code])
        self.assertEqual(core.parse(500, "")[1], core.FAILED)
        self.assertEqual(core.parse(200, "nope")[1], core.FAILED)
        self.assertEqual(core.parse(200, '{"data":{"status":"too_short"}}')[1], core.TOO_SHORT)
        self.assertEqual(core.parse(200, '{"data":{"status":"unsupported_language"}}')[1], core.UNSUPPORTED_LANGUAGE)

    def test_summary(self):
        paras = core.paragraphs("one\n\ntwo\n\nthree")
        result, _ = core.parse(200, OK)
        lines = core.summary(result, paras)
        self.assertIn("AI-written share: 60%", lines)
        self.assertIn("Verdict: Likely AI-written", lines)
        self.assertIn("Lines 1-1: Likely AI-written. AI score 91%.", lines)
        self.assertEqual(lines[-1], core.DISCLAIMER)

    def test_check_sends_bearer_and_text(self):
        seen = {}

        def opener(request, timeout):
            seen["auth"] = request.get_header("Authorization")
            seen["ua"] = request.get_header("User-agent")
            seen["body"] = json.loads(request.data)
            seen["url"] = request.full_url
            return FakeResponse(200, OK)

        paras = core.paragraphs("first\n\nsecond")
        result, err = core.check("k-test", paras, 5, opener)
        self.assertIsNone(err)
        self.assertEqual(seen["auth"], "Bearer k-test")
        self.assertEqual(seen["ua"], core.USER_AGENT)
        self.assertRegex(seen["ua"], r"^sublime-assetfeed/\d+\.\d+\.\d+$")
        self.assertEqual(seen["body"], {"text": "first\nsecond"})
        self.assertEqual(seen["url"], core.ENDPOINT)

    def test_check_http_and_network_errors(self):
        def http_402(request, timeout):
            raise urllib.error.HTTPError(core.ENDPOINT, 402, "Payment Required", {}, None)

        def down(request, timeout):
            raise urllib.error.URLError("no route")

        paras = core.paragraphs("x")
        self.assertEqual(core.check("k", paras, 5, http_402)[1], core.HTTP_ERRORS[402])
        self.assertEqual(core.check("k", paras, 5, down)[1], core.UNREACHABLE)


if __name__ == "__main__":
    unittest.main()
