# syntax=docker/dockerfile:1

FROM python:3.13.5-slim-bookworm AS base

ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/var/.venv \
    PATH="/var/.venv/bin:$PATH"

ARG USER_UID=1000
ARG GROUP_GID=1000
ARG USER_NAME=app
ARG APP_PATH=/var/app

RUN set -eux; \
    groupadd -r ${USER_NAME} --gid=${GROUP_GID}; \
    useradd -r ${USER_NAME} -g ${USER_NAME} --home-dir=/home/${USER_NAME} --uid=${USER_UID} --create-home; \
    mkdir -p ${APP_PATH} /var/.venv; \
    chown -R ${USER_NAME}:${USER_NAME} ${APP_PATH} /var/.venv

FROM base AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR ${APP_PATH}

COPY --chown=${USER_NAME}:${USER_NAME} pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv venv /var/.venv && \
    uv sync --locked --no-dev --no-install-project

FROM base AS runner

# Release version is injected by the publish workflow from the git tag.
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
LABEL org.opencontainers.image.version="${APP_VERSION}"

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
        libpq5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR ${APP_PATH}

COPY --from=builder --chown=${USER_NAME}:${USER_NAME} /var/.venv /var/.venv
COPY --chown=${USER_NAME}:${USER_NAME} app ${APP_PATH}/app

USER ${USER_NAME}

CMD ["uvicorn", "app.fast_api_app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "2"]
