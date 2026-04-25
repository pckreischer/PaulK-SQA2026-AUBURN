"""
Tiny forensick-style event logger.

Writes one JSON record per event to ./forensick.log (append-only) so that CI
and V&V steps leave an audit trail. Designed so any script can do::

    from forensick import forensick_event
    forensick_event("event_name", "human message", extra={...})

The five integration points for Task 4 are:
  1. requirement parsing (generate_requirements.py -- optional instrumentation)
  2. atomic-rule selection (generate_test_cases.py)
  3. missing requirement detection (generate_test_cases.py)
  4. verification pass/fail (verify.py)
  5. validation pass/fail (validate.py)
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOG_PATH = Path(os.environ.get("FORENSICK_LOG", "forensick.log"))


def forensick_event(
    event: str,
    message: str,
    *,
    level: str = "INFO",
    extra: dict[str, Any] | None = None,
) -> None:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "event": event,
        "message": message,
    }
    if extra:
        record["extra"] = extra
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(record) + "\n")
    # Mirror to stdout so CI logs are immediately readable
    print(f"[forensick:{level}] {event}: {message}")
