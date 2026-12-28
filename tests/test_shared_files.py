"""Two BeeRef windows working on the same file."""

import os
import shutil
import sqlite3
from unittest.mock import patch

from PyQt6 import QtGui, QtWidgets
import pytest

from beeref.fileio import FileGuard
from beeref.items import BeeTextItem


ASK_OPEN = 'beeref.view.BeeGraphicsView.ask_open_locked_file'
ASK_CONFLICT = 'beeref.view.BeeGraphicsView.ask_save_conflict'
SAVE_DIALOG = 'PyQt6.QtWidgets.QFileDialog.getSaveFileName'


@pytest.fixture
def beefile(tmpdir):
    filename = os.path.join(tmpdir, 'test.bee')
    root = os.path.dirname(__file__)
    shutil.copyfile(os.path.join(root, 'assets', 'test1item.bee'), filename)
    yield filename


@pytest.fixture
def other_view(view, qtbot):
    from beeref.__main__ import BeeRefMainWindow
    from beeref.actions.actions import actions
    # BeeRef only expects one window per process; clear the first one's
    # entries from the global action list
    for key in list(actions.keys()):
        if key.startswith('recent_files_'):
            actions.pop(key)
    main = BeeRefMainWindow(QtWidgets.QApplication.instance())
    qtbot.addWidget(main)
    yield main.view
    main.view.release_file()


def wait(view, qtbot):
    view.worker.wait()
    qtbot.wait(50)


def open_file(view, filename, qtbot):
    result = view.open_from_file(filename)
    if result:
        wait(view, qtbot)
    return result


def add_text(view, text):
    view.scene.addItem(BeeTextItem(text))
    view.undo_stack.push(QtGui.QUndoCommand())


def save(view, qtbot):
    view.on_action_save()
    wait(view, qtbot)


def count_items(filename):
    connection = sqlite3.connect(filename)
    try:
        return connection.execute('SELECT COUNT(*) FROM items').fetchone()[0]
    finally:
        connection.close()


def test_open_locks_until_new_scene(view, beefile, qtbot):
    assert open_file(view, beefile, qtbot) is True
    assert view.read_only is False
    assert FileGuard(beefile).try_lock() is False
    view.clear_scene()
    assert view.file_guard is None
    assert os.listdir(os.path.dirname(beefile)) == ['test.bee']


@patch(ASK_OPEN)
def test_reopening_own_file_doesnt_ask(ask_mock, view, beefile, qtbot):
    open_file(view, beefile, qtbot)
    open_file(view, beefile, qtbot)
    ask_mock.assert_not_called()
    assert view.file_guard.is_locked() is True


@patch(ASK_OPEN, return_value=None)
def test_open_locked_canceled_keeps_scene(
        ask_mock, view, other_view, beefile, qtbot):
    open_file(view, beefile, qtbot)
    add_text(other_view, 'foo')
    assert open_file(other_view, beefile, qtbot) is False
    ask_mock.assert_called_once()
    assert len(other_view.scene.items()) == 1
    assert other_view.filename is None


@patch('PyQt6.QtWidgets.QMessageBox.warning')
def test_open_error_releases_lock(warning_mock, view, tmpdir, qtbot):
    filename = os.path.join(tmpdir, 'broken.bee')
    with open(filename, 'w') as f:
        f.write('not a bee file')
    open_file(view, filename, qtbot)
    warning_mock.assert_called_once()
    assert view.file_guard is None


@patch(ASK_OPEN, return_value='read_only')
def test_read_only_saves_under_new_name(
        ask_mock, view, other_view, beefile, tmpdir, qtbot):
    open_file(view, beefile, qtbot)
    open_file(other_view, beefile, qtbot)
    assert other_view.read_only is True
    assert '[Read-only]' in other_view.parent.windowTitle()

    add_text(other_view, 'foo')
    new_file = os.path.join(tmpdir, 'new.bee')
    with patch(SAVE_DIALOG, return_value=(new_file, None)):
        save(other_view, qtbot)
    assert count_items(beefile) == 1
    assert count_items(new_file) == 2
    assert other_view.read_only is False
    assert other_view.filename == new_file
    assert FileGuard(new_file).try_lock() is False


@patch(ASK_OPEN, return_value='read_only')
def test_read_only_autosaves_to_recovery_file(
        ask_mock, view, other_view, beefile, qtbot):
    open_file(view, beefile, qtbot)
    open_file(other_view, beefile, qtbot)
    add_text(other_view, 'foo')
    other_view.on_autosave_timeout()
    wait(other_view, qtbot)
    assert count_items(beefile) == 1
    assert count_items(other_view.recovery_filename) == 2


