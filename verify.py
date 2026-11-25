"""CPU-only contract checks. Does not start training or call a live model."""
from pathlib import Path
import shutil,subprocess,sys

ROOT=Path(__file__).resolve().parent
def run(args,folder):
    print('CHECK:',folder,' '.join(args),flush=True)
    subprocess.run(args,cwd=ROOT/folder,check=True)

def main():
    if not shutil.which('node'):raise SystemExit('Node.js is required for the JavaScript checks.')
    run([sys.executable,'-m','unittest','test_director','test_rule_integration','test_ui_contract','test_response_text'],'roblox-build-guide')
    for name in ('test_guide.cjs','test_chat.cjs','test_response_text.cjs'):run(['node',name],'roblox-build-guide')
    run([sys.executable,'-m','unittest','discover','-s','.','-p','test_*.py'],'egg-rule-lora-v1')
    print('All CPU checks passed. This is not model semantic accuracy or Studio execution evidence.')
if __name__=='__main__':main()
