#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日源体检：逐个探活采集站，只用活源重建订阅 tv.json。
用法: python3 healthcheck.py
输出: tv.json (FongMi/TVBox 订阅格式) + health.log (本次结果)
设计: 纯数据源(type=1 苹果CMS JSON)，不含任何 spider.jar / 远程JS，杜绝代码执行风险。
"""
import json, os, time, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sources.json')
OUT = os.path.join(HERE, 'tv.json')
LOG = os.path.join(HERE, 'health.log')
UA = 'okhttp/3.15'
TIMEOUT = 10

def probe(api):
    """返回 (alive, detail)。走 curl(系统证书栈)，只验证接口返回合法 JSON 且含 list。"""
    url = api + ('&' if '?' in api else '?') + 'ac=list&pg=1'
    try:
        p = subprocess.run(
            ['curl', '-sS', '-m', str(TIMEOUT), '-A', UA, '-w', '\n%{http_code}', url],
            capture_output=True, timeout=TIMEOUT + 5)
        out = p.stdout.decode('utf-8', 'replace')
        body, _, code = out.rpartition('\n')
        code = code.strip()
        if code != '200':
            return False, 'HTTP %s %s' % (code or '000', p.stderr.decode('utf-8', 'replace')[:60])
        d = json.loads(body)
        if isinstance(d, dict) and isinstance(d.get('list'), list) and len(d['list']) > 0:
            return True, 'HTTP 200 list=%d' % len(d['list'])
        return False, 'HTTP 200 无有效list'
    except Exception as e:
        return False, str(e)[:80]

def main():
    sources = json.load(open(SRC, encoding='utf-8'))
    live, dead = [], []
    for s in sources:
        ok, detail = probe(s['api'])
        (live if ok else dead).append((s, detail))
        print('%-6s %-8s %s | %s' % ('LIVE' if ok else 'DEAD', s['name'], detail, s['api']))
    sites = []
    for i, (s, _) in enumerate(live):
        sites.append({
            'key': 'src_%d' % i,
            'name': s['name'],
            'type': s.get('type', 1),
            'api': s['api'],
            'searchable': 1,
            'quickSearch': 1,
            'filterable': 1,
        })
    sub = {
        'sites': sites,
        'lives': [],
        'parses': [],
        'flags': [],
        'ijk': [],
        'ads': [],
        'wallpaper': '',
        'spider': '',
    }
    json.dump(sub, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    stamp = datetime.datetime.now().strftime('%F %T')
    line = '%s  live=%d dead=%d  total=%d\n' % (stamp, len(live), len(dead), len(sources))
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line)
        for s, d in dead:
            f.write('  DEAD %s | %s\n' % (s['name'], d))
    print('\n订阅已生成: %s  (活源 %d / 共 %d)' % (OUT, len(live), len(sources)))
    print(line.strip())

if __name__ == '__main__':
    main()
