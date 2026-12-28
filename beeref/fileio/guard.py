# This file is part of BeeRef.
#
# BeeRef is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# BeeRef is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with BeeRef.  If not, see <https://www.gnu.org/licenses/>.


"""Protects a bee file that is open in several BeeRef instances at once,
for example from two user accounts sharing a folder."""

import contextlib
import logging
import os
import os.path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

from PyQt6 import QtCore


logger = logging.getLogger(__name__)


class QtLock:
    """Lock for platforms without flock."""

    def __init__(self, filename):
        self._lock = QtCore.QLockFile(filename)
        # By default, locks count as abandoned after 30 seconds
        self._lock.setStaleLockTime(0)

    def is_locked(self):
        return self._lock.isLocked()

    def acquire(self):
        """Returns False if someone else has the lock.

        Raises OSError if the lock file can't be used.
        """
        if self._lock.tryLock(0):
            return True
        if self._lock.error() == QtCore.QLockFile.LockError.LockFailedError:
            return False
        raise OSError('Could not create lock file')

    def release(self):
        self._lock.unlock()


class FlockLock:
    """Same as QtLock, but also works between different users.

    On macOS, QLockFile can't look up processes of other users. It takes
    them for dead and steals their locks. With flock, the system itself
    keeps track of the lock and drops it when the process ends.
    """

    def __init__(self, filename):
        self.filename = filename
        self._fd = None

    def is_locked(self):
        return self._fd is not None

    def acquire(self):
        while True:
            fd = os.open(self.filename, os.O_RDONLY | os.O_CREAT, 0o644)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                return False
            except OSError:
                os.close(fd)
                raise
            if self._is_usable(fd):
                self._fd = fd
                return True
            os.close(fd)

    def _is_usable(self, fd):
        ours = os.fstat(fd)
        try:
            current = os.stat(self.filename)
        except FileNotFoundError:
            return False
        if ours.st_ino != current.st_ino:
            # The previous holder removed the file after we opened it
            return False
        if ours.st_uid != os.geteuid():
            # Left behind by another user. Replace it, as its owner tells
            # others who has the file open.
            try:
                os.remove(self.filename)
                return False
            except OSError:
                return True
        with contextlib.suppress(OSError):
            os.fchmod(fd, 0o644)  # Regardless of umask
        return True

    def release(self):
        if self._fd is None:
            return
        with contextlib.suppress(OSError):
            os.remove(self.filename)
        os.close(self._fd)
        self._fd = None


class FileGuard:
    """Tells other BeeRef instances that a file is open, and notices when
    the file has been changed by someone else.

    The lock is only advisory: a hidden file next to the bee file.
    """

    def __init__(self, filename):
        self.filename = os.path.realpath(filename)
        dirname, basename = os.path.split(self.filename)
        self.lock_filename = os.path.join(dirname, f'.{basename}.lock')
        self._lock = (FlockLock if fcntl else QtLock)(self.lock_filename)
        self._fingerprint = None

    def guards(self, filename):
        return self.filename == os.path.realpath(filename)

    def try_lock(self):
        """Returns False if the file is open in another BeeRef instance.

        If no lock file can be created (e.g. in a read-only directory),
        we carry on without one.
        """
        if self._lock.is_locked():
            return True
        try:
            acquired = self._lock.acquire()
        except OSError as e:
            logger.info(f'No lock file for {self.filename}: {e}')
            return True
        if not acquired:
            logger.info(f'{self.filename} is locked by {self.holder()}')
        return acquired

    def is_locked(self):
        return self._lock.is_locked()

    def holder(self):
        """The name of the user who has the file open."""
        return QtCore.QFileInfo(self.lock_filename).owner() or 'unknown user'

    def release(self):
        self._lock.release()

    def _current_fingerprint(self):
        try:
            stat = os.stat(self.filename)
        except OSError:
            return None
        return (stat.st_mtime_ns, stat.st_size)

    def record(self):
        """Remember the current state of the file as known to us."""
        self._fingerprint = self._current_fingerprint()

    def changed(self):
        """Whether someone else changed the file since the last record.

        A missing file doesn't count, as saving won't overwrite anything.
        """
        current = self._current_fingerprint()
        return (self._fingerprint is not None
                and current is not None
                and current != self._fingerprint)
