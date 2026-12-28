"""Resolve a release of one image family. Only the tag workflow calls main."""
import hashlib
import json
import re
import subprocess
import sys

PARENT = {"base": None, "cpp": "base", "cpp-libfuzzer": "cpp"}
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
DIGEST = re.compile(r"sha256:[a-f0-9]{64}")
REGISTRY = "ghcr.io/yafuzzer/"


def parse(tag):
    family, sep, version = tag.partition("-v")
    if not sep or family not in PARENT or not re.fullmatch(VERSION, version):
        raise ValueError("invalid family release tag")
    return family, version


def versions(family, tags):
    releases = []
    for tag in tags:
        try:
            name, version = parse(tag)
        except ValueError:
            continue
        if name == family:
            releases.append(tuple(map(int, version.split("."))))
    return sorted(releases)


def patch(family, tags, marker, notes):
    """A retry must reuse its reservation, even after a later release."""
    candidates = versions(family, tags)
    for version in reversed(candidates):
        ref = family + "-v" + ".".join(map(str, version))
        if notes(ref) == marker:
            return ref, False
    if not candidates:
        return "", False  # The first version of each family is manual.
    major, minor, last = candidates[-1]
    return f"{family}-v{major}.{minor}.{last + 1}", True


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def lookup(ref):
    """Distinguish a missing manifest from a registry or permission failure."""
    result = subprocess.run(
        ["docker", "buildx", "imagetools", "inspect", ref, "--raw"],
        capture_output=True, timeout=90,
    )
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        if detail.endswith(ref + ": not found") or "manifest unknown" in detail.lower():
            return ""
        raise RuntimeError(f"Cannot establish whether {ref} exists: {detail}")
    manifest = json.loads(result.stdout)
    if manifest.get("schemaVersion") != 2 or not ("manifests" in manifest or "config" in manifest):
        raise ValueError("unexpected manifest")
    return "sha256:" + hashlib.sha256(result.stdout).hexdigest()


def main(family, trigger, parent_digest):
    source, manual = parse(trigger)
    parent = PARENT[family]
    tags = git("tag", "--list").splitlines()
    if git("rev-parse", f"refs/tags/{trigger}^{{commit}}") != git("rev-parse", "HEAD"):
        raise ValueError("release tag moved")
    git("merge-base", "--is-ancestor", "HEAD", "origin/main")
    image = REGISTRY + family
    if source == family:
        version = manual
        existing = lookup(f"{image}:{version}")
        if parent and not existing:
            available = versions(parent, tags)
            if not available:
                raise ValueError("release the parent first")
            latest = ".".join(map(str, available[-1]))
            parent_digest = lookup(REGISTRY + parent + ":" + latest)
    else:
        if (not parent or not DIGEST.fullmatch(parent_digest)
                or source not in (parent, PARENT[parent])):
            raise ValueError("unverified parent")
        marker = f"Yafuzzer cascade {trigger} {parent}@{parent_digest}"
        ref, reserve = patch(
            family, tags, marker,
            lambda tag: git("for-each-ref", "--format=%(contents:subject)", "refs/tags/" + tag),
        )
        if not ref:
            print("enabled=false")
            return
        _, version = parse(ref)
        existing = lookup(f"{image}:{version}")
        if reserve and existing:
            raise ValueError("next patch already exists without its reservation")
        if reserve:
            git("-c", "user.name=github-actions[bot]", "-c",
                "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                "tag", "-a", ref, "-m", marker, "HEAD")
            git("push", "origin", "refs/tags/" + ref)
        elif git("rev-parse", f"refs/tags/{ref}^{{commit}}") != git("rev-parse", "HEAD"):
            raise ValueError("reserved release belongs to another commit")
    if parent and not existing and not DIGEST.fullmatch(parent_digest):
        raise ValueError("missing parent digest")
    print("enabled=true")
    print("version=" + version)
    print("existing=" + existing)
    print("parent=" + (REGISTRY + parent + "@" + parent_digest if parent and parent_digest else ""))


if __name__ == "__main__":
    main(*sys.argv[1:])
