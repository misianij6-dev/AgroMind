"""Logging that never prints credentials (NFR-010)."""
import logging
import re

_SECRET = re.compile(r"(mongodb(\+srv)?://[^:/]+:)[^@]+(@)|((password|token|secret|authorization)[\"']?\s*[:=]\s*[\"']?)[^\s,\"'}]+", re.I)


class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        red = _SECRET.sub(lambda m: (m.group(1) + "***" + m.group(3)) if m.group(1) else m.group(4) + "***", msg)
        if red != msg:
            record.msg, record.args = red, ()
        return True


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    for h in logging.getLogger().handlers:
        h.addFilter(RedactFilter())
