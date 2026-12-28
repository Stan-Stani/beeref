from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt
import pytest

from beeref.items import BeePixmapItem


POS = QtCore.QPointF(220, 130)


@pytest.fixture
def big_view(view):
    """A view that can be scrolled in every direction."""
    view.parent.resize(500, 300)
    view.scene.addItem(
        BeePixmapItem(QtGui.QImage(2000, 2000,
                                   QtGui.QImage.Format.Format_RGB32)))
    QtWidgets.QApplication.processEvents()
    view.centerOn(1000, 1000)
    yield view


def scroll(view, dx, dy, phase=Qt.ScrollPhase.ScrollUpdate,
           modifiers=Qt.KeyboardModifier.NoModifier):
    event = QtGui.QWheelEvent(
        POS, POS, QtCore.QPoint(dx, dy), QtCore.QPoint(dx * 2, dy * 2),
        Qt.MouseButton.NoButton, modifiers, phase, False)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)


def gesture(view, gesture_type, value=0.0):
    event = QtGui.QNativeGestureEvent(
        gesture_type, QtGui.QPointingDevice.primaryPointingDevice(), 2,
        POS, POS, POS, value, QtCore.QPointF())
    QtWidgets.QApplication.sendEvent(view.viewport(), event)


def scroll_values(view):
    return (view.horizontalScrollBar().value(),
            view.verticalScrollBar().value())


@pytest.mark.parametrize('phase', [Qt.ScrollPhase.ScrollUpdate,
                                   Qt.ScrollPhase.ScrollMomentum])
def test_scroll_pans_with_the_fingers(phase, big_view):
    x, y = scroll_values(big_view)
    scroll(big_view, 30, -20, phase)
    assert scroll_values(big_view) == (x - 30, y + 20)
    assert big_view.get_scale() == 1


def test_mouse_wheel_still_zooms(big_view):
    scroll(big_view, 0, 60, Qt.ScrollPhase.NoScrollPhase)
    assert big_view.get_scale() == pytest.approx(1.12)


def test_scroll_with_command_zooms(big_view):
    modifiers = Qt.KeyboardModifier.ControlModifier
    scroll(big_view, 0, 60, modifiers=modifiers)
    assert big_view.get_scale() == pytest.approx(1.12)
    # The scroll fading out mustn't keep on zooming
    scroll(big_view, 0, 60, Qt.ScrollPhase.ScrollMomentum, modifiers)
    assert big_view.get_scale() == pytest.approx(1.12)


def test_scroll_with_other_modifiers_uses_wheel_settings(big_view):
    x, y = scroll_values(big_view)
    scroll(big_view, 0, 20, modifiers=(Qt.KeyboardModifier.ShiftModifier
                                       | Qt.KeyboardModifier.ControlModifier))
    assert scroll_values(big_view) == (x + 20, y)


@pytest.mark.parametrize('value,scale', [(0.1, 1.1), (-0.1, 0.9)])
def test_pinch_zooms(value, scale, big_view):
    gesture(big_view, Qt.NativeGestureType.ZoomNativeGesture, value)
    assert big_view.get_scale() == pytest.approx(scale)


def test_pinch_ignores_invalid_shrinking(big_view):
    gesture(big_view, Qt.NativeGestureType.ZoomNativeGesture, -1.5)
    assert big_view.get_scale() == pytest.approx(0.1)


@pytest.mark.parametrize('flipped', [False, True])
def test_pinch_keeps_point_under_cursor(flipped, big_view):
    if flipped:
        big_view.on_action_flip_view(True)
    before = big_view.mapToScene(POS.toPoint())
    gesture(big_view, Qt.NativeGestureType.BeginNativeGesture)
    for value in [0.007] * 150 + [-0.005] * 150:
        gesture(big_view, Qt.NativeGestureType.ZoomNativeGesture, value)
    after = big_view.mapFromScene(before)
    gesture(big_view, Qt.NativeGestureType.EndNativeGesture)
    assert (after - POS.toPoint()).manhattanLength() <= 2
    assert big_view.pinch_ref_point is None


def test_other_gestures_are_left_alone(big_view):
    gesture(big_view, Qt.NativeGestureType.RotateNativeGesture, 10)
    assert big_view.get_scale() == 1


def test_pinch_without_items(view):
    gesture(view, Qt.NativeGestureType.ZoomNativeGesture, 0.1)
    assert view.get_scale() == 1
