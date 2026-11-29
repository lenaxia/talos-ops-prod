# decke/smtprelay release binary on distroless — the upstream project ships
# no container image and third-party Hub images are unmaintained. Build:
#   curl -sL -o rel.tar.gz https://github.com/decke/smtprelay/releases/download/v1.14.0/smtprelay-v1.14.0-linux-amd64.tar.gz
#   tar xzf rel.tar.gz smtprelay
#   docker build -t ghcr.io/lenaxia/smtprelay:v1.14.0 . && docker push ghcr.io/lenaxia/smtprelay:v1.14.0
# The release binary is dynamically linked (glibc) — distroless base provides
# glibc plus the root CA bundle for upstream STARTTLS. Pin the digest below
# when rebuilding.
FROM gcr.io/distroless/base-debian12:nonroot@sha256:7f0c72cd138b442ae0deeb69c08b1acf5525439ba251a49ad93c320a061567e5
COPY smtprelay /smtprelay
USER nonroot:nonroot
ENTRYPOINT ["/smtprelay"]
