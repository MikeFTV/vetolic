import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from tests import fixtures as F
from vetolic import cli, rules as R, scanner


def rules_of(text):
    return {f.rule for f in scanner.scan_text(text, "LICENSE", "pkg", "1.0")}


class RuleTests(unittest.TestCase):
    def test_vendor_exclusion_anthropic(self):
        self.assertIn("AI-VENDOR-EXCLUSION", rules_of(F.VENDOR))

    def test_vendor_exclusion_openai_and_reversed_order(self):
        self.assertIn("AI-VENDOR-EXCLUSION", rules_of(F.VENDOR_OPENAI))
        self.assertIn("AI-VENDOR-EXCLUSION", rules_of(F.VENDOR_REVERSED))

    def test_product_exclusion(self):
        self.assertIn("AI-PRODUCT-EXCLUSION", rules_of(F.PRODUCT))
        self.assertIn("AI-PRODUCT-EXCLUSION", rules_of(F.PRODUCT_TITLE))

    def test_training_ban_including_wrapped_lines(self):
        self.assertIn("AI-TRAINING-BAN", rules_of(F.TRAINING_BAN))
        self.assertIn("AI-TRAINING-BAN", rules_of(F.TRAINING_WRAPPED))

    def test_training_ban_passive_form(self):
        self.assertIn("AI-TRAINING-BAN", rules_of(F.TRAINING_PASSIVE))
        self.assertIn("AI-TRAINING-BAN", rules_of(F.TRAINING_PASSIVE_USE))

    def test_training_passive_needs_a_model_and_one_clause(self):
        for text in ("Training of models on the Software is hereby prohibited.",
                     "Training models is expressly and strictly prohibited.",
                     "Training of machine learning models is prohibited.",
                     "Use of the work to train models is not permitted."):
            self.assertIn("AI-TRAINING-BAN", rules_of(text), text)
        for text in ("Training data may be shared; redistribution of the Software is prohibited.",
                     "Training wheels are fine, but modification is not permitted.",
                     "Training of machine learning models is permitted.",
                     "Training of models is not prohibited."):
            self.assertNotIn("AI-TRAINING-BAN", rules_of(text), text)

    def test_training_allowed_is_not_a_ban(self):
        self.assertNotIn("AI-TRAINING-BAN", rules_of(F.TRAINING_ALLOWED))
        self.assertNotIn("AI-TRAINING-BAN", rules_of(F.TRAINING_NOT_PROHIBITED))

    def test_training_mention_is_medium_and_superseded_by_ban(self):
        found = scanner.scan_text(F.TRAINING_MENTION, "L", "p", None)
        self.assertEqual([(f.rule, f.severity) for f in found],
                         [("AI-TRAINING-MENTION", "medium")])
        self.assertNotIn("AI-TRAINING-MENTION",
                         rules_of(F.TRAINING_BAN + " Also AI training."))

    def test_tdm_opt_out(self):
        self.assertIn("TDM-OPT-OUT", rules_of(F.TDM))
        self.assertIn("TDM-OPT-OUT", rules_of(F.TDM_ARTICLE))

    def test_rail(self):
        self.assertIn("RAIL-USE-RESTRICTIONS", rules_of(F.RAIL))
        self.assertIn("RAIL-ATTACHMENT-A", rules_of(F.ATTACHMENT))

    def test_licenseref_mitnc_declared(self):
        found = scanner.scan_declared("LicenseRef-MITNC-1.0", "package.json", 4, "p", "1")
        self.assertEqual([f.rule for f in found], ["LICENSEREF-MITNC"])

    def test_spdx_unknown_and_noassertion(self):
        self.assertEqual(R.unknown_spdx_ids("MIT OR Apache-2.0"), [])
        self.assertEqual(R.unknown_spdx_ids("(MIT AND BSD-3-Clause)"), [])
        self.assertEqual(R.unknown_spdx_ids("NOASSERTION"), ["NOASSERTION"])
        self.assertEqual(R.unknown_spdx_ids("LicenseRef-Acme"), ["LicenseRef-Acme"])
        self.assertEqual(R.unknown_spdx_ids("SEE LICENSE IN LICENSE"), [])

    def test_severities(self):
        sev = {r.id: r.severity for r in R.ALL_RULES}
        self.assertEqual(sev["AI-VENDOR-EXCLUSION"], "high")
        self.assertEqual(sev["TDM-OPT-OUT"], "medium")
        self.assertEqual(sev["SPDX-UNKNOWN"], "low")

    def test_line_number_and_excerpt(self):
        f = scanner.scan_text("a\nb\n" + F.TDM + "\n", "L", "p", None)[0]
        self.assertEqual(f.line, 3)
        self.assertIn("text and data mining", f.excerpt)


class NoFalsePositiveTests(unittest.TestCase):
    def test_standard_licenses_are_clean(self):
        for name, text in F.CLEAN.items():
            with self.subTest(name):
                self.assertEqual(rules_of(text), set())

    def test_standard_license_names_in_other_prose(self):
        text = "Copyright (c) Google LLC. Licensed under the Apache License."
        self.assertEqual(rules_of(text), set())


