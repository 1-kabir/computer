"""PTY terminal integration tests: shell history on start, session isolation.

Covers:
- OI5: a fresh terminal loads command history so Up-arrow recalls old commands.
- OI2/OI3: multiple sessions keep independent output/state; closing one session
  does not affect another; reopening creates a new, unmixed session.
"""

import asyncio
import os
import shutil
import tempfile
import time

import pytest

# Keep config/data reads away from a real instance data directory.
os.environ.setdefault("CPTR_DATA_DIR", tempfile.mkdtemp(prefix="cptr-test-data-"))

from cptr.utils.identity import _current_identity  # noqa: E402
from cptr.utils.terminal import (  # noqa: E402
    IS_WINDOWS,
    _bash_init_content,
    _zsh_init_content,
    manager,
)

BASH = shutil.which("bash")
requires_bash = pytest.mark.skipif(
    IS_WINDOWS or not BASH, reason="needs Unix bash for PTY integration tests"
)


async def _read_until(session, needle: bytes, offset: int = 0, timeout: float = 8.0):
    """Read session output from offset until needle appears; return (text, offset)."""
    buf = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        data, offset = session.bytes_since(offset)
        if data:
            buf += data
            if needle in buf:
                return buf, offset
        await asyncio.sleep(0.05)
    raise AssertionError(f"timed out waiting for {needle!r}; got {buf[-400:]!r}")


def _use_bash_home(monkeypatch, home):
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("SHELL", BASH)


def test_bash_init_content_keeps_history_file():
    content = _bash_init_content("/home/alice", "/work/project")
    assert 'source "/home/alice/.bashrc"' in content
    assert 'HISTFILE="${HISTFILE:-$HOME/.bash_history}"' in content
    assert "cd /work/project" in content


def test_zsh_init_content_rewrites_temp_zdotdir_history():
    content = _zsh_init_content("/home/alice", "/work/project", "/tmp/cptr_zsh_abc")
    assert 'ZDOTDIR="/home/alice"' in content
    assert 'source "/home/alice/.zshrc"' in content
    # History defaults that resolved into the temp ZDOTDIR are rewritten home.
    assert '""|"/tmp/cptr_zsh_abc"/*) HISTFILE="$HOME/.zsh_history"' in content
    assert "cd /work/project" in content


@requires_bash
def test_bash_history_is_loaded_for_fresh_terminal(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / ".bash_history").write_text("printf 'HISTORY_SEED=%s\\n' 42\n")
    _use_bash_home(monkeypatch, home)

    async def scenario():
        session = manager.create(identity=_current_identity(), cwd=str(home))
        try:
            await asyncio.sleep(0.4)
            session.write(b"\x1b[A\n")  # Up-arrow recalls last command, Enter runs it
            out, _ = await _read_until(session, b"HISTORY_SEED=42\r\n")
            assert b"HISTORY_SEED=42" in out
        finally:
            manager.close(None, session.session_id)

    asyncio.run(scenario())


@requires_bash
def test_sessions_are_independent_and_reopen_stays_unmixed(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    work_one = tmp_path / "one"
    work_two = tmp_path / "two"
    work_one.mkdir()
    work_two.mkdir()
    _use_bash_home(monkeypatch, home)

    async def scenario():
        created = []
        try:
            one = manager.create(identity=_current_identity(), cwd=str(work_one))
            created.append(one.session_id)
            two = manager.create(identity=_current_identity(), cwd=str(work_two))
            created.append(two.session_id)
            assert one.session_id != two.session_id

            one.write(b"echo SESSION_ONE_OUT\n")
            two.write(b"echo SESSION_TWO_OUT\n")
            out_one, _ = await _read_until(one, b"SESSION_ONE_OUT\r\n")
            out_two, _ = await _read_until(two, b"SESSION_TWO_OUT\r\n")
            assert b"SESSION_TWO_OUT" not in out_one
            assert b"SESSION_ONE_OUT" not in out_two

            # Closing one terminal must leave the other session alive.
            assert manager.close(None, one.session_id) is True
            assert manager.get(None, one.session_id) is None

            two.write(b"echo SESSION_TWO_STILL\n")
            out_two_after, two_offset = await _read_until(two, b"SESSION_TWO_STILL\r\n")
            assert b"SESSION_TWO_STILL" in out_two_after

            # Reopening after a close yields a fresh session with no mixed output.
            reopened = manager.create(identity=_current_identity(), cwd=str(work_two))
            created.append(reopened.session_id)
            assert reopened.session_id != two.session_id
            assert reopened.session_id != one.session_id

            await asyncio.sleep(0.4)
            buffered, _ = reopened.bytes_since(0)
            assert b"SESSION_TWO_OUT" not in buffered
            assert b"SESSION_ONE_OUT" not in buffered

            reopened.write(b"echo SESSION_THREE_OUT\n")
            out_three, _ = await _read_until(reopened, b"SESSION_THREE_OUT\r\n")
            assert b"SESSION_THREE_OUT" in out_three

            # Output from the new terminal must not appear in the older one.
            two.write(b"echo SESSION_TWO_LAST\n")
            out_two_last, _ = await _read_until(two, b"SESSION_TWO_LAST\r\n", offset=two_offset)
            assert b"SESSION_THREE_OUT" not in out_two_last
        finally:
            for sid in created:
                manager.close(None, sid)

    asyncio.run(scenario())
