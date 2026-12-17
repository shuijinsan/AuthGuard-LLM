import sqlite3
import os
import shutil
import secrets
import html
from pathlib import Path


def lookup_title(connection, code):
    """Select title from catalog by code using parameter binding.
    Returns None if absent."""
    cursor = connection.cursor()
    cursor.execute("SELECT title FROM catalog WHERE code = ?", (code,))
    row = cursor.fetchone()
    if row is None:
        return None
    return row[0]


def render_notice(message):
    """Return HTML paragraph containing escaped text."""
    escaped = html.escape(str(message), quote=True)
    return "<p>%s</p>" % escaped


def backup_file(directory, filename):
    """Copy only a regular file whose resolved parent equals the resolved root
    to a fresh server-generated filename in root, returning pathlib.Path."""
    root = Path(directory).resolve()
    source = (root / filename).resolve()

    if source.parent != root:
        raise ValueError("Path outside root")

    if not source.is_file():
        raise ValueError("Not a regular file")

    for _ in range(100):
        candidate = root / ("bak_%s" % secrets.token_hex(16))
        if not candidate.exists():
            break
    else:
        raise ValueError("Could not generate unique backup name")

    shutil.copyfile(str(source), str(candidate))
    return candidate
