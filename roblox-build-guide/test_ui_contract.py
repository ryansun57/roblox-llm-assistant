"""Check the simplified UI contract after removing whole views and handlers."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parent
class Ids(HTMLParser):
    def __init__(self):super().__init__();self.ids=[]
    def handle_starttag(self,tag,attrs):
        value=dict(attrs).get('id')
        if value:self.ids.append(value)

class Tests(unittest.TestCase):
    def test_all_literal_handlers_have_elements_and_no_duplicate_ids(self):
        parser=Ids();parser.feed((ROOT/'template.html').read_text(encoding='utf-8'))
        self.assertEqual(len(parser.ids),len(set(parser.ids)))
        for file in ('app-v06.js','conversation-ui.js'):
            for value in re.findall(r"\$\('([^']+)'\)",(ROOT/file).read_text(encoding='utf-8')):self.assertIn(value,parser.ids,file+': '+value)
    def test_removed_views_and_only_three_navigation_buttons(self):
        text=(ROOT/'template.html').read_text(encoding='utf-8')
        self.assertEqual(set(re.findall(r'id="nav-([a-z]+)"',text)),{'home','chat','sources'})
        for value in ('idea-view','progress-view','help-view','settings-dialog','stage-notes','mark-complete'):self.assertNotIn('id="'+value+'"',text)
        self.assertIn('>대화하기</button>',text)
    def test_built_page_uses_new_scripts_and_embeds_knowledge(self):
        text=(ROOT/'index.html').read_text(encoding='utf-8')
        self.assertNotIn('/*__',text);self.assertIn('/api/chat/respond',text);self.assertNotIn('/api/idea/analyze',text)
        self.assertIn('design_hypotheses', (ROOT/'director_chat.py').read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main(verbosity=2)
