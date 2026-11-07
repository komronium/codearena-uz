# Go from alpine's own package, like the other compiled images. The sandbox is read-only (only /tmp is writable) and a
# build writes its cache, so a cold build would recompile the standard library for every submission (many seconds,
# past the 30 s compile limit on a busy machine). The packages solutions import are compiled once here into /opt/gocache;
# the language's compile command copies it into the tmpfs first (see apps/problems/migrations/0022_go.py).
FROM alpine:3.20
RUN apk add --no-cache go
ENV GOPATH=/tmp/gopath GOCACHE=/tmp/gocache GOFLAGS=-buildvcs=false GOTOOLCHAIN=local CGO_ENABLED=0 HOME=/tmp
COPY warm.go /tmp/warm.go
RUN mkdir -p /opt/gocache && GOCACHE=/opt/gocache go build -o /dev/null /tmp/warm.go && rm /tmp/warm.go \
    && chmod -R a+rX /opt/gocache && du -sh /opt/gocache
WORKDIR /work
