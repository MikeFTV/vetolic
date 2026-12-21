# vetolic

vetolic scans a project and its installed dependencies for license clauses that ban AI companies or AI training, so you find them before you ship.

## The problem

On 19 December 2026 the repository [the-shop/mitnc](https://github.com/the-shop/mitnc) published a license called "MIT + NO CLAUDE License", with the identifier `LicenseRef-MITNC-1.0`. It reads like MIT, with one addition. Section 2, "NO CLAUDE EXCLUSION", names an excluded party: "Anthropic, PBC, its successors and assigns, and any entity that controls, is controlled by, or is under common control with Anthropic, PBC". It says that "All rights are reserved against any Excluded Party with respect to accessing, copying, crawling, scraping, indexing, ingesting, training on, ..." and that "No license, permission, or right of any kind under copyright, patent, or otherwise is granted to any Excluded Party." It also declares an opt-out of text and data mining under Article 4(3) of the EU directive 2019/790.

GitHub shows this license as `NOASSERTION`. Most license checkers work the same way: they read the SPDX identifier in `package.json` or in the package metadata and compare it with a list of known licenses. A custom id is either skipped or reported as "unknown", and nobody reads the text behind it. A dependency can therefore ban a whole company, or ban AI training, while your report says "MIT".

vetolic reads the text. It looks at the license files themselves and applies a small table of regular expressions to them.

![vetolic running on the demo project](docs/demo.gif)

![vetolic output on the demo project](docs/capture.png)

## Install

```sh
pipx install git+https://github.com/MikeFTV/vetolic
```

You need Python 3.9 or newer. vetolic uses the standard library only and never opens a network connection. Without pipx, `pip install git+https://github.com/MikeFTV/vetolic` in a virtual environment works the same way, and `python -m vetolic` does the same as the `vetolic` command.

## Try it, step by step

The repository ships a fake project in `examples/demo-project`. Every package in it is invented. One of them, `zorblax-ui`, copies two short passages of section 2 of the MITNC license quoted above.

Run vetolic on it:

```sh
vetolic examples/demo-project
```

This is the real output of that command (colors removed here):

```text
SEVERITY PACKAGE                  RULE
HIGH     wobblefrost@2.1.0        AI-TRAINING-BAN
         at lib/python3.12/site-packages/wobblefrost-2.1.0.dist-info/LICENSE:6
         > exception. The software and its source code must not be used to train any
HIGH     zorblax-ui@3.0.1         AI-PRODUCT-EXCLUSION
         at node_modules/zorblax-ui/LICENSE:1
         > MIT + NO CLAUDE License (fictional package "zorblax-ui")
HIGH     zorblax-ui@3.0.1         AI-VENDOR-EXCLUSION
         at node_modules/zorblax-ui/LICENSE:10
         > "Excluded Party" means Anthropic, PBC, its successors and assigns, and any
MEDIUM   frumple-cache@2.0.7      TDM-OPT-OUT
         at node_modules/frumple-cache/LICENSE:19
         > The authors reserve the rights of text and data mining over this work and
MEDIUM   plimbus@0.4.2            RAIL-USE-RESTRICTIONS
         at lib/python3.12/site-packages/plimbus-0.4.2.dist-info/LICENSE:1
         > Plimbus OpenRAIL-style License (fictional, written for this demo)
MEDIUM   zorblax-ui@3.0.1         AI-TRAINING-MENTION
         at node_modules/zorblax-ui/LICENSE:14
         > copying, crawling, scraping, indexing, ingesting, training on, ..."
LOW      plimbus@0.4.2            RAIL-ATTACHMENT-A
         at lib/python3.12/site-packages/plimbus-0.4.2.dist-info/LICENSE:5
         > Use of the model is subject to the use restrictions listed in Attachment A.
LOW      plimbus@0.4.2            SPDX-UNKNOWN
         at lib/python3.12/site-packages/plimbus-0.4.2.dist-info/METADATA:5
         > LicenseRef-Plimbus-RAIL
LOW      wobblefrost@2.1.0        SPDX-UNKNOWN
         at lib/python3.12/site-packages/wobblefrost-2.1.0.dist-info/METADATA:5
         > Wobblefrost License
LOW      zorblax-ui@3.0.1         LICENSEREF-MITNC
         at node_modules/zorblax-ui/package.json:4
         > LicenseRef-MITNC-1.0

Scanned 8 packages, flagged 4 (3 high, 3 medium, 4 low findings).
```

How to read it:

- Each finding has a severity, the package and its version when known, the rule that matched, the file and line, and the matching line from the file.
- `zorblax-ui` is flagged high twice: once for the name of an AI product in the title, once for the named excluded party.
- `wobblefrost` forbids training a model on its code. That is high too.
- `frumple-cache` reserves text and data mining rights. That is medium.
- The three clean packages (MIT, Apache-2.0 and BSD-3-Clause) and the demo project itself do not appear. The summary says 8 packages were scanned and 4 were flagged.

Show only the serious findings, and skip one package:

```sh
vetolic examples/demo-project --min-severity high --ignore wobblefrost
```

```text
SEVERITY PACKAGE                  RULE
HIGH     zorblax-ui@3.0.1         AI-PRODUCT-EXCLUSION
         at node_modules/zorblax-ui/LICENSE:1
         > MIT + NO CLAUDE License (fictional package "zorblax-ui")
HIGH     zorblax-ui@3.0.1         AI-VENDOR-EXCLUSION
         at node_modules/zorblax-ui/LICENSE:10
         > "Excluded Party" means Anthropic, PBC, its successors and assigns, and any

Scanned 7 packages, flagged 1 (2 high, 0 medium, 0 low findings).
```

The exit code was 1 because a high finding is left. Use `--json` to get the same data for scripts.

## Options

| Option | Meaning |
| --- | --- |
| `PATH` | Project to scan. Default: `.` |
| `--json` | Print JSON (`path`, `scanned`, `flagged`, `findings`) instead of the table |
| `--min-severity low\|medium\|high` | Hide findings below this level. Default: `low` |
| `--ignore PKG` | Skip a package by name. Wildcards work (`--ignore "@scope/*"`). Repeat the option for several packages |
| `--fail-on high\|medium\|low\|never` | Exit with code 1 if a shown finding reaches this level. Default: `high` |
| `--color auto\|always\|never` | The table is in color on a terminal. `NO_COLOR` turns the color off in `auto` mode (the default) |

Exit codes: 0 when nothing reaches the `--fail-on` level, 1 when something does, 2 for a usage error such as a missing directory.

## Use it in CI

Run the scan after the dependencies are installed, so that `node_modules` or `site-packages` exist on the runner.

```yaml
- run: npm ci
- run: pipx run --spec git+https://github.com/MikeFTV/vetolic vetolic . --fail-on high
```

The job fails when a high finding shows up. Use `--fail-on medium` for a stricter gate, or `--fail-on never` to only print the report. The workflow of this repository runs `vetolic examples/demo-project --fail-on never` on Python 3.9 to 3.13.

## How it works

```text
PATH
 |
 +-- LICENSE*, LICENCE*, COPYING*, NOTICE*, package.json   (the project itself)
 +-- node_modules/**/package.json + license files          (npm packages)
 +-- *.dist-info/METADATA + license files                  (Python packages)
 +-- vendor/**/ license files                              (vendored code)
        |
        v
 read at most 256 KiB per file, skip .git
        |
        v
 rules.py: regular expressions, one match reported per rule and file
        |
        v
 table or JSON, plus an exit code
```

## Rules

All rules live in [`vetolic/rules.py`](vetolic/rules.py). Matching ignores case and line breaks.

| Rule | Severity | What it looks for |
| --- | --- | --- |
| `AI-VENDOR-EXCLUSION` | high | An AI company (Anthropic, OpenAI, Google DeepMind, Meta AI, Mistral, xAI, Cohere, DeepSeek and a few others) close to an exclusion wording such as "excluded party", "no license ... granted", "all rights are reserved against" |
| `AI-PRODUCT-EXCLUSION` | high | The same wording near a product name (Claude, ChatGPT, GPT-n, Copilot, Gemini, Llama, Grok...), or a title like "NO CLAUDE" |
| `AI-TRAINING-BAN` | high | "must not be used to train", "prohibit ... training", "no AI training" |
| `AI-TRAINING-MENTION` | medium | "training on", "machine learning training", "AI training", "train a language model", when no ban was found in the same file |
| `TDM-OPT-OUT` | medium | "text and data mining", "Article 4(3)", "2019/790", "TDM" |
| `RAIL-USE-RESTRICTIONS` | medium | "use restrictions", "OpenRAIL", "Responsible AI License" |
| `RAIL-ATTACHMENT-A` | low | "Attachment A" |
| `LICENSEREF-MITNC` | low | A declared `LicenseRef-MITNC...` identifier |
| `SPDX-UNKNOWN` | low | A declared identifier that is not a common SPDX id, `NOASSERTION` included |

For a package.json, vetolic checks the `license` field. For Python metadata it checks the header of `METADATA` (name, version, `License-Expression`, `License`) and ignores the long description.

## Limits

- It is a heuristic. Regular expressions find wording, they do not understand a license. A clause can be phrased in a way the table misses.
- It is not legal advice. A finding means "read this file". A lawyer decides what it means for you.
- False positives happen. A permissive license that mentions "AI training" or "text and data mining" to allow it is still flagged. Use `--ignore` once you have checked.
- It only reads dependencies that are installed on disk. A lock file or a manifest without `node_modules` or `site-packages` gives nothing to scan.
- Dependencies that ship no license file, or that keep the license text only in a README, are not covered.
- Only the first match of each rule is reported per file.

## Development

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python -m pytest
```

The tests also run with `python -m unittest discover -s tests -t .`. The images in `docs/` come from `tools/make_media.py`, which runs the installed command in a pseudo terminal and draws the captured text with Pillow.

## License

MIT, see [LICENSE](LICENSE).
