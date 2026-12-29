"""The erasure map covers the schema (W10, the plan's recurrence guard).

From the catalogs of a database at head: every column with a foreign key to ``users (id)``,
every ``uuid`` column (other than ``id``) with no foreign key at all, and every free-text column
(``text``, ``varchar``, ``char``, ``citext``, ``json``, ``jsonb`` and their arrays; review of
round 2, F-m5) of every public table must be named in
``cotraining.app.erasure.model.PERSONAL_DATA_MAP``, with how account deletion handles it; a uuid
column that holds no user id may instead be named in ``NOT_A_USER_ID`` with its reason (rework
round 2, F-M6: a user id kept without a foreign key, like ``domain_events.actor_id``, can no
longer pass unnoticed; the rule is a catalog fact, not a name pattern). A later
slice that adds a table or column holding personal data fails here until it says what erasure
does with it (and implements that in ``cotraining.adapters.db.erasure``). An entry for a column
that no longer exists fails too, so the map never drifts from the schema.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.erasure.model import NOT_A_USER_ID, PERSONAL_DATA_MAP
from tests.db.support import TestDb

_USER_KEYS = """
SELECT c.relname, a.attname
FROM pg_constraint k
JOIN pg_class c ON c.oid = k.conrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN pg_attribute a ON a.attrelid = k.conrelid AND a.attnum = ANY (k.conkey)
WHERE k.contype = 'f' AND k.confrelid = 'public.users'::regclass AND n.nspname = 'public'
"""
# Uuid columns, other than a table's own ``id``, that no foreign key covers: a user id stored
# without a key to ``users`` would hide here (rework round 2, F-M6).
_UNKEYED_UUIDS = """
SELECT c.relname, a.attname
FROM pg_attribute a
JOIN pg_class c ON c.oid = a.attrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind = 'r' AND a.attnum > 0 AND NOT a.attisdropped
  AND a.atttypid = 'uuid'::regtype AND a.attname <> 'id'
  AND NOT EXISTS (
      SELECT 1 FROM pg_constraint k
      WHERE k.contype = 'f' AND k.conrelid = c.oid AND a.attnum = ANY (k.conkey)
  )
"""
# Every type that holds free text: text, varchar, char, citext, json and jsonb, and arrays of the
# text types (review of round 2, F-m5: round 2 checked text, jsonb and text[] only).
_TEXT_COLUMNS = """
SELECT table_name, column_name FROM information_schema.columns
WHERE table_schema = 'public' AND table_name <> 'alembic_version'
  AND (
      data_type IN ('text', 'character varying', 'character', 'json', 'jsonb')
      OR udt_name = 'citext'
      OR (data_type = 'ARRAY' AND udt_name IN ('_text', '_varchar', '_bpchar', '_citext'))
  )