class Project:
    """Temporary project on disk."""

    def __init__(self, test):
        self.tmp = tempfile.TemporaryDirectory()
        test.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.p = Project(self)
        self.p.write("LICENSE", F.MIT)
        self.p.write("node_modules/good/package.json",
                     '{"name":"good","version":"1.0.0","license":"MIT"}')
        self.p.write("node_modules/good/LICENSE", F.MIT)
        self.p.write("node_modules/@s/bad/package.json",
                     '{"name":"@s/bad","version":"2.0.0","license":"LicenseRef-MITNC-1.0"}')
        self.p.write("node_modules/@s/bad/LICENSE.md", F.VENDOR)
        self.p.write("site-packages/pyx-3.1.dist-info/METADATA",
                     "Metadata-Version: 2.1\nName: pyx\nVersion: 3.1\n\n" + F.TRAINING_BAN)
        self.p.write("site-packages/pyx-3.1.dist-info/licenses/LICENSE", F.TRAINING_BAN)
        self.p.write("vendor/lib/LICENSE", F.TDM)
        self.p.write(".git/node_modules/x/package.json", '{"name":"hidden"}')
        self.p.write(".git/node_modules/x/LICENSE", F.VENDOR)

    def test_scans_all_ecosystems_and_skips_git(self):
        scanned, findings = scanner.scan(self.p.root)
        names = {f.package for f in findings}
        self.assertEqual(scanned, 5)  # project, good, @s/bad, pyx, vendor/lib
        self.assertEqual(names, {"@s/bad", "pyx", "vendor/lib"})
        self.assertNotIn("hidden", names)
        version = {f.package: f.version for f in findings}
        self.assertEqual(version["@s/bad"], "2.0.0")
        self.assertEqual(version["pyx"], "3.1")

    def test_project_own_license_is_scanned(self):
        self.p.write("LICENSE", F.TDM)
        _, findings = scanner.scan(self.p.root)
        self.assertTrue(any(f.file == "LICENSE" and f.rule == "TDM-OPT-OUT" for f in findings))

    def test_file_size_limit(self):
        self.p.write("node_modules/big/package.json", '{"name":"big"}')
        self.p.write("node_modules/big/LICENSE",
                     "x" * (scanner.MAX_BYTES + 10) + "\n" + F.VENDOR)
        _, findings = scanner.scan(self.p.root)
        self.assertNotIn("big", {f.package for f in findings})

    def test_ignore_is_repeatable_and_supports_wildcards(self):
        scanned, findings = scanner.scan(self.p.root, ["@s/*", "pyx"])
        self.assertEqual({f.package for f in findings}, {"vendor/lib"})
        self.assertEqual(scanned, 3)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.p = Project(self)
        self.p.write("node_modules/bad/package.json", '{"name":"bad","license":"MIT"}')
        self.p.write("node_modules/bad/LICENSE", F.VENDOR)
        self.p.write("node_modules/med/package.json", '{"name":"med","license":"MIT"}')
        self.p.write("node_modules/med/LICENSE", F.TDM)

    def test_default_fails_on_high(self):
        code, out, _ = run(self.p.root)
        self.assertEqual(code, 1)
        self.assertIn("AI-VENDOR-EXCLUSION", out)
        self.assertIn("Scanned 2 packages, flagged 2", out)

    def test_fail_on_never_and_levels(self):
        self.assertEqual(run(self.p.root, "--fail-on", "never")[0], 0)
        self.p.write("node_modules/bad/LICENSE", F.MIT)
        self.assertEqual(run(self.p.root)[0], 0)  # only medium left
        self.assertEqual(run(self.p.root, "--fail-on", "medium")[0], 1)
        self.assertEqual(run(self.p.root, "--fail-on", "low")[0], 1)

    def test_clean_project_exits_zero(self):
        p = Project(self)
        p.write("LICENSE", F.MIT)
        code, out, _ = run(p.root, "--color", "never")
        self.assertEqual(code, 0)
        self.assertIn("Nothing to flag", out)

    def test_min_severity_filters(self):
        code, out, _ = run(self.p.root, "--min-severity", "high", "--fail-on", "never")
        self.assertEqual(code, 0)
        self.assertIn("AI-VENDOR-EXCLUSION", out)
        self.assertNotIn("TDM-OPT-OUT", out)

    def test_min_severity_affects_exit_code(self):
        self.p.write("node_modules/bad/LICENSE", F.MIT)
        self.assertEqual(run(self.p.root, "--min-severity", "high", "--fail-on", "low")[0], 0)

    def test_json_output(self):
        code, out, _ = run(self.p.root, "--json", "--ignore", "med")
        doc = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(doc["scanned"], 1)
        self.assertEqual(doc["flagged"], 1)
        f = doc["findings"][0]
        self.assertEqual(
            set(f), {"package", "version", "file", "line", "excerpt", "rule", "severity"})
        self.assertEqual(f["severity"], "high")

    def test_ignore_option(self):
        code, out, _ = run(self.p.root, "--ignore", "bad", "--ignore", "med")
        self.assertEqual(code, 0)
        self.assertIn("Scanned 0 packages", out)

    def test_bad_path_and_bad_option(self):
        self.assertEqual(run(os.path.join(self.p.root, "nope"))[0], 2)
        self.assertEqual(run("--fail-on", "sometimes")[0], 2)

    def test_color_rules(self):
        saved = os.environ.pop("NO_COLOR", None)
        self.addCleanup(lambda: os.environ.__setitem__("NO_COLOR", saved) if saved else None)
        self.assertNotIn("\x1b[", run(self.p.root)[1])  # not a tty
        self.assertIn("\x1b[", run(self.p.root, "--color", "always")[1])
        os.environ["NO_COLOR"] = "1"
        self.addCleanup(os.environ.pop, "NO_COLOR", None)
        self.assertNotIn("\x1b[", run(self.p.root, "--color", "auto")[1])

    def test_default_path_is_current_directory(self):
        old = os.getcwd()
        self.addCleanup(os.chdir, old)
        os.chdir(self.p.root)
        code, out, _ = run()
        self.assertEqual(code, 1)
        self.assertIn("bad", out)


