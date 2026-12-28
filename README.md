# Yafuzzer containers

The fixed offline control image uses Debian 13 Slim on amd64 and arm64.
The Go toolchain is mounted only during compilation. Both stages share
the same Debian packages. The image contains yafwd 0.1.2 and a ten-second
inert binary emitting one synthetic observation. No uploaded code runs.

Run `bash check.sh /path/to/yafuzzer-watchdog` with Docker BuildKit and
Python 3. This exports the pinned commit, builds, runs without networking,
and checks the recorded outcome.

The control is an internal integration fixture. CI builds it directly from
this checkout on native amd64 and arm64 runners and keeps only SPDX reports.
The image stays on the test host as `yafuzzer-control:check`. It has no
release tags, registry package or independent version lifecycle. GHCR is
reserved for user-facing environments.

Daemon integration tests pin this repository by commit, run the same check
and use the freshly built image on the same runner. The build downloads
base layers and Debian packages as needed. The test process runs offline.

## Debian base

`bash base.sh ../yafuzzer-watchdog` builds the separate runtime target as
`yafuzzer-base:check`. The image has Debian 13 Slim, make, ca-certificates,
the Debian archive keyring, APT and yafwd 0.1.2. Contract 1 uses /yafwd,
UID/GID 65534 and /work. It excludes the Go toolchain and control program.

After review on main, a maintainer can tag `base-v0.1.0` to publish
`ghcr.io/yafuzzer/base:0.1.0`. No moving tag or scheduled releases.
CI checks both native platforms, records SPDX and provenance and tests
anonymous access by platform digest. GHCR may require an administrator to
make the first package public. Do not announce availability until the
anonymous verification and digest artifact have succeeded.

## C and C++ environments

Build the local base first, then run `bash family.sh cpp` followed by
`bash family.sh cpp-libfuzzer`. Each stage checks UID, tools, and linkage
of an inert C++ program without running the result. The engine layer checks
the compiler runtime archive. The only permitted external parent is the
expected GHCR family pinned by digest.

The direct compiler packages are pinned per native Debian architecture
under `packages/`. Debian currently uses a separate arm64 build suffix
for ninja-build. The local tags end in `:check` and remain on the build host.
