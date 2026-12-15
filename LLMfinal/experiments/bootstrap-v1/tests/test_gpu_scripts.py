"""CPU-only logic checks; these do not claim to test CUDA training or export."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from train import choose_model, MODEL_3B, MODEL_7B, encode_record, load_splits
from evaluate import metrics
from prompts import REQUIRED_SECTIONS, SYSTEM_PROMPT


class TemplateTokenizer:
    """Character tokenizer used only to inspect loss masking boundaries."""
    def apply_chat_template(self, messages, tokenize, add_generation_prompt, return_dict=True):
        text = ''.join(f'<{m["role"]}>\n{m["content"]}</end>\n' for m in messages)
        if add_generation_prompt:
            text += '<assistant>\n'
        ids = list(map(ord, text))
        return {'input_ids': ids} if return_dict else ids


def answer():
    return '\n'.join(s + '\n본문' for s in REQUIRED_SECTIONS) + '\n```luau\nprint("안녕")\n```'


class PipelineTests(unittest.TestCase):
    def test_vram_selection(self):
        for gib in (8, 10, 12, 14, 15):
            self.assertEqual(choose_model(gib * 1024**3), MODEL_3B)
        for gib in (16, 24, 40, 80):
            self.assertEqual(choose_model(gib * 1024**3), MODEL_7B)
        self.assertEqual(choose_model(int(15.9 * 1024**3)), MODEL_7B)
        with self.assertRaises(ValueError):
            choose_model(6 * 1024**3)

    def test_assistant_only_multiturn_labels(self):
        record = {'messages': [
            {'role': 'system', 'content': '한국어로 답변'},
            {'role': 'user', 'content': '질문1'},
            {'role': 'assistant', 'content': '답변1'},
            {'role': 'user', 'content': '질문2'},
            {'role': 'assistant', 'content': '답변2'}]}
        encoded = encode_record(record, TemplateTokenizer(), 1024)
        supervised = ''.join(chr(x) for x in encoded['labels'] if x != -100)
        self.assertEqual(supervised, '답변1</end>\n답변2</end>\n')
        self.assertEqual(len(encoded['labels']), len(encoded['input_ids']))
        with self.assertRaises(ValueError):
            encode_record(record, TemplateTokenizer(), 5)

    def test_metrics(self):
        self.assertEqual(metrics(answer()), {'sections_ok': True, 'luau_block': True})
        self.assertFalse(metrics(answer().replace(REQUIRED_SECTIONS[0], '누락'))['sections_ok'])
        self.assertFalse(metrics(answer() + '\n' + REQUIRED_SECTIONS[0])['sections_ok'])
        self.assertFalse(metrics('```luau\n' + answer().split('```')[0] + '\n```')['sections_ok'])
        self.assertFalse(metrics('```python\nprint(1)\n```')['luau_block'])
        self.assertFalse(metrics('```lua\n  \n```')['luau_block'])
        code_only_last = '\n'.join(s + '\n본문' for s in REQUIRED_SECTIONS[:3])
        code_only_last += '\n' + REQUIRED_SECTIONS[3] + '\n```lua\nprint(1)\n```'
        self.assertTrue(metrics(code_only_last)['sections_ok'])

    def test_holdout_question_leakage(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'outputs', prefix='gpu_test_') as directory:
            base = Path(directory)
            self.assertTrue(base.resolve().is_relative_to((ROOT / 'outputs').resolve()))
            def save(name, questions):
                rows = [{'instruction': q, 'output': answer()} for q in questions]
                (base / f'{name}.jsonl').write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
            save('train', ['학습 질문'])
            save('val', ['검증 질문'])
            save('eval', [f'평가 질문 {i}' for i in range(20)])
            self.assertEqual(len(load_splits(base)['eval']), 20)
            save('train', ['평가  질문 0'])
            with self.assertRaisesRegex(ValueError, 'leakage'):
                load_splits(base)
            save('train', ['학습 질문'])
            save('eval', ['평가 질문'] * 20)
            with self.assertRaisesRegex(ValueError, 'unique'):
                load_splits(base)


if __name__ == '__main__':
    unittest.main()
