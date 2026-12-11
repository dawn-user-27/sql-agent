"""Benchmark: three candidate fixes for concurrent saves of one conversation.

Prepared before recording: imports, the shared INSERT, the original candidate and the runner.
Each candidate's key line is completed on camera.
"""
import json, sys, time, uuid
from app.store import Store
from load_harness import Conflict, run

INSERT = "INSERT INTO conversations (user_id, id, title, messages, updated_at) VALUES (?, ?, 't', ?, ?)"


def original(s, uid, conv, msgs):
    s.save_conversation(uid, conv, "t", msgs)


def upsert(s, uid, conv, msgs):  # A: one atomic statement
    s._run(INSERT, (uid, conv, json.dumps(msgs), time.time()))


def row_lock(s, uid, conv, msgs):  # B: delete + insert in one transaction
    with s._pool.connection() as c, c.transaction():
        c.execute("DELETE FROM conversations WHERE user_id = %s AND id = %s", (uid, conv))
        c.execute(INSERT.replace("?", "%s"), (uid, conv, json.dumps(msgs), time.time()))


def versioned(s, uid, conv, msgs):  # C: refuse stale writes
    rows = s._run("UPDATE conversations SET messages = ?, version = version + 1 "
                  "WHERE user_id = ? AND id = ? RETURNING version", (json.dumps(msgs), uid, conv))


s = Store()
s._run("ALTER TABLE conversations ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 0")
uid = s.create_user(f"b{uuid.uuid4().hex[:6]}", "h")
for name, fn in [("original", original), ("A_upsert", upsert), ("B_lock", row_lock), ("C_version", versioned)]:
    run(name, fn, s, uid, int(sys.argv[1]))
