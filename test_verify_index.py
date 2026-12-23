import unittest
from verify_index import platforms, verify


class IndexTests(unittest.TestCase):
    def test_platforms(self):
        def item(arch, char):
            return {"platform": {"os":"linux", "architecture":arch},
                    "digest":"sha256:"+char*64}
        a, b = item("amd64", "a"), item("arm64", "b")
        self.assertEqual(platforms({"schemaVersion":2, "manifests":[b, a]}),
                         {"amd64":a["digest"], "arm64":b["digest"]})
        for items in ([], [b], [a, a], [a, b, b], [a, item("arm64","a")],
                      [a,item("arm64","z")], [b,item("amd64","/")]):
            with self.assertRaises(ValueError):
                platforms({"schemaVersion":2, "manifests":items})
        with self.assertRaises(ValueError):
            verify("latest")
