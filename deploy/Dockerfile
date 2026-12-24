# Packages a Linux-built `joyeer-site` binary together with `content/` and
# synced `specs/` for Azure Container Apps, Azure App Service, or any container
# host.
#
# Prepare before building the image:
#   1. python3 scripts/sync-specs.py
#   2. Build the Linux binary into `dist/joyeer-site`
#   3. docker build -f deploy/Dockerfile -t joyeer-net:latest .

FROM debian:bookworm-slim

RUN useradd --system --no-create-home --uid 10001 joyeer

WORKDIR /srv
COPY dist/joyeer-site /usr/local/bin/joyeer-site
COPY content /srv/content
COPY specs /srv/specs

RUN chmod 0755 /usr/local/bin/joyeer-site

ENV CONTENT_ROOT=/srv/content
ENV SPECS_ROOT=/srv/specs
ENV BIND_ADDRESS=0.0.0.0
ENV PORT=8080
ENV WORKERS=8
ENV SITE_TITLE=Joyeer
ENV SITE_URL=https://joyeer.net
ENV PARENT_BASE_URL=https://github.com/joyeer-lang/joyeer/blob/main
ENV REPO_URL=https://github.com/joyeer-lang/joyeer

EXPOSE 8080
USER joyeer

ENTRYPOINT ["/usr/local/bin/joyeer-site"]