"""


async def _schema_columns(db: TestDb, conn: AsyncConnection | None = None) -> set[tuple[str, str]]:
    """The columns the guard finds; on ``conn`` when given (so a probe table created in that
    connection's open transaction is seen, rework round 3), else on a connection of its own."""
    if conn is not None:
        return await _columns_on(conn)
    engine = db.engine()
    try:
        async with engine.connect() as own:
            return await _columns_on(own)
    finally:
        await engine.dispose()


async def _columns_on(conn: AsyncConnection) -> set[tuple[str, str]]:
    keys = {(str(t), str(c)) for t, c in (await conn.execute(text(_USER_KEYS))).all()}
    uuids = await _unkeyed_uuids(conn)
    texts = {(str(t), str(c)) for t, c in (await conn.execute(text(_TEXT_COLUMNS))).all()}
    return keys | uuids | texts


async def _unkeyed_uuids(conn: AsyncConnection) -> set[tuple[str, str]]:
    return {(str(t), str(c)) for t, c in (await conn.execute(text(_UNKEYED_UUIDS))).all()}


def _mapped() -> set[tuple[str, str]]:
    """Every column the map names, and the uuid columns named as holding no user id."""
    personal = {
        (table, column) for table, columns in PERSONAL_DATA_MAP.items() for column in columns
    }
    return personal | set(NOT_A_USER_ID)


def missing_from_map(
    schema: set[tuple[str, str]], mapped: set[tuple[str, str]]
) -> list[tuple[str, str]]:
    return sorted(schema - mapped)


async def test_every_user_key_and_free_text_column_is_in_the_erasure_map(
    migrated_db: TestDb,
) -> None:
    schema = await _schema_columns(migrated_db)
    assert ("users", "email") in schema  # the catalog queries really find columns
    missing = missing_from_map(schema, _mapped())
    assert not missing, (
        f"columns account deletion does not handle: {missing}; add each to "
        "cotraining.app.erasure.model.PERSONAL_DATA_MAP and handle it in "
        "cotraining.adapters.db.erasure"
    )


async def test_the_erasure_map_names_no_column_that_does_not_exist(migrated_db: TestDb) -> None:
    engine = migrated_db.engine()
    try:
        async with engine.connect() as conn:
            rows = await conn.execute(
                text(
                    "SELECT table_name, column_name FROM information_schema.columns "
                    "WHERE table_schema = 'public'"
                )
            )
            existing = {(str(t), str(c)) for t, c in rows.all()}
    finally:
        await engine.dispose()
    assert sorted(_mapped() - existing) == []


async def test_a_column_left_out_of_the_map_is_reported(migrated_db: TestDb) -> None:
    # The negative control: drop one entry, and the guard names exactly that column.
    schema = await _schema_columns(migrated_db)
    assert missing_from_map(schema, _mapped() - {("devices", "user_id")}) == [
        ("devices", "user_id")
    ]


# --- Rework round 2 (F-M6): uuid columns with no foreign key -----------------------------------


async def test_the_uuid_rule_finds_the_unkeyed_user_ids(migrated_db: TestDb) -> None:
    engine = migrated_db.engine()
    try:
        async with engine.connect() as conn:
            uuids = await _unkeyed_uuids(conn)
    finally:
        await engine.dispose()
    # The user ids kept without a key, which the FK query alone missed (round 1's gap).
    assert {
        ("domain_events", "actor_id"),
        ("game_facts", "owner_id"),
        ("game_facts", "verifier_id"),
    } <= uuids
    assert set(NOT_A_USER_ID) <= uuids  # every allow-listed column really is an unkeyed uuid


async def test_the_map_and_the_non_user_list_do_not_overlap() -> None:
    personal = {
        (table, column) for table, columns in PERSONAL_DATA_MAP.items() for column in columns
    }
    assert personal & set(NOT_A_USER_ID) == set()
    assert all(reason.strip() for reason in NOT_A_USER_ID.values())


async def test_an_unkeyed_user_id_left_out_of_the_map_is_reported(migrated_db: TestDb) -> None:
    # Negative control (a): drop a uuid user column the FK query cannot see; the guard names it.
    schema = await _schema_columns(migrated_db)
    assert missing_from_map(schema, _mapped() - {("game_facts", "verifier_id")}) == [
        ("game_facts", "verifier_id")
    ]


async def test_a_new_unkeyed_uuid_column_is_reported(migrated_db: TestDb) -> None:
    # Negative control (b): a new table with a bare uuid column, named nothing like a user key,
    # fails the guard until it is classified.
    engine = migrated_db.engine()
    try:
        async with engine.begin() as conn:
            await conn.execute(text("CREATE TABLE zz_probe (id uuid PRIMARY KEY, who uuid)"))
        try:
            schema = await _schema_columns(migrated_db)
            assert missing_from_map(schema, _mapped()) == [("zz_probe", "who")]
        finally:
            async with engine.begin() as conn:
                await conn.execute(text("DROP TABLE zz_probe"))
    finally:
        await engine.dispose()


async def test_a_new_varchar_or_json_column_is_reported(migrated_db: TestDb) -> None:
    # Negative control (c), review of round 2 (F-m5): free text declared varchar, char, json or
    # varchar[] fails the guard until it is classified, as text and jsonb did. Rework round 3
    # (F-m11): the text-array branch gets probes of its own, char[] (``_bpchar``) and text[]
    # (``_text``).
    engine = migrated_db.engine()
    try:
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    "CREATE TABLE zz_probe_text (id uuid PRIMARY KEY, note varchar(40), "
                    "code char(4), doc json, tags varchar[], flags char(1)[], words text[])"
                )
            )
        try:
            schema = await _schema_columns(migrated_db)
            assert missing_from_map(schema, _mapped()) == [
                ("zz_probe_text", "code"),
                ("zz_probe_text", "doc"),
                ("zz_probe_text", "flags"),
                ("zz_probe_text", "note"),
                ("zz_probe_text", "tags"),
                ("zz_probe_text", "words"),
            ]
        finally:
            async with engine.begin() as conn:
                await conn.execute(text("DROP TABLE zz_probe_text"))
    finally:
        await engine.dispose()


async def test_a_new_citext_column_is_reported(migrated_db: TestDb) -> None:
    # Negative control (d), rework round 3 (F-m11): citext and citext[] fail the guard until
    # classified. One transaction, rolled back: neither the extension nor the table outlives it.
    engine = migrated_db.engine()
    try:
        async with engine.connect() as conn:
            transaction = await conn.begin()
            try:
                try:
                    await conn.execute(text("CREATE EXTENSION IF NOT EXISTS citext"))
                except DBAPIError as err:
                    pytest.skip(f"citext unavailable to the test role: {type(err.orig).__name__}")
                await conn.execute(
                    text(
                        "CREATE TABLE zz_probe_citext (id uuid PRIMARY KEY, nick citext, "
                        "nicks citext[])"
                    )
                )
                schema = await _schema_columns(migrated_db, conn)
                assert missing_from_map(schema, _mapped()) == [
                    ("zz_probe_citext", "nick"),
                    ("zz_probe_citext", "nicks"),
                ]
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()
