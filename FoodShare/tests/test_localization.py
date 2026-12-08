"""Tests for complete separate translations and the offline guide."""
import ast
import re
import unittest
from pathlib import Path

from languages import en, kk, ru
from localization import LANGS, get_faq, tr, translate_error


ROOT = Path(__file__).resolve().parents[1]


class LocalizationTests(unittest.TestCase):
    def test_each_language_has_same_nonempty_keys(self):
        for module in (kk, ru, en):
            self.assertEqual(set(module.TEXT), set(kk.TEXT))
            self.assertEqual(set(module.ERRORS), set(kk.ERRORS))
            self.assertTrue(all(isinstance(value, str) and value.strip()
                                for value in module.TEXT.values()))
            self.assertTrue(all(isinstance(value, str) and value.strip()
                                for value in module.ERRORS.values()))

    def test_all_language_format_placeholders_match(self):
        for key in kk.TEXT:
            expected = set(re.findall(r'\{([a-z_]+)\}', kk.TEXT[key]))
            for module in (ru, en):
                self.assertEqual(expected, set(re.findall(r'\{([a-z_]+)\}', module.TEXT[key])), key)

    def test_offline_faq_has_twelve_complete_translations(self):
        for language in LANGS:
            items = get_faq(language)
            self.assertGreaterEqual(len(items), 12)
            self.assertTrue(all(item['question'].strip() and item['answer'].strip() for item in items))
            items[0]['answer'] = 'mutated'
            self.assertNotEqual(get_faq(language)[0]['answer'], 'mutated')

    def test_translation_router_and_private_error_fallback(self):
        self.assertEqual(tr('home', 'ru'), 'Главная')
        self.assertEqual(tr('home', 'invalid'), tr('home', 'kk'))
        self.assertEqual(translate_error('Only 2 servings remain.', 'ru'), 'Осталось только 2 порц.')
        self.assertEqual(translate_error('internal password/token SQL detail', 'ru'), tr('generic_error', 'ru'))

    def test_ui_literal_translation_keys_exist(self):
        missing = []
        candidates = [ROOT / 'app.py', *sorted((ROOT / 'ui').rglob('*.py'))]
        for filename in candidates:
            tree = ast.parse(filename.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr == 't' and node.args
                        and isinstance(node.args[0], ast.Constant)
                        and isinstance(node.args[0].value, str)):
                    key = node.args[0].value
                    if key not in kk.TEXT:
                        missing.append(f'{filename.name}: {key}')
        self.assertEqual(missing, [])

    def test_backend_validation_errors_have_translations(self):
        missing = []
        for filename in sorted((ROOT / 'storage').rglob('*.py')):
            tree = ast.parse(filename.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id == 'FoodShareError' and node.args
                        and isinstance(node.args[0], ast.Constant)
                        and isinstance(node.args[0].value, str)):
                    message = node.args[0].value
                    if message not in kk.ERRORS:
                        missing.append(f'{filename.name}: {message}')
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
