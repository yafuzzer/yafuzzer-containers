#!/bin/bash
set -euo pipefail
family=$1
case "$family" in
  cpp) parent=base ;;
  cpp-libfuzzer) parent=cpp ;;
  *) exit 2 ;;
esac
ref=${2:-yafuzzer-$parent:check}
if [[ "$ref" != "yafuzzer-$parent:check" ]]; then
    [[ "$ref" =~ ^ghcr\.io/yafuzzer/${parent}@sha256:[0-9a-f]{64}$ ]]
fi
image="yafuzzer-$family:check"
docker build --pull=false -f Dockerfile.family --build-arg PARENT="$ref" --build-arg FAMILY="$family" -t "$image" .
test "$(docker inspect --format '{{ index .Config.Labels "io.yafuzzer.family" }}' "$image")" = "$family"
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /tmp:rw,nosuid,nodev --entrypoint /bin/sh "$image" -ec '
    test "$(id -u)" = 65534 && test -x /yafwd && test ! -e /control
    for tool in gcc g++ clang clang++ make cmake ninja pkg-config ld; do command -v "$tool"; done
    echo "int main(){return 0;}" | clang++ -x c++ - -o /tmp/inert
    if test "$1" = cpp-libfuzzer; then
        find "$(clang -print-resource-dir)" -name "libclang_rt.fuzzer-*.a" | grep -q .
    fi
' check "$family"
