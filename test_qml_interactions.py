"""Windows or desktop Qt smoke test; mock only, never changes display ramps."""
import unittest, sys
from pathlib import Path
from PySide6.QtQuickControls2 import QQuickStyle
QQuickStyle.setStyle('Basic')
from PySide6.QtGui import QGuiApplication, QHoverEvent
from PySide6.QtCore import QEvent, Qt, QPointF
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest
from preview_qml import Mock

def visual_item(parent, name):
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        found = visual_item(child, name)
        if found is not None:
            return found
    return None

class QmlTests(unittest.TestCase):
    def test_load_and_edit(self):
        app=QGuiApplication.instance() or QGuiApplication([])
        mock=Mock(); mock.overrides={}; engine=QQmlApplicationEngine()
        engine.rootContext().setContextProperty('bridge',mock)
        engine.load(str(Path(__file__).with_name('NightSight.qml')))
        self.assertTrue(engine.rootObjects())
        win=engine.rootObjects()[0]; win.setProperty('page',0); QTest.qWait(300)
        def item(name):
            return visual_item(win.contentItem(), name)

        def position(control, x=None):
            return control.mapToScene(QPointF(control.width()/2 if x is None else x, control.height()/2)).toPoint()

        picker=item('monitorPicker'); self.assertEqual(picker.property('count'),2)
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(picker))
        QTest.qWait(100)
        choices = visual_item(win.contentItem(), 'monitorPicker_choices')
        self.assertIsNotNone(choices)
        first = visual_item(choices, 'monitorPicker_option_0')
        second = visual_item(choices, 'monitorPicker_option_1')
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertGreaterEqual(choices.height(), first.height() + second.height())
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(second))
        QTest.qWait(50)
        self.assertEqual(mock.state['monitor'], 1)
        mock.adjust('Gamma',170); QTest.qWait(50)
        slider=item('slider_Gamma'); self.assertIsNotNone(slider); self.assertEqual(slider.property('value'),170)
        field=item('input_Gamma'); self.assertIsNotNone(field); self.assertEqual(field.property('text'),'170')
        handle = slider.property('handle')
        QTest.mousePress(win, Qt.MouseButton.LeftButton, pos=position(handle))
        end = position(slider, slider.width() * 0.8)
        QTest.mouseMove(win, end, delay=25)
        QTest.mouseRelease(win, Qt.MouseButton.LeftButton, pos=end)
        self.assertGreater(mock.state['controls'][0]['value'], 170)
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(field))
        QTest.keyClick(win, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        for digit in (Qt.Key.Key_1, Qt.Key.Key_8, Qt.Key.Key_5):
            QTest.keyClick(win, digit)
        QTest.keyClick(win, Qt.Key.Key_Return)
        self.assertEqual(mock.state['controls'][0]['value'], 185)
        self.assertEqual(slider.property('value'), 185)
        win.setProperty('page', 8)
        QTest.qWait(50)
        preset_button = item('applyLlSight')
        self.assertTrue(preset_button.isVisible())
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(preset_button))
        self.assertEqual(win.property('page'), 8)
        self.assertEqual(mock.state['monitor'], 1)
        self.assertEqual(mock.state['llMode'], 'scope')
        cool_tint = item('llScopeSlider_1')
        context_help = item('contextHelp')
        def hover(control, event_type):
            QGuiApplication.sendEvent(control, QHoverEvent(
                event_type, QPointF(5, 5), QPointF(position(control)), QPointF(),
                Qt.KeyboardModifier.NoModifier))
        hover(cool_tint, QEvent.Type.HoverEnter)
        self.assertIn('blue-green', context_help.property('text'))
        hover(cool_tint, QEvent.Type.HoverLeave)
        diagnostic_nav = item('nav_5')
        hover(diagnostic_nav, QEvent.Type.HoverEnter)
        self.assertIn('Inspect', context_help.property('text'))
        hover(diagnostic_nav, QEvent.Type.HoverLeave)
        cool_tint.forceActiveFocus()
        QTest.qWait(80)
        self.assertIn('blue-green', context_help.property('text'))
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(cool_tint, cool_tint.width() / 2))
        self.assertLess(mock.state['llScopeControls'][1]['value'], 100)
        self.assertEqual(mock.state['llMode'], 'scope')
        self.assertTrue(mock.state['active'])
        self.assertEqual(slider.property('value'), 185)

        ll_slider = item('llSlider_0')
        self.assertIsNotNone(ll_slider)
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(ll_slider, ll_slider.width() * .75))
        self.assertGreater(mock.state['llControls'][0]['value'], 45)
        shadow_button = item('applyLlShadows')
        base_picker = item('llShadowBase')
        self.assertEqual(base_picker.property('currentIndex'), 1)

        def choose_base(index):
            QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(base_picker))
            QTest.qWait(100)
            option = item('llShadowBase_option_' + str(index))
            self.assertIsNotNone(option)
            QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(option))
            self.assertEqual(mock.state['llBase'], index)

        choose_base(0)
        mock.adjust_ll(0, 50)
        self.assertEqual(base_picker.property('currentIndex'), 0)
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(shadow_button))
        self.assertEqual(mock.state['llMode'], 'shadows')
        choose_base(1)
        mock.adjust_ll(1, 70)
        self.assertEqual(base_picker.property('currentIndex'), 1)
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(shadow_button))
        self.assertEqual(mock.state['llMode'], 'enhancement_shadows')
        choose_base(2)
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(shadow_button))
        self.assertEqual(mock.state['llMode'], 'scope_shadows')
        disable = item('disableLlShadows')
        self.assertTrue(disable.isEnabled())
        QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(disable))
        self.assertEqual(mock.state['llMode'], 'scope')
        self.assertTrue(mock.state['active'])
        self.assertFalse(disable.isEnabled())
        for index, active in ((1, True), (0, False)):
            choose_base(index)
            QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(shadow_button))
            self.assertTrue(disable.isEnabled())
            QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=position(disable))
            self.assertEqual(mock.state['llMode'], '')
            self.assertEqual(mock.state['active'], active)
        self.assertEqual(mock.state['controls'][0]['value'], 185)
        win.close()
if __name__=='__main__': unittest.main()