@patch(ASK_CONFLICT)
def test_repeated_saves_and_autosaves_are_no_conflict(
        ask_mock, view, beefile, qtbot):
    open_file(view, beefile, qtbot)
    for text in ('foo', 'bar'):
        add_text(view, text)
        save(view, qtbot)
        add_text(view, text)
        view.on_autosave_timeout()
        # Doesn't wait for the autosave to finish first
        save(view, qtbot)
    ask_mock.assert_not_called()
    assert view.file_conflict is False
    assert count_items(beefile) == 5


@pytest.fixture
def conflict(view, other_view, beefile, qtbot):
    """Both windows edit the file; the other one has already saved."""
    with patch(ASK_OPEN, return_value='edit'):
        open_file(view, beefile, qtbot)
        open_file(other_view, beefile, qtbot)
    add_text(other_view, 'theirs')
    add_text(other_view, 'theirs')
    save(other_view, qtbot)
    assert count_items(beefile) == 3
    add_text(view, 'mine')


def test_conflict_canceled(conflict, view, beefile, qtbot):
    with patch(ASK_CONFLICT, return_value=None) as ask_mock:
        save(view, qtbot)
    ask_mock.assert_called_once()
    assert count_items(beefile) == 3
    assert view.undo_stack.isClean() is False
    assert '[Changed on disk]' in view.parent.windowTitle()


def test_conflict_save_as_keeps_both(
        conflict, view, beefile, tmpdir, qtbot):
    new_file = os.path.join(tmpdir, 'new.bee')
    with patch(ASK_CONFLICT, return_value='save_as'), \
         patch(SAVE_DIALOG, return_value=(new_file, None)):
        save(view, qtbot)
    assert count_items(beefile) == 3
    assert count_items(new_file) == 2
    assert view.file_conflict is False


def test_conflict_overwrite(conflict, view, beefile, qtbot):
    with patch(ASK_CONFLICT, return_value='overwrite') as ask_mock:
        save(view, qtbot)
        add_text(view, 'mine')
        save(view, qtbot)
    ask_mock.assert_called_once()
    assert count_items(beefile) == 3
    assert view.file_conflict is False


def test_conflict_autosave_leaves_file_alone(
        conflict, view, beefile, qtbot):
    for i in range(2):
        view.on_autosave_timeout()
        wait(view, qtbot)
    assert count_items(beefile) == 3
    assert count_items(view.recovery_filename) == 2
    assert view.undo_stack.isClean() is False

    # Overwriting still works after items were saved elsewhere
    with patch(ASK_CONFLICT, return_value='overwrite'):
        save(view, qtbot)
    assert count_items(beefile) == 2


@pytest.mark.parametrize('answer,overwritten', [
    (QtWidgets.QMessageBox.StandardButton.No, False),
    (QtWidgets.QMessageBox.StandardButton.Yes, True)])
def test_save_as_over_file_open_elsewhere(
        answer, overwritten, view, other_view, beefile, qtbot, item):
    open_file(view, beefile, qtbot)
    other_view.scene.addItem(item)
    add_text(other_view, 'foo')
    with patch(SAVE_DIALOG, return_value=(beefile, None)), \
         patch('PyQt6.QtWidgets.QMessageBox.question', return_value=answer):
        other_view.on_action_save_as()
        if overwritten:
            wait(other_view, qtbot)
    assert count_items(beefile) == (2 if overwritten else 1)
    assert view.file_changed_on_disk() is overwritten


@patch('PyQt6.QtWidgets.QMessageBox.warning')
def test_save_as_error_keeps_current_lock(
        warning_mock, view, beefile, tmpdir, qtbot):
    open_file(view, beefile, qtbot)
    target = os.path.join(tmpdir, 'missing', 'new.bee')
    with patch(SAVE_DIALOG, return_value=(target, None)):
        view.on_action_save_as()
        wait(view, qtbot)
    warning_mock.assert_called_once()
    assert view.filename == beefile
    assert view.file_guard.guards(beefile) is True
    assert view.file_guard.is_locked() is True


@pytest.mark.parametrize('method,buttons', [
    ('ask_open_locked_file',
     {'Open Read-Only': 'read_only', 'Edit Anyway': 'edit', 'Cancel': None}),
    ('ask_save_conflict',
     {'Save As...': 'save_as', 'Overwrite': 'overwrite', 'Cancel': None})])
def test_dialog_answers(method, buttons, view, beefile):
    view.filename = beefile
    args = (beefile, 'someone') if method == 'ask_open_locked_file' else ()
    for text, expected in buttons.items():
        def click(box):
            button, = [b for b in box.buttons()
                       if b.text().replace('&', '') == text]
            button.click()
        with patch.object(QtWidgets.QMessageBox, 'exec', click):
            assert getattr(view, method)(*args) == expected
