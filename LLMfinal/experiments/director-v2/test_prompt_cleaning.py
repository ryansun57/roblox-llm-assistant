import io,json,sys,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'roblox-build-guide'))
from prompt_cleaning import FIXED_OVERVIEW,decode_teacher_input,relevant_documents
from start_prompt_ablation import deployment

class Tests(unittest.TestCase):
    def test_remove_only_changes_exactly_one_system_fragment(self):
        rows=json.loads((ROOT/'prompt-v2/inputs.json').read_text(encoding='utf-8'))['cases']
        controls=0
        for r in rows:
            old=r['variants']['legacy'];new=r['variants']['remove_only']
            self.assertEqual(old[1:],new[1:])
            self.assertNotIn(FIXED_OVERVIEW,new[0]['content'])
            if FIXED_OVERVIEW not in old[0]['content']:
                self.assertEqual(old,new);controls+=1
        self.assertEqual(controls,3)  # Two regression prompts and one critique-routed prompt lack the overview fragment.
    def test_compact_inputs_do_not_include_review_targets_or_fixed_format(self):
        for r in json.loads((ROOT/'prompt-v2/inputs.json').read_text(encoding='utf-8'))['cases']:
            compact=r['variants']['compact']
            self.assertNotIn(FIXED_OVERVIEW,str(compact))
            self.assertEqual(compact[-1]['role'],'user')
            self.assertNotIn('reference_answer_for_review_only',str(compact))
            if r['id']=='val_scope_noinventedcode_t1':self.assertNotIn('API',compact[-1]['content'])
    def test_corrected_targets_and_splits_are_unchanged(self):
        for split in ('train','val'):
            read=lambda name:[json.loads(line) for line in (ROOT/name/'data'/(split+'.jsonl')).read_text(encoding='utf-8').splitlines()]
            old,new=read('teacher-v1'),read('teacher-v2')
            self.assertEqual([r['id'] for r in old],[r['id'] for r in new])
            for a,b in zip(old,new):
                self.assertEqual(a['messages'][-1],b['messages'][-1])
                self.assertEqual(a['scenario_group'],b['scenario_group'])
                self.assertNotIn(FIXED_OVERVIEW,b['messages'][0]['content'])
    def test_new_experiment_is_separate_and_does_not_train(self):
        blob,script=deployment();self.assertIn('director-v2-prompt-ablation-v1',script)
        self.assertNotIn("'--train'",script);self.assertNotIn('kill',script)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:self.assertIn('prompt-v2/inputs.json',z.namelist())

if __name__=='__main__':unittest.main(verbosity=2)
