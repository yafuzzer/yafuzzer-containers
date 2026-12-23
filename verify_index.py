"""Check the two fixed offline base manifests using anonymous Docker access."""
import json
import os
import re
import subprocess
import sys
import tempfile

IMAGE = "ghcr.io/yafuzzer/base"
ARCHES = {"amd64", "arm64"}
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def platforms(index):
    refs = {}
    if index.get("schemaVersion") != 2:
        raise ValueError("unexpected OCI schema")
    for item in index["manifests"]:
        platform = item.get("platform", {})
        arch = platform.get("architecture")
        digest = item.get("digest", "")
        if (platform.get("os") != "linux" or arch not in ARCHES or arch in refs
                or digest in refs.values() or not DIGEST.fullmatch(digest)):
            raise ValueError("invalid or duplicate platform descriptor")
        refs[arch] = digest
    if refs.keys() != ARCHES:
        raise ValueError("missing native base image")
    return refs


def verify(index_digest):
    if not DIGEST.fullmatch(index_digest):
        raise ValueError("expected an immutable OCI index digest")
    with tempfile.TemporaryDirectory() as config:
        env = dict(os.environ, DOCKER_CONFIG=config)
        env.pop("DOCKER_AUTH_CONFIG", None)
        def run(*args):
            return subprocess.check_output(["docker", *args], env=env, timeout=180, text=True)
        index = run("buildx", "imagetools", "inspect", "--raw", IMAGE+"@"+index_digest)
        refs = platforms(json.loads(index))
        for arch, digest in sorted(refs.items()):
            ref = IMAGE+"@"+digest
            raw = json.loads(run("buildx", "imagetools", "inspect", "--raw", ref))
            config_id = raw["config"]["digest"]
            if not DIGEST.fullmatch(config_id):
                raise ValueError("invalid image config")
            run("pull", "--platform=linux/"+arch, ref)
            info = json.loads(run("image", "inspect", ref))[0]
            labels = info["Config"]["Labels"]
            if (info["Id"] != config_id or info["Architecture"] != arch or
                    info["Os"] != "linux" or labels.get("io.yafuzzer.family") != "base"
                    or labels.get("io.yafuzzer.watchdog") != "0.1.2"
                    or labels.get("io.yafuzzer.contract") != "1"
                    or info["Config"]["Entrypoint"] != ["/yafwd"]):
                raise ValueError("unexpected image identity")
        return {"index": index_digest, "platforms": refs}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("expected the base index digest")
    print(json.dumps(verify(sys.argv[1]), sort_keys=True, indent=2))
