import json,unittest
from pathlib import Path
from egg_decisions import bundle_unit_prices
from egg_research import POINTS,prepare_deep,parse_deep,render_deep
from type_analysis import prepare_analysis

class Tests(unittest.TestCase):
    def test_special_case_does_not_replace_ten_genre_profiles(self):
        deep=prepare_analysis({'analysis_type':'steal_egg_deep','analysis_task':'bm'})
        generic=prepare_analysis({'analysis_type':'base','analysis_task':'bm'})
        self.assertEqual(deep['reference_place_ids'],[107778070777162]);self.assertEqual(len(generic['reference_place_ids']),5)
        self.assertLessEqual(deep['max_tokens'],1536)
        self.assertTrue(any('game-passes/v1/universes/10563114921' in s['url'] for s in deep['sources']))
    def test_briefs_keep_evidence_and_proposals_separate(self):
        for task,points in POINTS.items():
            obj=parse_deep(json.dumps(points,ensure_ascii=False),task)
            result=render_deep(obj,task)
            self.assertIn('비공개',result);self.assertIn('확인하지',result);self.assertIn('제안',result)
            self.assertNotIn('"mechanism"',result)
        result=render_deep(POINTS['bm'],'bm');self.assertIn('X2 MONEY!',result);self.assertIn('실시간 가격이 아닙니다',result)
    def test_missing_fields_fake_retention_and_growth_confusion_rejected(self):
        with self.assertRaises(ValueError):parse_deep('{}','trend')
        obj={**POINTS['trend'],'mechanism':'실제 유지율을 조사해 보니 다음 날 유지율은 90%로 확인됐습니다.'}
        with self.assertRaises(ValueError):parse_deep(json.dumps(obj,ensure_ascii=False),'trend')
    def test_extended_records_do_not_become_hatch_odds_or_verified_shop_visibility(self):
        result=render_deep(POINTS['bm'],'bm')
        self.assertIn('130개',result);self.assertIn('상점 노출',result)
        self.assertIn('69.98',result);self.assertIn('구매 추천 아님',result)
        self.assertIn('가정 예',POINTS['critique']['economy_test'])
    def test_bundle_arithmetic_uses_observed_prices_and_refuses_missing_values(self):
        data=json.loads((Path(__file__).parent/'data/egg_research_extended.json').read_text(encoding='utf-8'))
        rows=bundle_unit_prices(data['products'])
        self.assertEqual([r['unit'] for r in rows],['99','83','79.9','69.98'])
        self.assertEqual(bundle_unit_prices([]),[])
        obj={**POINTS['bm'],'growth_pass':'알 성장 패스를 사면 캐릭터 이동 속도가 2배 증가하고 더 빠르게 달릴 수 있습니다.'}
        with self.assertRaises(ValueError):parse_deep(json.dumps(obj,ensure_ascii=False),'bm')
    def test_exact_complete_heading_format_is_supported_but_missing_sections_fail(self):
        names=['해석 가설','Onboarding','Waiting Trade','Speed Trade','Social Hypothesis','Measurement','Recommendation']
        text='\n\n'.join('**'+name+':**\n'+value for name,value in zip(names,POINTS['trend'].values()))
        self.assertEqual(set(parse_deep(text,'trend')),set(POINTS['trend']))
        with self.assertRaises(ValueError):parse_deep(text.split('**Recommendation')[0],'trend')
    def test_known_model_key_aliases_are_normalized_without_fabricating_sections(self):
        obj=dict(POINTS['trend']);obj['waiting_trade']=obj.pop('waiting_tradeoff');obj['speed_trade']=obj.pop('speed_tradeoff')
        self.assertEqual(set(parse_deep(json.dumps(obj,ensure_ascii=False),'trend')),set(POINTS['trend']))
        obj['speed_tradeoff']='두 가지 모순되는 속도 설명을 동시에 제공하는 잘못된 원문입니다.'
        with self.assertRaises(ValueError):parse_deep(json.dumps(obj,ensure_ascii=False),'trend')

if __name__=='__main__':unittest.main()
