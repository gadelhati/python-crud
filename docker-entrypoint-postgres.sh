#!/bin/bash
# Minimal entrypoint compatible with the official postgres image variables:
# POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB, POSTGRES_INITDB_ARGS
# and scripts in /docker-entrypoint-initdb.d (*.sh, *.sql, *.sql.gz).
set -Eeo pipefail

die() { echo "ERRO: $*" >&2; exit 1; }

# `docker run image -c max_connections=200` -> postgres -c max_connections=200
if [ "${1:0:1}" = '-' ]; then
    set -- postgres "$@"
fi

if [ "$1" = 'postgres' ] && [ ! -s "${PGDATA}/PG_VERSION" ]; then
    : "${POSTGRES_USER:=postgres}"
    : "${POSTGRES_DB:=${POSTGRES_USER}}"
    [ -n "${POSTGRES_PASSWORD}" ] || die "defina POSTGRES_PASSWORD para inicializar o banco"

    pwfile="$(mktemp)"
    printf '%s' "${POSTGRES_PASSWORD}" > "${pwfile}"

    # shellcheck disable=SC2086  # POSTGRES_INITDB_ARGS is intentionally word-split
    initdb --username="${POSTGRES_USER}" --pwfile="${pwfile}" \
           --auth-local=trust --auth-host=scram-sha-256 \
           --encoding=UTF8 ${POSTGRES_INITDB_ARGS}
    rm -f "${pwfile}"

    # Accept remote connections (password required).
    {
        echo
        echo "host all all all scram-sha-256"
    } >> "${PGDATA}/pg_hba.conf"
    echo "listen_addresses = '*'" >> "${PGDATA}/postgresql.conf"

    # Temporary server on the unix socket only, used to create DB and run init scripts.
    pg_ctl -D "${PGDATA}" -o "-c listen_addresses='' -c unix_socket_directories=/tmp" -w start

    export PGHOST=/tmp PGUSER="${POSTGRES_USER}" PGDATABASE=postgres
    if [ "${POSTGRES_DB}" != 'postgres' ]; then
        createdb "${POSTGRES_DB}"
    fi
    export PGDATABASE="${POSTGRES_DB}"

    for f in /docker-entrypoint-initdb.d/*; do
        [ -e "${f}" ] || continue
        case "${f}" in
            *.sh)     echo "executando ${f}"; bash "${f}" ;;
            *.sql)    echo "executando ${f}"; psql -v ON_ERROR_STOP=1 -f "${f}" ;;
            *.sql.gz) echo "executando ${f}"; gunzip -c "${f}" | psql -v ON_ERROR_STOP=1 ;;
            *)        echo "ignorando ${f}" ;;
        esac
    done

    pg_ctl -D "${PGDATA}" -m fast -w stop
    unset PGHOST PGUSER PGDATABASE

    echo "Banco inicializado."
fi

exec "$@"
