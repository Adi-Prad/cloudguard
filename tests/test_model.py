"""Tests for the resource model and dependency graph."""

import unittest

from cloudguard.model import CloudGraph, Resource, delete_path, get_path, set_path


def res(rid, rtype="aws_s3_bucket", refs=None, **props):
    properties = dict(props)
    if refs:
        properties["references"] = refs
    return Resource(id=rid, type=rtype, properties=properties)


class PathTest(unittest.TestCase):
    def test_get_set_delete(self):
        doc = {"a": {"b": [{"c": 1}]}}
        self.assertEqual(get_path(doc, "a.b.0.c"), 1)
        self.assertIsNone(get_path(doc, "a.missing.c"))
        set_path(doc, "a.d.e", 2)
        self.assertEqual(doc["a"]["d"]["e"], 2)
        self.assertTrue(delete_path(doc, "a.d.e"))
        self.assertFalse(delete_path(doc, "a.d.e"))


class GraphTest(unittest.TestCase):
    def setUp(self):
        self.bucket = res("bucket")
        self.dist = res("dist", "aws_cloudfront_distribution", refs=["bucket"])
        self.app = res("app", "aws_instance", refs=["dist"], publicly_accessible=True)
        self.graph = CloudGraph([self.bucket, self.dist, self.app])

    def test_fan_in_counts_referrers(self):
        self.assertEqual(self.graph.fan_in("bucket"), 1)
        self.assertEqual(self.graph.fan_in("dist"), 1)
        self.assertEqual(self.graph.fan_in("app"), 0)

    def test_transitive_dependents_and_blast_radius(self):
        self.assertEqual(self.graph.transitive_dependents("bucket"), {"dist", "app"})
        self.assertEqual(self.graph.blast_radius("bucket"), 2)

    def test_self_reference_is_ignored(self):
        g = CloudGraph([res("x", refs=["x"])])
        self.assertEqual(g.fan_in("x"), 0)

    def test_exposure_signals(self):
        self.assertIn("publicly_accessible", self.graph.exposure_signals("app"))
        self.assertEqual(self.graph.exposure_signals("bucket"), [])

    def test_exposure_from_acl_and_ingress(self):
        g = CloudGraph(
            [
                res("b", acl="public-read"),
                res("sg", "aws_security_group", ingress=[{"from_port": 22, "to_port": 22,
                                                         "cidr_blocks": ["0.0.0.0/0"]}]),
            ]
        )
        self.assertIn("acl:public-read", g.exposure_signals("b"))
        self.assertIn("ingress:22", g.exposure_signals("sg"))
        self.assertTrue(g.is_exposed("sg"))

    def test_snapshot_restore_roundtrip(self):
        snap = self.graph.snapshot()
        self.graph.by_id("bucket").properties["acl"] = "private"
        self.graph.restore(snap)
        self.assertNotIn("acl", self.graph.by_id("bucket").properties)

    def test_copy_is_deep(self):
        clone = self.graph.copy()
        clone.by_id("bucket").properties["acl"] = "public-read"
        self.assertNotIn("acl", self.graph.by_id("bucket").properties)


if __name__ == "__main__":
    unittest.main()
