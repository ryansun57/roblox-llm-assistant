import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from train import load_splits
from experiment_support import evaluation_messages, verify_split_manifest

class ExperimentTests(unittest.TestCase):
    def test_expected_counts(self):
        self.assertEqual({k:len(v) for k,v in load_splits(ROOT/'data').items()},{'train':39,'val':4,'eval':20})
    def test_source_groups_never_cross_splits(self):
        m=json.loads((ROOT/'data/split_manifest.json').read_text(encoding='utf-8'))
        seen={}
        for row in m['records']:
            self.assertIn(seen.setdefault(row['source_group_id'],row['split']),[row['split']])
    def test_seven_held_examples_not_trained(self):
        m=json.loads((ROOT/'data/split_manifest.json').read_text(encoding='utf-8'))
        used={r['id'] for r in m['records']}
        held=json.loads((ROOT/'data/excluded.json').read_text(encoding='utf-8'))
        self.assertEqual(len(held),7)
        self.assertTrue(all(r['id'] not in used for r in held))
    def test_question_is_not_removed(self):
        for row in load_splits(ROOT/'data')['eval']:
            messages=evaluation_messages(row)
            self.assertEqual(messages[-1]['role'],'user')
            self.assertEqual(len(messages),2)
    def test_rubric_not_in_model_messages(self):
        raw=[json.loads(l) for l in (ROOT/'data/eval.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertTrue(all('rubric' in r for r in raw))
        self.assertTrue(all(len(r['messages'])==1 and r['messages'][0]['role']=='user' for r in raw))
    def test_reference_answer_removed_for_legacy_records(self):
        row={'messages':[{'role':'system','content':'s'},{'role':'user','content':'q'},{'role':'assistant','content':'a'}]}
        self.assertEqual(evaluation_messages(row)[-1]['content'],'q')
        self.assertEqual(len(row['messages']),3)
    def test_changed_split_rejected(self):
        splits=load_splits(ROOT/'data')
        with tempfile.TemporaryDirectory(prefix='experiment-test-',dir=ROOT) as d:
            dest=Path(d)
            for name in ['train.jsonl','val.jsonl','eval.jsonl','split_manifest.json']:
                shutil.copyfile(ROOT/'data'/name,dest/name)
            with (dest/'eval.jsonl').open('a',encoding='utf-8') as f: f.write('\n')
            with self.assertRaisesRegex(ValueError,'Split bytes changed'):
                verify_split_manifest(dest,splits)

if __name__=='__main__': unittest.main()
