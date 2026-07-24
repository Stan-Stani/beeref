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

"""Helpers for the recovery files a scene is autosaved to before it has
ever been given a real filename via Save/Save As."""

import logging
import os
import os.path
import uuid


logger = logging.getLogger(__name__)


def get_recovery_dir(settings):
    return os.path.join(os.path.dirname(settings.fileName()), 'autosave')


def list_recovery_files(settings):
    """All leftover recovery files, most recently modified first."""

    dirname = get_recovery_dir(settings)
    if not os.path.isdir(dirname):
        return []

    files = [os.path.join(dirname, name) for name in os.listdir(dirname)
             if name.endswith('.bee')]
    files.sort(key=os.path.getmtime, reverse=True)
    return files


def new_recovery_filename(settings):
    dirname = get_recovery_dir(settings)
    os.makedirs(dirname, exist_ok=True)
    return os.path.join(dirname, f'{uuid.uuid4()}.bee')


def remove_recovery_file(filename):
    try:
        os.remove(filename)
    except OSError:
        logger.debug(f'Could not remove recovery file {filename}',
                     exc_info=True)
