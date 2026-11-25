"""Verify downloaded results against the frozen local experiment; no GPU/network."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from train import load_splits, prompt_key
from prepare_data import fingerprint
from prompts import SYSTEM_PROMPT

def main():
    result = ROOT / 'server-results'
    read = lambda name: json.loads((result / name).read_text(encoding='utf-8'))
    manifest = read('training_manifest.json')
    generations = read('eval_generations.json')
    metrics = read('eval_metrics.json')
    splits = load_splits(ROOT / 'data')
    checks = {
        'split_content_hashes_match': all(sorted(fingerprint(r) for r in rows) == manifest['split_content_hashes'][name] for name, rows in splits.items()),
        'split_prompt_hashes_match': all(sorted(prompt_key(r) for r in rows) == manifest['split_prompt_hashes'][name] for name, rows in splits.items()),
        'system_prompt_matches': SYSTEM_PROMPT == manifest['system_prompt'],
        'evaluation_questions_match': sorted(prompt_key({'messages': g['messages']}) for g in generations) == sorted(prompt_key(r) for r in splits['eval']),
        'evaluation_count_matches': len(generations) == metrics['count'] == 20,
    }
    counts = {model: {key: sum(bool(g[model][key]) for g in generations) for key in ('sections_ok', 'luau_block', 'hit_token_limit')} for model in ('base', 'finetuned')}
    checks['reported_percentages_match_saved_flags'] = all(abs(counts[model][key] * 100 / len(generations) - metrics['summary'][model][key]) < 1e-9 for model in counts for key in counts[model])
    analysis = {'checks': checks, 'counts_out_of_20': counts, 'decision': 'hold_adapter', 'scope': 'Development evaluation; format flags do not establish code correctness. No human quality scores assigned.'}
    out = ROOT / 'analysis'
    out.mkdir(exist_ok=True)
    (out / 'verification.json').write_text(json.dumps(analysis, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if not all(checks.values()):
        raise ValueError(analysis)
    print(json.dumps(analysis, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
