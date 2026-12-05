"""Read the data rows written by Duplicator's PHP multi-threaded SQL exporter."""

import re
from collections import defaultdict


TABLE = re.compile(rb"CREATE TABLE IF NOT EXISTS `(\w+)` \(")
COLUMN = re.compile(rb"  `(\w+)` ")
INSERT = re.compile(rb"INSERT IGNORE INTO `(\w+)` VALUES")
VALUE = re.compile(rb'(?:("(?:[^"\\]|\\.)*")|(NULL|-?\d+(?:\.\d+)?))([,)])')
ESCAPE = re.compile(rb"\\(.)")
ESCAPES = {b"0": b"\0", b"b": b"\b", b"n": b"\n", b"r": b"\r", b"t": b"\t", b"Z": b"\x1a"}
TABLES = {
    "users", "usermeta", "posts", "postmeta", "options", "terms", "termmeta",
    "term_relationships", "term_taxonomy", "woocommerce_order_items",
    "woocommerce_order_itemmeta",
}


def parse_row(line, columns):
    values = []
    offset = 1
    while True:
        match = VALUE.match(line, offset)
        if match is None:
            raise ValueError(f"unsupported SQL value in column {len(values) + 1}")
        quoted, bare, delimiter = match.groups()
        if quoted is not None:
            data = ESCAPE.sub(lambda m: ESCAPES.get(m[1], m[1]), quoted[1:-1])
            values.append(data.decode("utf-8", errors="surrogateescape"))
        else:
            values.append(None if bare == b"NULL" else bare.decode("ascii"))
        offset = match.end()
        if delimiter == b")":
            break
    if len(values) != len(columns) or line[offset:] not in (b",", b";"):
        raise ValueError("unexpected row width or terminator")
    return dict(zip(columns, values))


def load_dump(path, prefix):
    columns = defaultdict(list)
    rows = defaultdict(list)
    table_prefix = prefix.encode("ascii")
    reading_schema = table = None
    with path.open("rb") as dump:
        if b"DUPLICATOR" not in dump.readline():
            raise ValueError("expected a Duplicator PHP multi-threaded SQL dump")
        for line_number, raw in enumerate(dump, 2):
            line = raw.rstrip(b"\r\n")
            if match := TABLE.fullmatch(line):
                reading_schema = match[1].removeprefix(table_prefix).decode("ascii")
                if reading_schema.startswith("wc_orders"):
                    raise ValueError("HPOS order tables require a different importer")
            elif reading_schema and (match := COLUMN.match(line)):
                columns[reading_schema].append(match[1].decode("ascii"))
            elif match := INSERT.fullmatch(line.rstrip()):
                table = match[1].removeprefix(table_prefix).decode("ascii")
                table = table if table in TABLES and match[1].startswith(table_prefix) else None
                reading_schema = None
            elif table:
                try:
                    if not line.startswith(b"("):
                        raise ValueError("expected a Duplicator data row")
                    rows[table].append(parse_row(line, columns[table]))
                except ValueError as exc:
                    raise ValueError(f"{table}, line {line_number}: {exc}") from exc
                if line.endswith(b";"):
                    table = None
    missing = TABLES - {"termmeta"} - columns.keys()
    if table or missing or not rows["posts"]:
        raise ValueError(f"incomplete dump or incorrect table prefix; missing tables: {sorted(missing)}")
    return rows
