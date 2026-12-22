"""Rule table.

Every rule is a regular expression (or a few) applied to the text of a
license file, or to the license field of a manifest. Matching is
case-insensitive and whitespace-tolerant, so a clause wrapped over several
lines still matches. The table is heuristic: it flags wording worth a human
look, it does not interpret a license.

Severity:
  high    a clause that names an AI company or product, or bans AI training
  medium  wording that often goes with AI restrictions (TDM opt-out, RAIL)
  low     an identifier a plain SPDX check cannot interpret

Per file, each rule is reported once (the first match).
"""

import re
from collections import namedtuple

SEVERITIES = ("low", "medium", "high")
RANK = {name: i for i, name in enumerate(SEVERITIES)}

Rule = namedtuple("Rule", "id severity summary patterns supersedes")

_F = re.IGNORECASE


def _c(*patterns):
    return tuple(re.compile(p, _F) for p in patterns)


# AI companies (the party an exclusion clause would name).
VENDORS = (
    r"anthropic|openai|google\s+deepmind|deepmind|meta\s+ai|mistral(?:\s+ai)?"
    r"|xai|x\.ai|cohere|deepseek|perplexity|stability\s+ai|inflection\s+ai"
)
# AI products.
PRODUCTS = (
    r"claude|chatgpt|gpt-?\d[\w.]*|copilot|gemini|llama|grok|codex|midjourney"
)
# Wording of an exclusion or a refusal of rights.
EXCLUSION = (
    r"excluded\s+part(?:y|ies)"
    r"|no\s+(?:license|licence|permission|right)s?\b"
    r"|(?:is|are|shall\s+be)\s+not\s+(?:granted|licensed|permitted|authori[sz]ed)"
    r"|all\s+rights\s+(?:are\s+)?reserved\s+against"
    r"|(?:is|are)\s+(?:prohibited|forbidden|banned|excluded)"
)


def _named(names):
    # Name first, then a refusal within 120 characters; or the reverse
    # within 200 characters.
    return _c(
        r"(?<!\w)(?:%s)(?!\w)[\s\S]{0,120}?(?:%s)" % (names, EXCLUSION),
        r"(?:%s)[\s\S]{0,200}?(?<!\w)(?:%s)(?!\w)" % (EXCLUSION, names),
    )


RULES = (
    Rule(
        "AI-VENDOR-EXCLUSION",
        "high",
        "Names an AI company in an exclusion or refusal-of-rights clause",
        _named(VENDORS),
        (),
    ),
    Rule(
        "AI-PRODUCT-EXCLUSION",
        "high",
        "Names an AI product in an exclusion or refusal-of-rights clause",
        _named(PRODUCTS)
        + _c(r"(?<!\w)no[\s-]+(?:claude|chatgpt|copilot|gemini|llama|grok)(?!\w)"),
        (),
    ),
    Rule(
        "AI-TRAINING-BAN",
        "high",
        "Forbids using the work to train AI or machine-learning models",
        _c(
            r"\bnot\s+(?:be\s+)?(?:used?|utili[sz]ed?)\b[^.]{0,80}?\btrain(?:ing)?\b",
            r"\b(?:prohibit|forbid|ban|disallow)\w*\b[^.]{0,80}?\btrain(?:ing)?\b",
            # Passive ban; the window stops at a clause break and must name a model.
            r"\btrain(?:ing)?\b[^.;,]{0,80}?\b(?:models?|AI|ML|machine[\s-]+learning|LLMs?|neural)\b"
            r"[^.;,]{0,80}?\b(?:is|are|be|being)\s+(?:(?:hereby|expressly|strictly|explicitly|and)\s+){0,3}"
            r"(?:prohibited|forbidden|banned|disallowed|not\s+(?:permitted|allowed))\b",
            r"\bno\s+(?:AI|ML|machine[\s-]+learning)\s+training\b",
        ),
        (),
    ),
    Rule(
        "AI-TRAINING-MENTION",
        "medium",
        "Mentions AI or machine-learning training (check the context)",
        _c(
            r"\btraining\s+on\b",
            r"\bmachine[\s-]+learning\s+training\b",
            r"\bAI[\s-]+training\b",
            r"\btrain(?:ing)?\s+(?:an?\s+)?(?:AI|ML|machine[\s-]+learning|language|foundation)\s+models?\b",
        ),
        ("AI-TRAINING-BAN",),
    ),
    Rule(
        "TDM-OPT-OUT",
        "medium",
        "Text and data mining reservation (EU directive 2019/790, Article 4(3))",
        _c(
            r"\btext\s+and\s+data\s+mining\b",
            r"\barticle\s+4\s*\(\s*3\s*\)",
            r"\b2019\s*/\s*790\b",
            r"\bTDM\b",
        ),
        (),
    ),
    Rule(
        "RAIL-USE-RESTRICTIONS",
        "medium",
        "RAIL / OpenRAIL style use restrictions",
        _c(
            r"\buse[\s-]+restrictions?\b",
            r"\bopen\s*rail\b",
            r"\bresponsible\s+AI\s+licen[sc]e\b",
        ),
        (),
    ),
    Rule(
        "RAIL-ATTACHMENT-A",
        "low",
        "Refers to an 'Attachment A' (often the RAIL restriction list)",
        _c(r"\battachment\s+A\b"),
        (),
    ),
    Rule(
        "LICENSEREF-MITNC",
        "low",
        "Declares the LicenseRef-MITNC identifier (MIT + NO CLAUDE)",
        _c(r"LicenseRef-MITNC[\w.-]*"),
        (),
    ),
)

