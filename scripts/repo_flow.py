#!/usr/bin/env python3
"""Local repository workflow. Python standard library + Git; no auto-stage/commit."""
import argparse
import json
import posixpath
import re
import subprocess
import sys
from pathlib import PurePosixPath
from urllib.parse import unquote

REMOTE = 'Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch'


def git(*args, binary=False):
    p = subprocess.run(['git', *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(f'Git {args[0]} failed (exit {p.returncode}). Review locally; do not retry blindly.')
    return p.stdout if binary else p.stdout.decode('utf-8', errors='strict').strip()


def guard():
    if git('rev-parse', '--show-prefix'):
        raise RuntimeError('Run from repository root.')
    if git('branch', '--show-current') != 'main':
        raise RuntimeError('Expected main; do not switch or discard work automatically.')
    urls = {f'https://github.com/{REMOTE}', f'git@github.com:{REMOTE}', f'ssh://git@github.com/{REMOTE}'}
    for args in [('remote', 'get-url', 'origin'), ('remote', 'get-url', '--push', 'origin')]:
        if git(*args).removesuffix('.git') not in urls:
            raise RuntimeError('Unexpected origin URL. Inspect Git configuration locally.')


def clean():
    if git('status', '--porcelain=v1', '--untracked-files=all'):
        raise RuntimeError('Working tree or index is dirty. Review and preserve changes first.')


def snapshot(index=True):
    if index:
        records = git('ls-files', '--stage', '-z', binary=True).split(b'\0')
    else:
        records = git('ls-tree', '-r', '-z', 'HEAD', binary=True).split(b'\0')
    files = {}
    for rec in filter(None, records):
        meta, path = rec.decode('utf-8').split('\t', 1)
        parts = meta.split()
        if index and parts[2] != '0':
            raise RuntimeError('Unmerged index; resolve conflicts manually.')
        if parts[0] not in ('100644', '100755'):
            raise RuntimeError(f'Unsupported tracked file mode: {path}')
        files[path] = parts[1] if index else parts[2]
    return files


def validate(index=True):
    files = snapshot(index)
    errors, docs = [], {}
    for path, sha in files.items():
        name = PurePosixPath(path).name.lower()
        if ((name.startswith('.env') and name != '.env.example') or
                name.endswith(('.db', '.db-wal', '.db-shm', '.sqlite', '.sqlite3', '.pem', '.key', '.pfx', '.p12')) or
                name in ('id_rsa', 'id_ed25519', 'credentials.json', 'secrets.json') or
                any(p in ('node_modules', '.runtime', '.secrets') for p in PurePosixPath(path).parts)):
            errors.append(f'Potential secret/runtime file: {path}')
        if path.endswith(('.md', '.json')):
            try:
                docs[path] = git('cat-file', 'blob', sha, binary=True).decode('utf-8-sig')
                if path.endswith('.json'):
                    json.loads(docs[path])
            except (UnicodeError, ValueError, RuntimeError):
                errors.append(f'Invalid text/JSON: {path}')
    required = ['AGENTS.md', 'START_HERE.md', 'CONTINUATION_STATE.json', 'docs/DECISIONS.md',
                'docs/RISK_REGISTER.md', 'docs/SOURCE_REGISTER.md', 'docs/specification/README.md',
                'docs/specification/REQUIREMENTS_TRACEABILITY.md',
                'docs/research/03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md',
                'docs/research/18_REQUIREMENTS_AND_ACCEPTANCE_MATRIX.md']
    errors.extend(f'Missing required document: {p}' for p in required if p not in docs)
    links = 0
    for p, content in docs.items():
        if not p.endswith('.md'):
            continue
        for target in re.findall(r'\]\(([^)\n]+)\)', content):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', target):
                continue
            target = unquote(target.split('#', 1)[0])
            if not target:
                continue
            links += 1
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(p), target))
            if dest not in files:
                errors.append(f'Broken file link: {p} -> {target}')
    try:
        state = json.loads(docs['CONTINUATION_STATE.json'])
        batches = state['research']['batches']
        if state['schema_version'] != 1 or state['repository'] != {'name': REMOTE, 'branch': 'main'}:
            errors.append('Unexpected state schema/repository.')
        if len(batches) != state['research']['total'] or len({b['id'] for b in batches}) != len(batches) or sum(b['status'] == 'CLOSED' for b in batches) != state['research']['closed']:
            errors.append('Research totals or IDs inconsistent.')
        refs = list(state['task']['read']) + [v for b in batches for k, v in b.items() if k in ('report', 'catalogue', 'model', 'roadmap', 'addendum')]
        errors.extend(f'Missing continuation reference: {p}' for p in refs if p not in files)
        if state['operation']['state'] not in ('NONE', 'RECONCILED'):
            errors.append('Pending operation: reconcile manually before publication.')
        if index and 'CONTINUATION_STATE.json' in git('diff', '--cached', '--name-only').splitlines() and state['checkpoint']['parent_sha'] != git('rev-parse', 'HEAD'):
            errors.append('Staged checkpoint parent must match current HEAD.')
    except (KeyError, TypeError, ValueError):
        errors.append('Malformed continuation state.')
    def rows(path, pattern):
        return [list(map(str.strip, line.split('|')[1:-1])) for line in docs.get(path, '').splitlines() if re.match(pattern, line)]
    pattern = r'^\| (?:FR-\d\d-\d\d|NFR-\d\d) \|'
    original = rows(required[8], pattern)
    trace = rows(required[7], pattern)
    allocation = rows(required[9], pattern)
    ids = {r[0] for r in original}
    for label, values in [('original', original), ('trace', trace), ('allocation', allocation)]:
        if len(values) != len(ids) or {r[0] for r in values} != ids:
            errors.append(f'{label} requirement set/uniqueness mismatch.')
    if not ids:
        errors.append('No requirements found.')
    tm, am = {r[0]: r for r in trace}, {r[0]: r for r in allocation}
    for r in original:
        try:
            expected = f'AT-{r[0]}: {r[3] if r[0].startswith("FR") else r[2]}'
            if tm[r[0]][6] != expected:
                errors.append(f'Original acceptance mismatch: {r[0]}')
            if r[0].startswith('FR') and (am[r[0]][1] != r[1] or tm[r[0]][1] != f'{r[1]} / {am[r[0]][2]}'):
                errors.append(f'Tier/scope mismatch: {r[0]}')
        except (KeyError, IndexError):
            errors.append(f'Malformed trace row: {r[0]}')
    for path, prefix in [(required[3], 'D'), (required[4], 'R'), (required[5], 'S')]:
        nums = [int(r[0].split('-')[1]) for r in rows(path, rf'^\| {prefix}-\d+ \|')]
        if not nums or sorted(nums) != list(range(1, max(nums) + 1)):
            errors.append(f'Register ID gap/duplicate: {path}')
    print(f'Checked {len(files)} tracked files, {links} internal file links, {len(ids)} requirements.')
    if errors:
        for e in errors:
            print('FAIL:', e)
        raise RuntimeError(f'{len(errors)} validation failure(s).')
    print('PASS: structural checks only (not security, product tests, external URLs or link anchors).')


