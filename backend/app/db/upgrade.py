"""
Tiny schema upgrader for the prototype.

`create_all()` creates missing TABLES but never adds new COLUMNS to tables that
already exist, so an older nutriva.db would crash after an upgrade. This adds
any missing nullable column with ALTER TABLE ... ADD COLUMN. It only ever adds;
it never drops or changes data. A production system would use Alembic
migrations instead (noted in the README).
"""

from __future__ import annotations

from sqlalchemy import MetaData, inspect, text
from sqlalchemy.engine import Engine


def add_missing_columns(engine: Engine, metadata: MetaData) -> list[str]:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    added: list[str] = []
    with engine.begin() as conn:
        for table in metadata.sorted_tables:
            if table.name not in existing_tables:
                continue  # create_all() handles brand-new tables
            have = {c["name"] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in have or not column.nullable:
                    continue
                col_type = column.type.compile(dialect=engine.dialect)
                conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {col_type}'))
                added.append(f"{table.name}.{column.name}")
    return added
