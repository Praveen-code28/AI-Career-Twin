#!/bin/sh
# Container entrypoint.
#
# PostgreSQL schemas are owned by Alembic, so migrations run before the server
# starts whenever the configured database is Postgres. SQLite installs keep
# using ``create_all`` and skip this step. Set CARREERTWIN_RUN_MIGRATIONS=1 to
# force migrations or =0 to skip them.
set -eu

run_migrations="${CARREERTWIN_RUN_MIGRATIONS:-auto}"
if [ "$run_migrations" = "auto" ]; then
    case "${CARREERTWIN_DATABASE_URL:-}" in
        postgresql*|postgres*) run_migrations="1" ;;
        *) run_migrations="0" ;;
    esac
fi

if [ "$run_migrations" = "1" ]; then
    echo "Applying database migrations..."
    alembic upgrade head
fi

exec "$@"