# Declared-identifier checks (not regex over prose).
SPDX_UNKNOWN = Rule(
    "SPDX-UNKNOWN",
    "low",
    "License identifier is not a known SPDX id (or is NOASSERTION)",
    (),
    (),
)

ALL_RULES = RULES + (SPDX_UNKNOWN,)

# Common SPDX identifiers, lower-case. Anything else in a declared license
# expression is reported as SPDX-UNKNOWN.
KNOWN_SPDX = frozenset(
    x.lower()
    for x in """
0BSD AGPL-3.0 AGPL-3.0-only AGPL-3.0-or-later Apache-1.1 Apache-2.0 Artistic-2.0
BlueOak-1.0.0 BSD-1-Clause BSD-2-Clause BSD-3-Clause BSD-4-Clause BSL-1.0
BSD-2-Clause-Patent CC-BY-3.0 CC-BY-4.0 CC-BY-NC-4.0 CC-BY-NC-SA-4.0
CC-BY-SA-4.0 CC0-1.0 CDDL-1.0 EPL-1.0 EPL-2.0 EUPL-1.2
GPL-2.0 GPL-2.0-only GPL-2.0-or-later GPL-3.0 GPL-3.0-only GPL-3.0-or-later
ISC LGPL-2.1 LGPL-2.1-only LGPL-2.1-or-later LGPL-3.0 LGPL-3.0-only
LGPL-3.0-or-later MIT MIT-0 MPL-1.1 MPL-2.0 NCSA OFL-1.1 PSF-2.0 Python-2.0
Unicode-3.0 Unicode-DFS-2016 Unlicense WTFPL Zlib ZPL-2.1
""".split()
)

_SPDX_SPLIT = re.compile(r"\s+(?:AND|OR)\s+|[()]", re.IGNORECASE)
_WITH_EXCEPTION = re.compile(r"\s+WITH\s+[^\s()]+", re.IGNORECASE)


def unknown_spdx_ids(expression):
    """Return the ids of a declared license expression that are not known."""
    out = []
    expression = _WITH_EXCEPTION.sub("", expression)  # exception ids are not checked
    for token in _SPDX_SPLIT.split(expression):
        token = token.strip().rstrip("+")
        if not token:
            continue
        low = token.lower()
        if low in KNOWN_SPDX or low.startswith("see license in"):
            continue
        if low.startswith("licenseref-mitnc"):
            continue  # reported by LICENSEREF-MITNC
        out.append(token)
    return out
