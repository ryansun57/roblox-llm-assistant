"""Check split integrity, real tokenizer label masks, and deployment boundaries."""
import json,sys,unittest,zipfile,io
from pathlib import Path
from audit_teacher import encode
from prepare_pilot_server import package
from train_teacher import checked_data
ROOT=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        cls.tok=AutoTokenizer.from_pretrained(str(ROOT/'teacher-v1/tokenizer'),local_files_only=True,trust_remote_code=False)
        cls.rows=checked_data()
    def test_scenario_groups_and_prompts_stay_in_one_split(self):
        self.assertEqual({k:len(v) for k,v in self.rows.items()},{'train':80,'val':20})
        groups={s:{r['scenario_group'] for r in rows} for s,rows in self.rows.items()}
        self.assertFalse(groups['train'] & groups['val'])
        for rows in self.rows.values():
            for group in {r['scenario_group'] for r in rows}:
                self.assertEqual({r['turn'] for r in rows if r['scenario_group']==group},{1,2})
    def test_only_final_target_is_supervised_and_complete(self):
        for rows in self.rows.values():
            for row in rows:
                sample=encode(row['messages'],self.tok)
                labels=sample['labels'];start=next(i for i,v in enumerate(labels) if v!=-100)
                self.assertTrue(all(v==-100 for v in labels[:start]))
                self.assertEqual(labels[start:],sample['input_ids'][start:])
                self.assertEqual(self.tok.decode(labels[start:],skip_special_tokens=True).strip(),row['answer'].strip())
                self.assertLessEqual(len(labels),2048)
    def test_excess_length_is_refused_not_silently_truncated(self):
        with self.assertRaises(ValueError):encode(self.rows['train'][0]['messages'],self.tok,limit=10)
    def test_return_dictionary_default_change_cannot_break_label_boundaries(self):
        real=self.tok
        class ChangedDefault:
            def apply_chat_template(self,*args,**kwargs):
                kwargs.setdefault('return_dict',True)
                return real.apply_chat_template(*args,**kwargs)
        sample=encode(self.rows['train'][0]['messages'],ChangedDefault())
        self.assertTrue(any(v!=-100 for v in sample['labels']))
    def test_upload_is_finite_and_preparation_does_not_start_training(self):
        blob,script=package()
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            self.assertTrue(all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist()))
            self.assertFalse(any(n.endswith(('.safetensors','.gguf')) for n in z.namelist()))
        self.assertNotIn("'--train'",script)
        self.assertNotIn('kill',script)
        self.assertIn("'--clone'",script)
        self.assertIn('Existing experiment differs',script)

if __name__=='__main__':unittest.main(verbosity=2)
