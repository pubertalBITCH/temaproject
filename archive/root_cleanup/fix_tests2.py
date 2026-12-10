# -*- coding: utf-8 -*-
import io

PATH = r"C:\Users\user\Downloads\temaproject\projects\sample_project\tests\test_sample_project.py"

with io.open(PATH, "r", encoding="utf-8") as f:
    content = f.read()

replacements = [
    # --- test_card_inline_ai_button_opens_onboarding ---
    (
        '''    def test_card_inline_ai_button_opens_onboarding(self):
        """Inline-кнопка на Визитке реально вызывает онбординг через callback."""
        with mock.patch.object(tg_bot.threading, "Timer"):
            self.cb.on_start(FakeMessage(9, "/start"))
        card = [m for m in self.bot.sent if m.text == config.ABOUT_TEXT][-1]
        self.assertEqual(inline_callbacks(card.reply_markup), ["ai_toggle"])
        self.cb.on_callback(FakeCall("ai_toggle", card))''',
        '''    def test_card_inline_ai_button_opens_onboarding(self):
        """Inline-кнопка на Визитке реально вызывает онбординг через callback."""
        with mock.patch.object(tg_bot.threading, "Timer"):
            self.cb.on_start(FakeMessage(9, "/start"))
        card = [m for m in self.bot.sent if m.text == config.ABOUT_TEXT][-1]
        self.assertEqual(inline_callbacks(card.reply_markup), ["ai_setup"])
        self.cb.on_callback(FakeCall("ai_setup", card))''',
    ),
    # --- test_priority_ai_callback_opens_onboarding_even_on_stale_query ---
    (
        '''    def test_priority_ai_callback_opens_onboarding_even_on_stale_query(self):
        """Узкий хэндлер и просроченный query не должны съедать онбординг."""
        with mock.patch.object(tg_bot.threading, "Timer"):
            self.cb.on_start(FakeMessage(9, "/start"))
        card = [m for m in self.bot.sent if m.text == config.ABOUT_TEXT][-1]

        def stale_query(*args, **kwargs):
            raise RuntimeError("Bad Request: query is too old")

        with mock.patch.object(self.bot, "answer_callback_query", side_effect=stale_query):
            self.cb.on_ai_toggle_callback(FakeCall("ai_toggle", card))
        instruction = self.bot.sent[-1]
        self.assertIn("ai_onboard_ready", inline_callbacks(instruction.reply_markup))
        self.assertIn("ai_onboard_close", inline_callbacks(instruction.reply_markup))
        self.assertEqual(self.state()["ai_onboard_message_id"], instruction.message_id)
        self.assertNotIn(card.message_id, self.bot.deleted)''',
        '''    def test_priority_ai_callback_opens_onboarding_even_on_stale_query(self):
        """Узкий хэндлер и просроченный query не должны съедать онбординг."""
        with mock.patch.object(tg_bot.threading, "Timer"):
            self.cb.on_start(FakeMessage(9, "/start"))
        card = [m for m in self.bot.sent if m.text == config.ABOUT_TEXT][-1]

        def stale_query(*args, **kwargs):
            raise RuntimeError("Bad Request: query is too old")

        with mock.patch.object(self.bot, "answer_callback_query", side_effect=stale_query):
            self.cb.on_ai_toggle_callback(FakeCall("ai_setup", card))
        instruction = self.bot.sent[-1]
        self.assertIn("ai_onboard_ready", inline_callbacks(instruction.reply_markup))
        self.assertIn("ai_onboard_close", inline_callbacks(instruction.reply_markup))
        self.assertEqual(self.state()["ai_onboard_message_id"], instruction.message_id)
        self.assertNotIn(card.message_id, self.bot.deleted)''',
    ),
    # --- test_disable_callback_removes_key_and_restores_panel_label ---
    (
        '''        card = [m for m in self.bot.sent if m.text == config.ABOUT_TEXT][-1]
        self.assertIn(config.AI_ENABLE_LABEL, keyboard_labels(card.reply_markup))''',
        '''        card = [m for m in self.bot.sent if m.text == config.ABOUT_TEXT][-1]
        self.assertIn(config.AI_ACTIVE_LABEL, keyboard_labels(card.reply_markup))''',
    ),
    # --- test_start_attaches_reply_keyboard_to_pinned_card ---
    (
        '''        self.assertEqual(inline_callbacks(card.reply_markup), ["ai_toggle"])
        self.assertIn(config.AI_ENABLE_LABEL, keyboard_labels(card.reply_markup))''',
        '''        self.assertEqual(inline_callbacks(card.reply_markup), ["ai_setup"])
        self.assertIn(config.AI_SETUP_LABEL, keyboard_labels(card.reply_markup))''',
    ),
    # --- test_manually_deleted_card_is_restored_with_keyboard ---
    (
        '''        self.assertEqual(inline_callbacks(card.reply_markup), ["ai_toggle"])''',
        '''        self.assertEqual(inline_callbacks(card.reply_markup), ["ai_setup"])''',
    ),
]

changed = False
for old, new in replacements:
    if old in content:
        content = content.replace(old, new)
        changed = True
        print("REPLACED OK")
    else:
        print("NOT FOUND:", old[:100])

if changed:
    with io.open(PATH, "w", encoding="utf-8") as f:
        f.write(content)

print("done")