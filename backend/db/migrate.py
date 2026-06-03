"""Standalone migration script — run as: python -m backend.db.migrate"""

import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)


def main() -> None:
    try:
        from backend.db.connection import close_pool, init_db
        init_db()
        close_pool()
        log.info("Migration complete — all tables created successfully")
    except Exception as exc:
        log.error("Migration failed: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
