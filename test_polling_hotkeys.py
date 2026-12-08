import unittest
from hotkeys import key_label, parse_key
from polling_hotkeys import EdgeDetector

class ShortcutTests(unittest.TestCase):
    def setUp(self):
        self.detector=EdgeDetector([(1,0x4000,36),(2,0x4003,120)])
    def sample(self,*keys):
        return self.detector.sample(set(keys).__contains__)
    def test_single_press(self):
        self.assertEqual(self.sample(),[])
        self.assertEqual(self.sample(36),[1])
        self.assertEqual(self.sample(36),[])
        self.sample()
        self.assertEqual(self.sample(36),[1])
    def test_combo(self):
        self.sample()
        self.assertEqual(self.sample(120),[])
        self.assertEqual(self.sample(17,18,120),[2])
        self.assertEqual(self.sample(17,18,120),[])
        self.sample(120)
        self.assertEqual(self.sample(17,18,120),[])
    def test_start_held(self):
        self.assertEqual(self.sample(36),[])
        self.assertEqual(self.sample(36),[])
        self.sample()
        self.assertEqual(self.sample(36),[1])
    def test_extra_modifier(self):
        self.sample()
        self.assertEqual(self.sample(16,36),[])
        self.assertEqual(self.sample(17,18,16,120),[])

    def test_side_buttons_and_modifiers(self):
        self.detector = EdgeDetector([(4, *parse_key("Mouse 4")), (5, *parse_key("Ctrl+Mouse 5"))])
        self.assertEqual(self.sample(), [])
        self.assertEqual(self.sample(5), [4])
        self.assertEqual(self.sample(5), [])
        self.assertEqual(self.sample(), [])
        self.assertEqual(self.sample(6), [])
        self.assertEqual(self.sample(6, 17), [5])
        self.assertEqual(self.sample(6, 17), [])

    def test_legacy_virtual_keys_display_by_name(self):
        for saved, expected in (("VK:0:20", "Caps Lock"), ("VK:2:5", "Ctrl+Mouse 4"),
                                ("VK:0:6", "Mouse 5"), ("Ctrl+Alt+F9", "Ctrl+Alt+F9")):
            with self.subTest(saved=saved):
                self.assertEqual(key_label(saved), expected)
                self.assertEqual(parse_key(key_label(saved)), parse_key(saved))

if __name__=='__main__': unittest.main()
