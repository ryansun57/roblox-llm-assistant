import io,unittest,zipfile
from evaluate_teacher import cases
from start_evaluation import deployment

class Tests(unittest.TestCase):
    def test_validation_targets_and_known_regressions_are_explicitly_separate(self):
        rows=cases();self.assertEqual(len(rows),30)
        self.assertEqual(sum(r['id'].startswith('val_') for r in rows),20)
        self.assertEqual(len({r['group'] for r in rows if r['id'].startswith('val_')}),10)
        self.assertEqual(sum(r['id'].startswith('reg_') for r in rows),10)
        for r in rows:
            self.assertNotEqual(r['messages'][-1]['role'],'assistant')
            self.assertIn('scope',r)
    def test_deployment_does_not_write_training_or_serving_directory(self):
        blob,script=deployment()
        self.assertIn('director-v2-evaluation-v1',script)
        self.assertNotIn('kill',script);self.assertNotIn("'--train'",script)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            self.assertNotIn('teacher-v1/data/train.jsonl',z.namelist())
            self.assertNotIn('chat_server.py',z.namelist())
            self.assertNotIn('lora_adapter',z.namelist())

if __name__=='__main__':unittest.main(verbosity=2)
