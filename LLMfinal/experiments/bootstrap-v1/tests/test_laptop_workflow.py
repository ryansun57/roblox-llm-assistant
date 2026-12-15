"""Meaningful offline checks for transfer integrity, process failures and generated data."""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import local_chat
import package_project as package
import server_tools
from train import load_splits, prompt_key
from evaluate import metrics


class LaptopWorkflowTests(unittest.TestCase):
    def test_current_draft_splits(self):
        splits = load_splits(ROOT / 'data/processed')
        count = len(json.loads((ROOT/'data/curated/scenarios.json').read_text(encoding='utf-8')))
        self.assertEqual(sum(map(len, splits.values())), count)
        self.assertEqual(len(splits['eval']), 20)
        self.assertTrue(all(metrics(r['messages'][-1]['content']) == {'sections_ok': True, 'luau_block': True}
                            for rows in splits.values() for r in rows))
        self.assertEqual(len({prompt_key(r) for rows in splits.values() for r in rows}), count)

    def test_transfer_manifest_detects_tampering(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'outputs', prefix='transfer_test_') as directory:
            path = Path(directory) / 'school.zip'
            self.assertTrue(path.resolve().is_relative_to((ROOT / 'outputs').resolve()))
            manifest = package.build(path)
            names = {f['path'] for f in manifest['files']}
            self.assertIn('data/processed/train.jsonl', names)
            self.assertFalse(any('.tools' in n or '__pycache__' in n or '.venv' in n for n in names))
            self.assertEqual(package.verify(path)['mode'], 'school')
            with zipfile.ZipFile(path, 'a') as handle:
                handle.writestr('unlisted.txt', 'unexpected content')
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                package.verify(path)

    def test_untrained_return_package_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'outputs', prefix='return_test_') as directory:
            path = Path(directory) / 'return.zip'
            with self.assertRaisesRegex(ValueError, 'Missing trained artifact'):
                package.build(path, mode='return', run_dir=Path(directory))
            self.assertFalse(path.exists())

    def test_local_prompt_remains_one_argument(self):
        prompt = '한국어 질문; echo unsafe & $HOME'
        args = argparse.Namespace(llama_cli='llama-cli', model=ROOT/'outputs/model.gguf', ctx_size=4096,
                                  gpu_layers=0, system_prompt=ROOT/'config/local_system_prompt.txt', prompt=prompt)
        argv = local_chat.command(args)
        self.assertEqual(argv[-1], prompt)
        self.assertNotIn('--hf-repo', argv)
        self.assertIn('--system-prompt-file', argv)

    def test_failed_training_stops_pipeline_and_records_failure(self):
        class FailedProcess:
            stdout = io.StringIO('simulated training failure\n')
            def wait(self): return 7
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs', prefix='runner_test_') as directory:
            args = argparse.Namespace(output_dir=Path(directory), max_seq_length=2048,
                                      resume_checkpoint=None, pipeline=True)
            with patch.object(server_tools.subprocess, 'Popen', return_value=FailedProcess()) as start:
                self.assertEqual(server_tools.run_logged(args), 1)
            self.assertEqual(start.call_count, 1)
            status = json.loads((args.output_dir/'job_status.json').read_text(encoding='utf-8'))
            self.assertEqual(status['status'], 'failed')
            self.assertEqual(status['stages'], [{'name':'train','returncode':7}])


if __name__ == '__main__':
    unittest.main()
