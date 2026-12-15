import unittest
from response_text import answer_text
class Tests(unittest.TestCase):
 def test_plain_answer_and_luau_preserved(self):
  for s in ('펫을 모으고 강화하는 구조를 제안합니다.','```luau\nlocal t = {owned = true}\nprint(t.owned)\n```'):
   self.assertEqual(answer_text(s),s)
 def test_extract_answer_envelopes(self):
  for s in ('{"answer":"실제 답변"}','```json\n{"content":"실제 답변"}\n```','{"message":{"role":"assistant","content":"실제 답변"}}','{"choices":[{"message":{"content":"실제 답변"}}]}'):
   self.assertEqual(answer_text(s),'실제 답변')
 def test_reference_echo_is_not_an_answer(self):
  for s in ('[]\n[참고 자료 JSON]\n{"reference_type":"펫"}\n[지금 답할 질문]','{"observed_facts":[]}','[이전 대화 맥락: 자료]'):
   with self.assertRaises(ValueError):answer_text(s)
if __name__=='__main__':unittest.main()
