import contextlib
import io
import hashlib
import subprocess
import unittest
from unittest.mock import patch as mock

from release import lookup, main, parse, patch, versions


class Releases(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(parse("cpp-libfuzzer-v0.1.2"), ("cpp-libfuzzer", "0.1.2"))
        for name in ["control-v1.0.0", "cpp-v1.0", "base-v00.1.2", "base-v1.0.0-rc1", "main"]:
            with self.assertRaises(ValueError):
                parse(name)

    def test_patch_and_retry(self):
        tags = ["cpp-v0.9.9", "cpp-v0.10.1", "base-v2.3.4", "cpp-v1.0.0-rc"]
        self.assertEqual(versions("cpp", tags), [(0, 9, 9), (0, 10, 1)])
        self.assertEqual(patch("cpp", tags, "new", lambda tag: ""), ("cpp-v0.10.2", True))
        self.assertEqual(patch("cpp", tags, "old", lambda tag: "old" if tag == tags[0] else ""),
                         ("cpp-v0.9.9", False))
        self.assertEqual(patch("cpp-libfuzzer", tags, "new", lambda tag: ""), ("", False))

    @mock("release.subprocess.run")
    def test_registry_error_never_allows_a_push(self, run):
        for msg in ["unauthorized", "timeout", "unexpected EOF", "other: not found"]:
            run.return_value = subprocess.CompletedProcess([], 1, b"", msg.encode())
            with self.assertRaises(RuntimeError):
                lookup("example")
        run.return_value = subprocess.CompletedProcess([], 1, b"", b"ERROR: example: not found")
        self.assertEqual(lookup("example"), "")
        data = b'{"schemaVersion": 2, "manifests": []}'
        run.return_value = subprocess.CompletedProcess([], 0, data, b"")
        self.assertEqual(lookup("example"), "sha256:" + hashlib.sha256(data).hexdigest())

class Cascade(unittest.TestCase):
    @mock("release.lookup")
    @mock("release.git")
    def test_reserve_once_and_retry(self, git, lookup):
        tags = {"base-v0.1.0": "", "cpp-v0.2.0": ""}
        pushes = []
        def run(*args):
            if args == ("tag", "--list"):
                return "\n".join(tags)
            if args[0] == "for-each-ref":
                return tags[args[-1].split("/")[-1]]
            if args[0] == "-c":
                tags[args[-4]] = args[-2]
            if args[0] == "push":
                pushes.append(args[-1])
            return "same-commit"
        git.side_effect = run
        parent = "sha256:" + "1" * 64
        lookup.return_value = ""
        for attempt in range(2):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                main("cpp", "base-v0.1.0", parent)
            self.assertIn("version=0.2.1", out.getvalue())
            self.assertIn("parent=ghcr.io/yafuzzer/base@" + parent, out.getvalue())
        self.assertEqual(pushes, ["refs/tags/cpp-v0.2.1"])
        with self.assertRaises(ValueError):
            main("cpp", "base-v0.1.0", "")
        lookup.return_value = parent
        with self.assertRaises(ValueError):
            main("cpp", "base-v0.1.0", "sha256:" + "a"*64)
        self.assertEqual(len(pushes), 1)

    @mock("release.lookup")
    @mock("release.git")
    def test_existing_manual_release_does_not_reselect_parent(self, git, lookup):
        git.return_value = "same-commit"
        lookup.return_value = "sha256:" + "a"*64
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main("cpp", "cpp-v0.2.0", "")
        lookup.assert_called_once_with("ghcr.io/yafuzzer/cpp:0.2.0")
        self.assertIn("existing=sha256:", out.getvalue())
        self.assertFalse(any(call.args[0]=="push" for call in git.call_args_list))