class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.p = Project(self)

    def test_apache_header_naming_deepmind_is_not_excluded(self):
        text = ('Copyright 2023 DeepMind Technologies Limited. Licensed under the Apache '
                'License, Version 2.0 (the "License"); you may not use this file except '
                'in compliance with the License.')
        found = scanner.scan_text(text, "LICENSE", "p", "1")
        self.assertEqual([f for f in found if f.severity in ("high", "medium")], [])

    def test_must_not_use_perplexity_is_not_excluded(self):
        found = scanner.scan_text("You must not use the Perplexity name.", "LICENSE", "p", "1")
        self.assertEqual([f for f in found if f.severity in ("high", "medium")], [])

    def test_summary_is_not_scanned(self):
        self.p.write("lib/x-1.0.dist-info/METADATA",
                     "Metadata-Version: 2.1\nName: x\nVersion: 1.0\n"
                     "Summary: Fast training on GPUs\n\n")
        scanned, findings = scanner.scan(self.p.root)
        self.assertEqual(scanned, 1)
        self.assertEqual(findings, [])

    def test_license_header_field_is_read(self):
        self.p.write("lib/x-1.0.dist-info/METADATA",
                     "Metadata-Version: 2.1\nName: x\nVersion: 1.0\n"
                     "License: LicenseRef-MITNC-1.0\n\nBody.\n")
        scanned, findings = scanner.scan(self.p.root)
        self.assertIn("LICENSEREF-MITNC", {f.rule for f in findings})
        self.assertEqual(scanned, 1)

    def test_nested_package_json_is_not_a_package(self):
        self.p.write("node_modules/a/package.json", '{"name": "a", "version": "1"}')
        self.p.write("node_modules/a/lib/package.json", '{"name": "b", "version": "1"}')
        self.p.write("node_modules/@s/c/package.json", '{"name": "@s/c", "version": "1"}')
        scanned, _ = scanner.scan(self.p.root)
        self.assertEqual(scanned, 2)

    def test_with_exception_id_is_not_checked(self):
        self.assertEqual(R.unknown_spdx_ids("GPL-2.0-only WITH Classpath-exception-2.0"), [])
        self.assertEqual(R.unknown_spdx_ids("LicenseRef-Acme WITH Foo"), ["LicenseRef-Acme"])

    def test_added_spdx_ids_are_known(self):
        for ident in ("BSD-2-Clause-Patent", "CC-BY-NC-4.0", "CC-BY-NC-SA-4.0",
                      "CC-BY-SA-4.0", "CC0-1.0", "Unlicense", "0BSD", "Zlib",
                      "BSL-1.0", "MPL-2.0", "LGPL-2.1-only", "LGPL-2.1-or-later",
                      "LGPL-3.0-only", "LGPL-3.0-or-later"):
            with self.subTest(ident):
                self.assertEqual(R.unknown_spdx_ids(ident), [])

    def test_utf16_bom_file_is_decoded(self):
        path = os.path.join(self.p.root, "LICENSE")
        with open(path, "wb") as fh:
            fh.write(F.VENDOR_OPENAI.encode("utf-16"))
        self.assertEqual(scanner._read(path), F.VENDOR_OPENAI)
        self.assertIn("AI-VENDOR-EXCLUSION", rules_of(scanner._read(path)))


class DemoProjectTests(unittest.TestCase):
    def test_demo_project(self):
        demo = os.path.join(os.path.dirname(__file__), "..", "examples", "demo-project")
        scanned, findings = scanner.scan(demo)
        self.assertEqual(scanned, 8)
        flagged = {(f.package, f.severity) for f in findings}
        self.assertIn(("zorblax-ui", "high"), flagged)
        self.assertIn(("wobblefrost", "high"), flagged)
        self.assertIn(("frumple-cache", "medium"), flagged)
        clean = {"quibbleparse", "@fnord/glimmer", "vendor/gronk", "demo-app"}
        self.assertFalse(clean & {f.package for f in findings})


if __name__ == "__main__":
    unittest.main()