def fetch():
    git('fetch', 'origin', 'refs/heads/main:refs/remotes/origin/main')
    return git('rev-parse', 'refs/remotes/origin/main')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['status', 'check', 'sync', 'push'])
    a = parser.parse_args().action
    guard()
    if a == 'status':
        print(git('status', '--short', '--branch'))
        print('HEAD:', git('rev-parse', 'HEAD'))
        print('Status is local; remote freshness not checked.')
    elif a == 'check':
        print('Checking staged/index snapshot; unstaged edits are not included.')
        validate()
    elif a == 'sync':
        clean()
        remote = fetch()
        git('merge', '--ff-only', 'refs/remotes/origin/main')
        if git('rev-parse', 'HEAD') != remote:
            raise RuntimeError('Local branch is ahead; review existing commits, then explicitly push.')
        validate(index=False)
        print('Synchronized HEAD:', remote)
    else:
        clean()
        remote = fetch()
        head = git('rev-parse', 'HEAD')
        git('merge-base', '--is-ancestor', remote, head)
        validate(index=False)
        git('push', 'origin', 'HEAD:refs/heads/main')
        observed = git('ls-remote', 'origin', 'refs/heads/main').split()
        if not observed or observed[0] != head:
            raise RuntimeError('Publication not verified; inspect remote HEAD before retry.')
        print('Verified remote HEAD:', head)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, UnicodeError) as e:
        print('STOP:', e, file=sys.stderr)
        sys.exit(1)
