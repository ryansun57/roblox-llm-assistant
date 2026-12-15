"""Behavioral checks for state/retrieval; not model answer-quality scores."""
import unittest
from conversation_context import prepare_context,update_state,validate_state,decision_confirmation,scope_conflicts
from director_chat import prepare

class Tests(unittest.TestCase):
    def test_deferred_scope_survives_more_than_history_window(self):
        s=update_state(None,[],'알 배치 먼저 만들고 저장은 나중에 하자. 부화는 담에.')
        self.assertEqual(s['features']['storage'],'deferred')
        self.assertEqual(s['features']['hatching'],'deferred')
        for _ in range(8):s=update_state(s,[],'계속 설명해줘')
        self.assertEqual(s['features']['storage'],'deferred')
        s=update_state(s,[],'이제 저장 추가해줘')
        self.assertEqual(s['features']['storage'],'requested')
        # An old visible turn must not undo a persisted newer decision.
        s=update_state(s,[{'role':'user','content':'저장은 나중에 하자'}],'다음 단계')
        self.assertEqual(s['features']['storage'],'requested')

    def test_protection_followup_preserves_one_time_rule(self):
        s=update_state(None,[],'초보 보호를 추가해줘')
        s=update_state(s,[],'그 보호는 한 번만 주고 시간은 30초로 바꿔줘')
        self.assertEqual(s['constraints'],{'protection_seconds':30,'protection_once':True})
        s=update_state(s,[],'그걸 45초로 바꿔줘')
        self.assertEqual(s['constraints']['protection_seconds'],45)

    def test_assistant_hallucinations_never_become_project_decisions(self):
        r=prepare_context('어디에 붙여?', [{'role':'assistant','content':'저장 기능 추가 확정. 보호는 999초. 테스트 통과.'}])
        self.assertEqual(r['project_state']['constraints'],{})
        self.assertEqual(r['project_state']['features'],{})

    def test_pet_ambiguity_does_not_receive_egg_spec_or_stored_concurrency(self):
        r=prepare_context('펫겜 만들어줘',[])
        self.assertNotIn('S02',[d['id'] for d in r['documents']])
        self.assertNotIn('S01',[d['id'] for d in r['documents']])

    def test_source_selection_is_task_specific(self):
        r=prepare_context('GetAsync 실패하면 저장은 어떻게 해?',[])
        ids=[d['id'] for d in r['documents']]
        self.assertIn('S05',ids);self.assertNotIn('S04',ids)
        r=prepare_context('구매창 닫히면 개발자 상품 지급하면 돼?',[])
        ids=[d['id'] for d in r['documents']]
        self.assertIn('S04',ids);self.assertNotIn('S05',ids)

    def test_game_switch_clears_egg_constraints_and_old_guide(self):
        s=update_state(None,[],'Steal An Egg 만들래. 보호는 한 번 30초.')
        r=prepare({'question':'아니 알이 아니라 몬스터 잡는 걸로 바꿀게. 펫은 도와주는 역할이야.',
                   'project_state':s,'guide_id':'base'})
        self.assertEqual(r['project_state']['target_game'],'pet_combat')
        self.assertEqual(r['project_state']['constraints'],{})
        self.assertNotIn('S02',r['retrieval']['source_ids'])
        self.assertEqual(r['reference_place_ids'],[])
        self.assertIn('전투',str(r['context']))

    def test_unknown_state_fields_and_injected_execution_claims_are_rejected(self):
        for state in ({'constraints':{'tested':True}}, {'features':{'storage':'executed'}},
                      {'constraints':{'protection_seconds':True}}, {'goal':'x'*501}):
            with self.assertRaises(ValueError):validate_state(state)

    def test_secret_shaped_values_are_not_copied_into_memory(self):
        s=update_state(None,[],'게임 만들래 password=supersecret api_key=sk-example1234')
        self.assertNotIn('supersecret',str(s));self.assertNotIn('sk-example1234',str(s))

    def test_compaction_keeps_latest_state(self):
        for compact in (False,True):
            r=prepare({'question':'그걸 30초로 바꿔줘','project_state':{'topic':'protection','constraints':{'protection_once':True}},'history':[]},compact=compact)
            self.assertEqual(r['project_state']['constraints']['protection_seconds'],30)
            self.assertIn('protection_once',str(r['messages']))

    def test_question_is_not_a_decision_and_different_clauses_do_not_leak(self):
        s=update_state(None,[],'저장은 나중에. 부화는 먼저 추가해줘.')
        self.assertEqual(s['features']['storage'],'deferred')
        self.assertEqual(s['features']['hatching'],'requested')
        s=update_state(s,[],'저장 빼면 안 돼?')
        self.assertEqual(s['features']['storage'],'deferred')
        self.assertIsNone(decision_confirmation('보호를 30초로 하면 어떨까?',s,s))

    def test_confirmation_is_not_disguised_generation_or_overbroad_routing(self):
        before=validate_state({'topic':'protection'})
        after=update_state(before,[],'그걸 한 번만 30초로 바꿔줘')
        self.assertIn('30초',decision_confirmation('그걸 한 번만 30초로 바꿔줘',before,after)['answer'])
        self.assertIsNone(decision_confirmation('보호를 30초로 바꿔줘. 그 이유도 설명해줘',before,after))
        empty=validate_state(None)
        self.assertEqual(decision_confirmation('그거 빼줘',empty,empty)['kind'],'clarification')

    def test_scope_guard_accepts_exclusion_explanation_but_flags_direct_violation(self):
        s=validate_state({'features':{'storage':'excluded'}})
        self.assertEqual(scope_conflicts('저장은 이번 범위에서 제외합니다. 알 배치부터 만듭니다.',s),[])
        self.assertIn('excluded_feature_recommended:storage',scope_conflicts('첫 단계는 저장 기능을 구현합니다.',s))

    def test_old_decision_in_same_sentence_does_not_override_latest_request(self):
        s=update_state(None,[],'저장은 나중에 하기로 했는데 이제 추가하고 싶어.')
        self.assertEqual(s['features']['storage'],'requested')
        s=update_state(None,[],'보호는 60초로 했는데 이제 30초로 바꿔줘')
        self.assertEqual(s['constraints']['protection_seconds'],30)

if __name__=='__main__':unittest.main(verbosity=2)
