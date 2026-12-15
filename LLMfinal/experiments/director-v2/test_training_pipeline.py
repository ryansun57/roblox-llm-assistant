import io,json,unittest,zipfile
from run_training_pipeline import smoke_gate
from start_training_pipeline import deployment

class Tests(unittest.TestCase):
    def fixture(self):return {'status':'smoke_complete','peak_reserved_mib':5000},[{'loss':1.1,'grad_norm':0.8},{'loss':1.0,'grad_norm':0.7}],{'answer':'안녕하세요.'}
    def test_smoke_gate_requires_two_real_updates_and_inference(self):
        args=self.fixture();self.assertEqual(len(smoke_gate(*args)['losses']),2)
        for history in ([],[{'loss':1.0,'grad_norm':0.5}],[{'loss':float('nan'),'grad_norm':0.5}]*2,[{'loss':1,'grad_norm':0}]*2):
            with self.assertRaises(ValueError):smoke_gate(args[0],history,args[2])
        with self.assertRaises(ValueError):smoke_gate(args[0],args[1],{'answer':''})
    def test_over_budget_or_failed_run_cannot_start_pilot(self):
        m,h,p=self.fixture()
        for bad in ({**m,'status':'failed'},{**m,'peak_reserved_mib':8192}):
            with self.assertRaises(ValueError):smoke_gate(bad,h,p)
    def test_deployment_keeps_old_experiment_and_serving_files_separate(self):
        blob,script=deployment();self.assertIn('director-v2-training-v2',script)
        self.assertNotIn('kill',script);self.assertNotIn('chat_server.py',script)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            self.assertEqual(len(z.namelist()),len(set(z.namelist())))
            self.assertIn('run_training_pipeline.py',z.namelist())

if __name__=='__main__':unittest.main(verbosity=2)
