import unittest
from auto_run import reweight,select_best,adoption_ok
from review_round import score
from interpreter import ROOT
import json

class Tests(unittest.TestCase):
    def test_only_reviewed_training_cases_can_be_upweighted(self):
        rows=[{'id':'train1'},{'id':'train2'}]
        self.assertEqual([r['id'] for r in reweight(rows,{'train2'})],['train1','train2','train2','train2'])
        with self.assertRaises(ValueError):reweight(rows,{'eval_01'})
    def test_regressing_later_round_does_not_replace_best(self):
        a={'round':1,'finetuned':{'correct':17,'valid':18}}
        b={'round':2,'finetuned':{'correct':13,'valid':18}}
        self.assertEqual(select_best([a,b]),a)
    def test_improvement_alone_is_not_enough_for_adoption(self):
        base={'correct':0,'count':20,'valid':20};ft={'correct':1,'count':20,'valid':20}
        val={'base':{'correct':0,'count':18},'finetuned':{'correct':17,'count':18}}
        self.assertFalse(adoption_ok({'base':base,'finetuned':ft},val))
        ft['correct']=19
        self.assertTrue(adoption_ok({'base':base,'finetuned':ft},val))
        ft['valid']=19
        self.assertFalse(adoption_ok({'base':base,'finetuned':ft},val))
    def test_scoring_requires_every_frozen_case_and_does_not_auto_adopt(self):
        cases=json.loads((ROOT/'data/frozen_eval.json').read_text(encoding='utf-8'))['cases']
        predictions=[{'id':c['id'],'raw_output':json.dumps(c['expected'])} for c in cases]
        result=score(predictions)
        self.assertEqual(result['correct_intent'],20)
        self.assertFalse(result['adopt_adapter'])
        with self.assertRaises(ValueError):score(predictions[:-1])

if __name__=='__main__':unittest.main()
