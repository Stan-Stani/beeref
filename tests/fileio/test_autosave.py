import os
import os.path
import time

from beeref.fileio import autosave


def test_get_recovery_dir(settings):
    expected = os.path.join(
        os.path.dirname(settings.fileName()), 'autosave')
    assert autosave.get_recovery_dir(settings) == expected


def test_list_recovery_files_when_dir_missing(settings):
    assert autosave.list_recovery_files(settings) == []


def test_list_recovery_files_ignores_non_bee_files(settings):
    dirname = autosave.get_recovery_dir(settings)
    os.makedirs(dirname)
    open(os.path.join(dirname, 'notes.txt'), 'w').close()
    assert autosave.list_recovery_files(settings) == []


def test_list_recovery_files_sorted_newest_first(settings):
    dirname = autosave.get_recovery_dir(settings)
    os.makedirs(dirname)
    older = os.path.join(dirname, 'older.bee')
    newer = os.path.join(dirname, 'newer.bee')
    open(older, 'w').close()
    now = time.time()
    os.utime(older, (now - 100, now - 100))
    open(newer, 'w').close()
    os.utime(newer, (now, now))

    assert autosave.list_recovery_files(settings) == [newer, older]


def test_new_recovery_filename_creates_dir(settings):
    dirname = autosave.get_recovery_dir(settings)
    assert os.path.isdir(dirname) is False
    filename = autosave.new_recovery_filename(settings)
    assert os.path.isdir(dirname) is True
    assert os.path.dirname(filename) == dirname
    assert filename.endswith('.bee')


def test_new_recovery_filename_is_unique(settings):
    filename1 = autosave.new_recovery_filename(settings)
    filename2 = autosave.new_recovery_filename(settings)
    assert filename1 != filename2


def test_remove_recovery_file(settings, tmpdir):
    filename = os.path.join(tmpdir, 'test.bee')
    open(filename, 'w').close()
    autosave.remove_recovery_file(filename)
    assert os.path.exists(filename) is False


def test_remove_recovery_file_when_missing(settings, tmpdir):
    filename = os.path.join(tmpdir, 'doesnotexist.bee')
    # Should not raise:
    autosave.remove_recovery_file(filename)
