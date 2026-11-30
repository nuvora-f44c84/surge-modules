#!/usr/bin/env python3
"""Validation tests for modular Surge rule sets."""

import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
RULES_DIR = ROOT / "rules"

DOMAIN_ONLY_TYPES = {
    "DOMAIN",
    "DOMAIN-SUFFIX",
    "DOMAIN-KEYWORD",
    "DOMAIN-WILDCARD",
    "URL-REGEX",
}

ALLOWED_TYPES = DOMAIN_ONLY_TYPES | {
    "PROCESS-NAME",
    "PROTOCOL",
}


def load_rules(filename: str) -> list[str]:
    path = RULES_DIR / filename
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


class ModularRulesetsTests(unittest.TestCase):
    def assertValidRuleset(
        self, filename: str, min_count: int = 1, allowed_types: set[str] = ALLOWED_TYPES
    ):
        rules = load_rules(filename)
        self.assertGreaterEqual(len(rules), min_count)
        self.assertEqual(len(rules), len(set(rules)), f"Duplicate entries in {filename}")
        for rule in rules:
            rtype, rval = rule.split(",", 1)
            self.assertIn(rtype, allowed_types, f"Unsupported rule type in {filename}: {rule}")
            if rtype != "URL-REGEX":
                self.assertNotIn(",", rval, f"Unexpected policy column in {filename}: {rule}")

    def test_all_modular_rulesets_syntax(self):
        self.assertValidRuleset("Telemetry-Reject.list", min_count=2, allowed_types=DOMAIN_ONLY_TYPES)
        self.assertValidRuleset(
            "Direct-Exceptions.list",
            min_count=5,
            allowed_types=DOMAIN_ONLY_TYPES | {"PROCESS-NAME"},
        )
        self.assertValidRuleset("Dev.list", min_count=13, allowed_types=DOMAIN_ONLY_TYPES)
        self.assertValidRuleset("Google.list", min_count=31, allowed_types=DOMAIN_ONLY_TYPES)
        self.assertValidRuleset("AI-Domains.list", min_count=245, allowed_types=DOMAIN_ONLY_TYPES)
        self.assertValidRuleset("STUN.list", min_count=2, allowed_types=DOMAIN_ONLY_TYPES)
        self.assertValidRuleset("STUN-Protocol.list", min_count=1, allowed_types={"PROTOCOL"})
        self.assertValidRuleset("Antigravity-Process.list", min_count=4, allowed_types={"PROCESS-NAME"})

    def test_separation_of_concerns(self):
        dev_rules = set(load_rules("Dev.list"))
        google_rules = set(load_rules("Google.list"))
        proc_rules = set(load_rules("Antigravity-Process.list"))
        ai_domains = set(load_rules("AI-Domains.list"))

        self.assertTrue(dev_rules.isdisjoint(google_rules))
        self.assertTrue(all(not r.startswith("PROCESS-NAME,") for r in google_rules))
        self.assertTrue(all(not r.startswith("PROCESS-NAME,") for r in ai_domains))
        self.assertIn("DOMAIN-SUFFIX,github.com", dev_rules)
        self.assertIn("DOMAIN-SUFFIX,huggingface.co", dev_rules)
        self.assertIn("DOMAIN-SUFFIX,run.app", dev_rules)
        self.assertIn("DOMAIN-SUFFIX,google.com", google_rules)
        self.assertIn("PROCESS-NAME,Antigravity", proc_rules)


if __name__ == "__main__":
    unittest.main()
