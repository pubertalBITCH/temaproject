# -*- coding: utf-8 -*-
"""One-shot helper to fix AI-related test assertions in test_sample_project.py."""
import io

PATH = r"C:\Users\user\Downloads\temaproject\projects\sample_project\tests\test_sample_project.py"

with io.open(PATH, "r", encoding="utf-8") as f:
    content = f.read()

replacements = [
    # --- AiOnboardingTestCase: card no longer shows ai_toggle but setup button ---
    (
        '''    def test_card_offers_ai_button_and_instruction_has_two_actions(self):
        with mock.patch.object(tg_bot.threading, "Timer"):
            self.cb.on_start(FakeMessage(9, "/start"))
            card = next(m for m in self.bot.sent if m.text == config.ABOUT_TEXT)
            self.assertEqual(inline_callbacks(card.reply_markup), ["ai_toggle"])
            self.assertIn(config.AI_ENABLE_LABEL, keyboard_labels(card.reply_markup))
            self.assertNotIn(config.AI_ENABLE_LABEL, keyboards.KEYBOARD_ACTIONS)
            self.assertTrue(callable(self.cb.on_ai_toggle_callback))
            self.cb.on_callback(FakeCall("ai_toggle", card))''',
        '''    def test_card_offers_ai_button_and_instruction_has_two_actions(self):
        with mock.patch.object(tg_bot.threading, "Timer"):
            self.cb.on_start(FakeMessage(9, "/start"))
            card = next(m for m in self.bot.sent if m.text == config.ABOUT_TEXT)
            self.assertEqual(inline_callbacks(card.reply_markup), ["ai_setup"])
            self.assertIn(config.AI_SETUP_LABEL, keyboard_labels(card.reply_markup))
            self.assertNotIn(config.AI_ENABLE_LABEL, keyboards.KEYBOARD_ACTIONS)
            self.assertTrue(callable(self.cb.on_ai_toggle_callback))
            self.cb.on_callback(FakeCall("ai_setup", card))''',
    ),
]

changed = False
for old, new in replacements:
    if old in content:
        content = content.replace(old, new)
        changed = True
        print("REPLACED OK")
    else:
        print("NOT FOUND:", old[:80])

if changed:
    with io.open(PATH, "w", encoding="utf-8") as f:
        f.write(content)

print("done")
