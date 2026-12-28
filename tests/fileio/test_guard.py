import os
import subprocess
import sys
from unittest.mock import patch

import pytest

from beeref.fileio.guard import FileGuard, FlockLock, QtLock, fcntl


HOLD_LOCK = """
import sys
from beeref.fileio.guard import FileGuard
guard = FileGuard(sys.argv[1])
print(guard.try_lock(), flush=True)
sys.stdin.read()
"""


@pytest.fixture
def beefile(tmpdir):
    filename = os.path.join(tmpdir, 'test.bee')
    with open(filename, 'w') as f:
        f.write('foo')
    yield filename


@pytest.fixture
def other_process(beefile):
    """A second process that has the bee file open."""
    process = subprocess.Popen(
        [sys.executable, '-c', HOLD_LOCK, beefile],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    assert process.stdout.readline().strip() == 'True'
    yield process
    process.kill()
    process.communicate()


def test_try_lock_and_release(beefile):
    guard = FileGuard(beefile)
    assert guard.try_lock() is True
    assert guard.is_locked() is True
    assert os.path.exists(guard.lock_filename) is True
    guard.release()
    assert guard.is_locked() is False
    assert os.path.exists(guard.lock_filename) is False


def test_try_lock_when_open_in_other_process(beefile, other_process):
    guard = FileGuard(beefile)
    assert guard.try_lock() is False
    assert guard.is_locked() is False
    assert guard.holder()
    # Releasing a lock we don't have mustn't affect the other process
    guard.release()
    assert os.path.exists(guard.lock_filename) is True


def test_try_lock_takes_over_after_crash(beefile, other_process):
    other_process.kill()
    other_process.wait()
    guard = FileGuard(beefile)
    assert os.path.exists(guard.lock_filename) is True
    assert guard.try_lock() is True
    guard.release()


def test_try_lock_when_lock_file_cant_be_created(tmpdir):
    guard = FileGuard(os.path.join(tmpdir, 'missing', 'test.bee'))
    assert guard.try_lock() is True
    assert guard.is_locked() is False


def test_guards(beefile, tmpdir):
    guard = FileGuard(beefile)
    assert guard.guards(os.path.join(tmpdir, '.', 'test.bee')) is True
    assert guard.guards(os.path.join(tmpdir, 'other.bee')) is False


def test_changed(beefile):
    guard = FileGuard(beefile)
    assert guard.changed() is False
    guard.record()
    assert guard.changed() is False
    with open(beefile, 'a') as f:
        f.write('bar')
    assert guard.changed() is True
    guard.record()
    assert guard.changed() is False


def test_changed_when_file_missing(beefile):
    guard = FileGuard(beefile)
    guard.record()
    os.remove(beefile)
    assert guard.changed() is False


def test_holder_when_unknown(beefile):
    with patch('PyQt6.QtCore.QFileInfo.owner', return_value=''):
        assert FileGuard(beefile).holder() == 'unknown user'


@pytest.mark.skipif(not fcntl, reason='needs flock')
def test_flock_replaces_leftover_of_other_user(beefile):
    guard = FileGuard(beefile)
    with open(guard.lock_filename, 'w') as f:
        f.write('left behind')
    uid = os.geteuid()
    # The leftover seems to belong to someone else, the replacement to us
    with patch('os.geteuid', side_effect=[uid + 1, uid]):
        assert guard.try_lock() is True
    assert os.path.getsize(guard.lock_filename) == 0
    guard.release()


@pytest.mark.skipif(not fcntl, reason='needs flock')
def test_flock_retries_when_holder_removes_file(beefile):
    guard = FileGuard(beefile)
    flock = fcntl.flock
    calls = []

    def remove_first(fd, flags):
        if not calls:
            os.remove(guard.lock_filename)
        calls.append(fd)
        flock(fd, flags)

    with patch('fcntl.flock', side_effect=remove_first):
        assert guard.try_lock() is True
    assert len(calls) == 2
    assert FileGuard(beefile).try_lock() is False
    guard.release()


@pytest.mark.parametrize(
    'cls', [QtLock, pytest.param(FlockLock, marks=pytest.mark.skipif(
        not fcntl, reason='needs flock'))])
def test_locks(cls, tmpdir):
    filename = os.path.join(tmpdir, 'lock')
    lock, other = cls(filename), cls(filename)
    assert lock.acquire() is True
    assert lock.is_locked() is True
    assert other.acquire() is False
    lock.release()
    assert other.acquire() is True
    other.release()
    assert os.path.exists(filename) is False
    with pytest.raises(OSError):
        cls(os.path.join(tmpdir, 'missing', 'lock')).acquire()
