# -*- coding: utf-8 -*-
"""Apply remaining test expectation fixes for smart AI router."""
import io

TC = r"C:\Users\user\Downloads\temaproject\projects\sample_project\tests\test_sample_project.py"
TR = r"C:\Users\user\Downloads\temaproject\projects\sample_project\tests\test_tg_recent.py"

replacements_tc = [
    # Default card button is now ai_setup, not ai_toggle
    ('self.assertEqual(inline_callbacks(cards[0].reply_markup), ["ai_toggle"])',
     'self.assertEqual(inline_callbacks(cards[0].reply_markup), ["ai_setup"])'),
    ('self.assertEqual(inline_callbacks(card.reply_markup), ["ai_toggle"])',
     'self.assertEqual(inline_callbacks(card.reply_markup), ["ai_setup"])'),
    # Guest panel no longer has "💡 Предложить идея"; 7 buttons total
    ('"💡 Предложить идею"):\n            self.assertIn(label, labels)\n        self.assertEqual(len(labels), 8)',
     '"💡 Предложить идея"):\n            self.assertIn(label, labels)\n        self.assertEqual(len(labels), 7)'),
    # Guest panel bottom row is now single "ℹ️ О проекте" — remove server from expectations where it asserts presence
    ('self.assertIn("ℹ️ О проекте, 🖥 Сервер", self._carrier_labels())',
     'self.assertIn("ℹ️ О проекте", self._carrier_labels())'),
]

replacements_tr = [
    # Guest preview restores owner panel which now shows only "ℹ️ О проекте" for non-owner? Owner panel unchanged though
    # Owner still gets ["ℹ️ О проекте", "🖥 Сервер"] so keep as-is; guest preview restores owner panel.
    # Nothing to change here unless owner panel expected bottom row single button.
]

changed = False
for path, repls in ((TC, replacements_tc), (TR, replacements_tr)):
    with io.open(path, "r", encoding="utf-8") as f:
        content = f.read()
    for old, new in repls:
        if old in content:
            content = content.replace(old, new)
            changed = True
            print(f"REPLACED OK in {path.split('\\')[-1]}")
        else:
            print(f"NOT FOUND in {path.split('\\')[-1]}: {old[:80]}")
    if changed:
        with io.open(path, "w", encoding="utf-8") as f:
            f.write(content)
print("done")
