"""Collect public Roblox metadata without credentials or third-party proxies.

Run: python src/collect_seed.py --limit 30
Network failures are recorded; fallback IDs are NOT a current popularity ranking.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
FALLBACK_IDS = (994732206, 2316994223, 383310974)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


class PublicAPI:
    def __init__(self, timeout=15, retries=2):
        self.timeout = timeout
        self.retries = retries
        self.requests = []

    def get(self, base, **params):
        url = base + ('?' + urllib.parse.urlencode(params) if params else '')
        for attempt in range(self.retries + 1):
            log = {'url': url, 'at': utc_now(), 'attempt': attempt + 1}
            try:
                request = urllib.request.Request(url, headers={
                    'User-Agent': 'RobloxResearchSeed/1.0', 'Accept': 'application/json'})
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    result = json.load(response)
                    log['status'] = response.status
                self.requests.append(log)
                return result
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                log['error'] = f'{type(exc).__name__}: {exc}'
                self.requests.append(log)
                retryable = isinstance(exc, urllib.error.HTTPError) and (exc.code == 429 or exc.code >= 500)
                if not retryable or attempt == self.retries:
                    return None
                time.sleep(min(2 ** attempt, 4))
        return None


def objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from objects(child)


def collect(api, limit):
    session_id = str(uuid.uuid4())
    discovery = api.get('https://apis.roblox.com/explore-api/v1/get-sorts',
                        device='computer', country='all', sessionId=session_id)
    ids = []
    def add_ids(payload):
        for obj in objects(payload):
            uid = obj.get('universeId')
            if str(uid).isdigit() and int(uid) > 0 and int(uid) not in ids:
                ids.append(int(uid))
    add_ids(discovery)
    # Prefer public popularity/trending sorts over personalized recommendations.
    queried = set()
    for sort in objects(discovery):
        sort_id = sort.get('sortId')
        label = str(sort.get('sortDisplayName', sort.get('name', sort_id))).lower()
        if sort_id is None or str(sort_id) in queried:
            continue
        if not any(word in label for word in ('popular', 'playing', 'trending', 'up-and-coming', 'top')):
            continue
        queried.add(str(sort_id))
        payload = api.get('https://apis.roblox.com/explore-api/v1/get-sort-content',
                          sortId=sort_id, sessionId=session_id,
                          device='computer', country='all')
        add_ids(payload)
        if len(ids) >= limit or len(queried) >= 5:
            break
    selection = 'public_discovery' if ids else 'fixed_seed_ids_not_current_ranking'
    if not ids:
        ids = list(FALLBACK_IDS)
    ids = ids[:limit]
    rows = []
    for offset in range(0, len(ids), 50):
        batch = ','.join(map(str, ids[offset:offset + 50]))
        details_url = 'https://games.roblox.com/v1/games'
        details = api.get(details_url, universeIds=batch)
        votes = api.get('https://games.roblox.com/v1/games/votes', universeIds=batch)
        votes_by_id = {v['id']: v for v in (votes or {}).get('data', []) if 'id' in v}
        for game in (details or {}).get('data', []):
            vote = votes_by_id.get(game['id'], {})
            up, down = vote.get('upVotes'), vote.get('downVotes')
            ratio = up / (up + down) if isinstance(up, int) and isinstance(down, int) and up + down else None
            rows.append({
                'universe_id': game['id'], 'root_place_id': game.get('rootPlaceId'),
                'title': game.get('name'), 'genre': game.get('genre'),
                'genre_l1': game.get('genre_l1'), 'genre_l2': game.get('genre_l2'),
                'description': game.get('description'), 'concurrent_players': game.get('playing'),
                'likes': up, 'dislikes': down, 'like_ratio': ratio, 'visits': game.get('visits'),
                'collected_at': utc_now(), 'selection_method': selection,
                'source_url': details_url + '?' + urllib.parse.urlencode({'universeIds': game['id']}),
                'votes_source_url': 'https://games.roblox.com/v1/games/votes?' + urllib.parse.urlencode({'universeIds': game['id']}),
                'raw_details': game, 'raw_votes': vote or None,
            })
    return rows, selection, ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=30)
    parser.add_argument('--timeout', type=float, default=15)
    parser.add_argument('--output', type=Path, default=ROOT / 'data/raw/roblox_games.json')
    args = parser.parse_args()
    if args.limit < 1 or args.timeout <= 0:
        parser.error('--limit and --timeout must be positive')
    api = PublicAPI(timeout=args.timeout)
    rows, selection, ids = collect(api, args.limit)
    status = 'live' if rows and selection == 'public_discovery' else 'live_fixed_seeds' if rows else 'unavailable'
    report = {'status': status, 'collected_at': utc_now(), 'count': len(rows),
              'selection_method': selection, 'requested_universe_ids': ids,
              'note': 'A snapshot does not establish growth, retention, or revenue. Missing metrics are null.',
              'requests': api.requests}
    # Preserve a previous successful snapshot if a later run cannot fetch anything.
    preserved = False
    if not rows and args.output.exists():
        try:
            preserved = bool(json.loads(args.output.read_text(encoding='utf-8')))
        except (ValueError, OSError):
            pass
    if not preserved:
        write_json(args.output, rows)
    report['previous_snapshot_preserved'] = preserved
    report_path = args.output.with_name(args.output.stem + '_collection_report.json')
    write_json(report_path, report)
    print(json.dumps({'status': status, 'count': len(rows), 'output': str(args.output),
                      'report': str(report_path), 'previous_snapshot_preserved': preserved}, ensure_ascii=True))
    return 0 if rows else 2


if __name__ == '__main__':
    raise SystemExit(main())
