"""The policy expression language is the prototype's attack surface.

If a rule author (or anyone who can write to the rule file) can get arbitrary
Python executed, they get code execution on a host holding cloud credentials.
These tests pin that boundary.
"""

import unittest

from cloudguard.policy import (
    PolicyError,
    compile_expression,
    evaluate,
    has_plaintext_secret,
    has_wildcard_statement,
    internet_open_all_ports,
    port_open_to_internet,
    public_access_block_enabled,
    public_cidrs,
)


def ev(source, **ctx):
    return evaluate(compile_expression(source), ctx)


class SandboxTest(unittest.TestCase):
    def test_rejects_import(self):
        with self.assertRaises(PolicyError):
            compile_expression("__import__('os').system('id')")

    def test_rejects_dunder_attribute(self):
        with self.assertRaises(PolicyError):
            compile_expression("r.__class__")

    def test_rejects_lambda(self):
        with self.assertRaises(PolicyError):
            compile_expression("(lambda: 1)()")

    def test_rejects_comprehension(self):
        with self.assertRaises(PolicyError):
            compile_expression("[x for x in r]")

    def test_rejects_call_to_unknown_function(self):
        with self.assertRaises(PolicyError):
            compile_expression("open('/etc/passwd')")

    def test_rejects_indirect_call(self):
        with self.assertRaises(PolicyError):
            compile_expression("getattr(r, 'properties')")

    def test_rejects_keyword_arguments(self):
        with self.assertRaises(PolicyError):
            compile_expression("matches(value='a', pattern='a')")

    def test_rejects_unknown_bare_name(self):
        with self.assertRaises(PolicyError):
            ev("undefined_thing == 1")

    def test_rejects_empty(self):
        with self.assertRaises(PolicyError):
            compile_expression("   ")


class EvaluationTest(unittest.TestCase):
    def test_attribute_is_dict_lookup_not_getattr(self):
        ctx = {"r": {"properties": {"acl": "public-read"}}}
        self.assertTrue(ev("r.properties.acl == 'public-read'", **ctx))

    def test_missing_attribute_is_none(self):
        self.assertIsNone(ev("r.properties.nope.name", r={"properties": {}}))

    def test_operators(self):
        self.assertTrue(ev("1 < 2 < 3"))
        self.assertTrue(ev("'a' in ['a', 'b']"))
        self.assertTrue(ev("not (1 == 2)"))
        self.assertEqual(ev("2 * (3 + 4)"), 14)
        self.assertEqual(ev("'yes' if True else 'no'"), "yes")

    def test_public_cidrs(self):
        self.assertEqual(public_cidrs(["0.0.0.0/0", "10.0.0.0/8"]), ["0.0.0.0/0"])
        self.assertEqual(public_cidrs(["::/0"]), ["::/0"])
        self.assertEqual(public_cidrs(None), [])


class HelperTest(unittest.TestCase):
    def test_port_open_to_internet_handles_ranges(self):
        rules = [{"from_port": 20, "to_port": 25, "cidr_blocks": ["0.0.0.0/0"]}]
        self.assertTrue(port_open_to_internet(rules, 22))
        self.assertFalse(port_open_to_internet(rules, 443))

    def test_port_open_to_internet_ignores_private_cidrs(self):
        rules = [{"from_port": 22, "to_port": 22, "cidr_blocks": ["10.0.0.0/8"]}]
        self.assertFalse(port_open_to_internet(rules, 22))

    def test_port_open_to_internet_all_ports_idioms(self):
        self.assertTrue(port_open_to_internet([{"cidr_blocks": ["0.0.0.0/0"]}], 8080))
        self.assertTrue(
            port_open_to_internet(
                [{"from_port": 0, "to_port": 65535, "cidr_blocks": ["0.0.0.0/0"]}], 8080
            )
        )
        self.assertTrue(
            port_open_to_internet([{"ip_protocol": "-1", "cidr_blocks": ["0.0.0.0/0"]}], 8080)
        )

    def test_internet_open_all_ports_only_matches_all(self):
        self.assertTrue(
            internet_open_all_ports([{"from_port": 0, "to_port": 65535, "cidr_blocks": ["0.0.0.0/0"]}])
        )
        self.assertFalse(
            internet_open_all_ports([{"from_port": 443, "to_port": 443, "cidr_blocks": ["0.0.0.0/0"]}])
        )

    def test_wildcard_statement_requires_both_axes(self):
        all_actions = [{"effect": "Allow", "actions": ["*"], "resources": ["arn:aws:s3:::b/*"]}]
        self.assertFalse(has_wildcard_statement(all_actions))
        all_resources = [{"effect": "Allow", "actions": ["s3:GetObject"], "resources": ["*"]}]
        self.assertFalse(has_wildcard_statement(all_resources))
        both = [{"effect": "Allow", "actions": ["*"], "resources": ["*"]}]
        self.assertTrue(has_wildcard_statement(both))

    def test_wildcard_statement_honours_deny(self):
        deny = [{"effect": "Deny", "actions": ["*"], "resources": ["*"]}]
        self.assertFalse(has_wildcard_statement(deny))

    def test_plaintext_secret_heuristic(self):
        self.assertTrue(has_plaintext_secret({"DB_PASSWORD": "hunter2"}))
        self.assertFalse(has_plaintext_secret({"REPORT_TABLE": "reports_v2"}))
        self.assertFalse(has_plaintext_secret({"DB_PASSWORD": ""}))
        self.assertFalse(has_plaintext_secret(None))

    def test_public_access_block_requires_all_four(self):
        full = {
            "block_public_acls": True,
            "ignore_public_acls": True,
            "block_public_policy": True,
            "restrict_public_buckets": True,
        }
        self.assertTrue(public_access_block_enabled(full))
        partial = dict(full, ignore_public_acls=False)
        self.assertFalse(public_access_block_enabled(partial))
        self.assertFalse(public_access_block_enabled(None))


if __name__ == "__main__":
    unittest.main()
