"""Run against --staging, or pass the production URL as argv[1]."""
import hashlib
import json
import sys
import time
import urllib.request as http

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:18099'
for path in ['/', '/js/stream.js?v=3', '/Monocraft.ttf', '/assets/background.png']:
    with http.urlopen(base + path, timeout=10) as res:
        assert res.status == 200 and len(res.read()) > 100


def chat(name, seeded=True):
    body = {'messages': [{'username': name, 'message': 'anyone online?'},
                         {'username': 'Bea', 'message': 'yeah whats up'},
                         {'username': name, 'message': ''}]}
    if seeded:
        body['seed'] = 12345
    req = http.Request(base + '/chat-stream', json.dumps(body).encode(),
                       {'Content-Type': 'application/json'})
    start = time.monotonic()
    with http.urlopen(req, timeout=45) as res:
        assert res.headers.get_content_type() == 'text/event-stream'
        lines = []
        times = []
        for line in res:
            if line.startswith(b'event:'):
                times.append(time.monotonic() - start)
            lines.append(line)
    raw = b''.join(lines)
    assert raw.count(b'event: done') == 1, raw[-100:]
    print(name, seeded, len(times)-1, 'messages', round(times[0],3), 'first', round(times[-1],3), 'done', hashlib.sha256(raw).hexdigest()[:12], flush=True)
    return raw, times


a, times = chat('Kai')
b, other = chat('Alex')
assert a != b
assert any(t[-1] - t[0] > .01 for t in (times, other))
assert chat('Kai')[0] == a
chat('Kai', False)
