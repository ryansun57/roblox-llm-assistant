import json,unittest
from comparison_common import ROOT,load,messages,input_hash,checks

class Tests(unittest.TestCase):
    def test_development_cases_are_separate_and_rubrics_are_not_model_input(self):
        cases,docs=load();self.assertEqual(len(cases),30)
        for c in cases:
            copy={**c,'rubric':['HIDDEN_SCORING_SENTINEL']};self.assertNotIn('HIDDEN_SCORING_SENTINEL',str(messages(copy,docs)))
            self.assertEqual(c['split'],'development_only_not_final_eval')
    def test_same_question_with_different_sources_or_budget_has_distinct_audit_hash(self):
        cases,docs=load();ms=messages(cases[0],docs)
        self.assertNotEqual(input_hash(ms,768),input_hash(ms,512))
        changed=[{**ms[0],'content':ms[0]['content']+'changed'},*ms[1:]]
        self.assertNotEqual(input_hash(ms,768),input_hash(changed,768))
    def test_snapshot_not_relabelled_as_live_or_original_game_rule(self):
        _,docs=load();self.assertEqual(docs['S01']['kind'],'observed_snapshot')
        self.assertIn('미측정',docs['S06']['text']);self.assertIn('원작 내부',docs['S02']['text'])
    def test_checks_do_not_claim_semantic_success_or_studio_execution(self):
        r=checks('같은 설명이 반복되어 사용자 질문과 관련이 없습니다.\n'*3,'stop')
        self.assertTrue(r['repetition_detected']);self.assertEqual(r['semantic_correctness'],'not_automatically_scored')
        self.assertEqual(r['studio_execution'],'not_performed')
    def test_missing_source_or_final_eval_is_rejected_by_contract(self):
        cases,docs=load()
        with self.assertRaises(KeyError):messages({**cases[0],'source_ids':['NOT_A_SOURCE']},docs)
        self.assertFalse((ROOT/'data/frozen_eval.json').exists())

if __name__=='__main__':unittest.main()
