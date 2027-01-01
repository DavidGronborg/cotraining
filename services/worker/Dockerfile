# CoTraining: one image, four entrypoints (api, tick, moment, media). TECH-SPEC section 1, SPEC 5.
# Build context: the repository root.
#   docker build -f services/worker/Dockerfile -t cotraining:dev .
#   docker run --rm cotraining:dev api|tick|moment|media
#   docker run --rm --entrypoint alembic cotraining:dev upgrade head   (the migrate job; needs the database variables)
# Base images are pinned by digest (read 2026-12-20 with `docker buildx imagetools inspect`).
# No ffmpeg (video dropped by D4). Pillow (W14a media job) installs from its manylinux wheel with its own
# libjpeg, so no system package is added.

FROM ghcr.io/astral-sh/uv:0.13.3@sha256:bee0a2a458fd956c5df7b8b4c5fed2257b0af34866e3da7b51db0be3acb375d1 AS uv

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dependencies first, so a source change does not reinstall them.
COPY services/api/pyproject.toml services/api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY services/api/cotraining ./cotraining
# The hosted migrate job (caj-cotraining-migrate) runs `alembic upgrade head` from /app;
# alembic.ini's script_location is %(here)s/alembic.
COPY services/api/alembic.ini ./alembic.ini
COPY services/api/alembic ./alembic
RUN uv sync --frozen --no-dev

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER app

ENV PATH=/app/.venv/bin:$PATH \
    PORT=8000
EXPOSE 8000

ENTRYPOINT ["python", "-m", "cotraining.entrypoints"]
CMD ["api"]
