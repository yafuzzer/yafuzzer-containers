FROM golang@sha256:8bee1901f1e530bfb4a7850aa7a479d17ae3a18beb6e09064ed54cfd245b7191 AS toolchain
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS base
RUN apt-get update && apt-get install -y --no-install-recommends make=4.4.1-2 ca-certificates=20250419+deb13u1 && rm -rf /var/lib/apt/lists/*

FROM base AS watchdog-build
RUN --network=none --mount=type=bind,from=toolchain,source=/usr/local/go,target=/usr/local/go --mount=type=bind,target=/src --mount=type=tmpfs,target=/tmp \
    cd /src/watchdog && CGO_ENABLED=0 GOCACHE=/tmp/cache /usr/local/go/bin/go build -buildvcs=false -trimpath -o /yafwd ./cmd/yafwd

FROM base AS runtime
LABEL org.opencontainers.image.source="https://github.com/yafuzzer/yafuzzer-containers" io.yafuzzer.family="base" io.yafuzzer.contract="1" io.yafuzzer.watchdog="0.1.2"
COPY --from=watchdog-build /yafwd /yafwd
ENV GOMAXPROCS=1
WORKDIR /work
USER 65534:65534
ENTRYPOINT ["/yafwd"]

FROM base AS build
RUN --network=none --mount=type=bind,from=toolchain,source=/usr/local/go,target=/usr/local/go --mount=type=bind,target=/src --mount=type=tmpfs,target=/tmp \
    export PATH=/usr/local/go/bin:$PATH GOCACHE=/tmp/cache GOFLAGS=-buildvcs=false && \
    mkdir /out && cd /src && make all && cd watchdog && CGO_ENABLED=0 go build -trimpath -o /out/yafwd ./cmd/yafwd

FROM base
LABEL org.opencontainers.image.source="https://github.com/yafuzzer/yafuzzer-containers" io.yafuzzer.family="control" io.yafuzzer.watchdog="0.1.2"
COPY --from=build /out/ /
COPY --chmod=0555 start /start
ENV GOMAXPROCS=1
WORKDIR /work
USER 65534:65534
ENTRYPOINT ["/start"]
