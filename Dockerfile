
# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

ARG ORACLELINUX_IMAGE=oraclelinux:9-slim@sha256:2aec3940ecce6e008c59040c9e62945ad6ecb810ce893253e216b49732546132

# ---------------------------------------------------------------------------
# Stage 1: Compile Python
# ---------------------------------------------------------------------------

FROM ${ORACLELINUX_IMAGE} AS python-builder

ARG PYTHON_VERSION=3.12.16
ARG PYTHON_SHA256=b5796915dc45ff745cfb4e990a7e7c93d6f546328a102ce31448d69ebc37575c

ENV PYTHON_PREFIX=/opt/python \
    PATH="/opt/python/bin:${PATH}"

RUN microdnf install -y \
        gcc \
        make \
        curl \
        tar \
        xz \
        openssl-devel \
        bzip2-devel \
        libffi-devel \
        zlib-devel \
        xz-devel \
        readline-devel \
        sqlite-devel \
        ncurses-devel \
        libuuid-devel \
        expat-devel \
    && microdnf clean all

WORKDIR /usr/src

RUN curl -fsSLO \
        "https://www.python.org/ftp/python/${PYTHON_VERSION}/Python-${PYTHON_VERSION}.tar.xz" \
    && echo "${PYTHON_SHA256}  Python-${PYTHON_VERSION}.tar.xz" | sha256sum -c - \
    && tar -xJf "Python-${PYTHON_VERSION}.tar.xz" \
    && cd "Python-${PYTHON_VERSION}" \
    && ./configure \
        --prefix="${PYTHON_PREFIX}" \
        --with-ensurepip=install \
        --with-openssl=/usr \
        --with-openssl-rpath=auto \
    && make -j2 \
    && make install \
    && cd / \
    && rm -rf /usr/src/*

RUN PYTHON_MM="${PYTHON_VERSION%.*}" \
    && ln -sf "python${PYTHON_MM}" "${PYTHON_PREFIX}/bin/python3" \
    && ln -sf "python${PYTHON_MM}" "${PYTHON_PREFIX}/bin/python" \
    && ln -sf "pip${PYTHON_MM}" "${PYTHON_PREFIX}/bin/pip3" \
    && ln -sf "pip${PYTHON_MM}" "${PYTHON_PREFIX}/bin/pip" \
    && "${PYTHON_PREFIX}/bin/python" --version \
    && "${PYTHON_PREFIX}/bin/python" -c "import bz2, ctypes, lzma, readline, sqlite3, ssl, uuid, xml.etree.ElementTree; print('Python modules: OK')" \
    && "${PYTHON_PREFIX}/bin/python" -m pip --version

# ---------------------------------------------------------------------------
# Stage 2: Python runtime
# ---------------------------------------------------------------------------

FROM ${ORACLELINUX_IMAGE} AS python-runtime

ENV PYTHON_PREFIX=/opt/python \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/opt/python/bin:${PATH}"

RUN microdnf install -y \
        ca-certificates \
        openssl-libs \
        bzip2-libs \
        libffi \
        zlib \
        xz-libs \
        readline \
        sqlite-libs \
        ncurses-libs \
        libuuid \
        expat \
        libzstd \
        shadow-utils \
    && microdnf clean all

COPY --from=python-builder /opt/python /opt/python

RUN python --version \
    && python -c "import bz2, ctypes, lzma, readline, sqlite3, ssl, uuid, xml.etree.ElementTree; print('Runtime modules: OK')" \
    && groupadd --system app \
    && useradd --system --gid app --home-dir /app app \
    && mkdir -p /app \
    && chown app:app /app

WORKDIR /app

# ---------------------------------------------------------------------------
# Stage 3: Application base
# ---------------------------------------------------------------------------

FROM python-runtime AS base

COPY pyproject.toml README.md ./
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./

RUN python -m pip install --upgrade pip setuptools \
    && python -m pip install -e ".[dev]"

# ---------------------------------------------------------------------------
# Stage 4: Development
# ---------------------------------------------------------------------------

FROM base AS development

RUN python -m pip install -e ".[dev]"

USER app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9000", "--reload"]

# ---------------------------------------------------------------------------
# Stage 5: Production
# ---------------------------------------------------------------------------

FROM base AS production

# pip is required during build, but not at runtime.
# Remove it and its vendored dependencies from the production image.
RUN python -m pip uninstall --yes pip \
    && python -c "import importlib.util; assert importlib.util.find_spec('pip') is None; print('pip successfully removed')"

USER app

EXPOSE 9000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9000/api/v1/health/ready', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9000"]
