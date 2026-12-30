"""Bounded, local-only workspace context. Never run builds or capture file contents."""
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import stat
import subprocess
import time

MARKERS = {
    "package.json": "Node", "tsconfig.json": "TypeScript", "pyproject.toml": "Python",
    "requirements.txt": "Python", "Cargo.toml": "Rust", "go.mod": "Go", "Gemfile": "Ruby",
    "pom.xml": "Java", "Package.swift": "Swift", "composer.json": "PHP",
    "Dockerfile": "Docker", "build.gradle": "Gradle",
}
SECRET = re.compile(r'(^|/)(\.env|\.ssh|\.aws|\.npmrc|\.netrc|id_rsa|id_ed25519)|'
                    r'secret|password|credential|token|\.(key|pem|p12|pfx)$', re.I)
OID = re.compile('[a-f0-9]{40}(?:[a-f0-9]{24})?')
SCOPE = ('--', '.', ':(exclude,glob)**/.scout/**', ':(exclude,glob)**/.workbrief/**')


def _git(*args):
    # Drop inherited repository overrides and disallow transports, hooks and filesystem monitors.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_ALLOW_PROTOCOL='', GIT_NO_LAZY_FETCH='1', GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS='0', LC_ALL='C')
    cmd = ['git', '--no-pager', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', *args]
    try:
        with subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as proc, selectors.DefaultSelector() as poll:
            poll.register(proc.stdout, selectors.EVENT_READ)
            data = bytearray()
            deadline = time.monotonic() + 1
            try:
                while len(data) <= 131072 and poll.select(max(0, deadline - time.monotonic())):
                    chunk = os.read(proc.stdout.fileno(), 8192)
                    if not chunk:
                        return data.decode('utf-8', 'replace') if proc.wait(timeout=.2) == 0 else None
                    data.extend(chunk)
            finally:
                if proc.poll() is None:
                    proc.kill()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


def _safe(path):
    return (path and path.isprintable() and not SECRET.search(path) and len(path) <= 180
            and not Path(path).is_absolute() and not {'..', '.scout', '.workbrief'}.intersection(Path(path).parts))


def _fingerprint(name):
    path = Path(name)
    try:
        if any(p.is_symlink() for p in path.parents):
            return 'link'
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            return str(info.st_mtime_ns)
        with path.open("rb") as stream:
            digest = hashlib.blake2s(stream.read(65536), digest_size=12).hexdigest()
        return f'{info.st_size}:{info.st_mtime_ns}:{digest}'
    except OSError:
        return 'absent'


def _workspace(stack):
    counts = []
    for folder, label in [('apps','app'), ('packages','package')]:
        root = Path(folder)
        if root.is_symlink() or not root.is_dir():
            continue
        try:
            with os.scandir(root) as entries:
                total = 0
                for i, entry in enumerate(entries):
                    if i >= 100:
                        break
                    if not entry.name.startswith('.') and entry.is_dir(follow_symlinks=False):
                        total += 1
                        manifest = Path(entry.path) / 'package.json'
                        if not manifest.is_symlink() and manifest.is_file():
                            stack.append('Node')
                else:
                    if total:
                        counts.append(f"{total} {label}{'s' if total != 1 else ''}")
        except OSError:
            continue
    path = Path('package.json')
    try:
        if not path.is_symlink() and path.is_file() and path.stat().st_size <= 131072:
            manifest = json.loads(path.read_bytes())
            for group in ('dependencies','devDependencies'):
                deps = manifest.get(group)
                if isinstance(deps, dict):
                    for key,label in [('next','Next.js'),('react','React'),('vue','Vue'),
                                      ('typescript','TypeScript'),('pg','PostgreSQL')]:
                        if key in deps:
                            stack.append(label)
    except (OSError, ValueError, AttributeError, RecursionError):
        pass
    stack[:] = list(dict.fromkeys(stack))
    return counts


def snapshot():
    cwd = Path.cwd()
    workspace = cwd.name if _safe(cwd.name) else "Workspace"
    out = dict(workspace=workspace, head='', branch='', stack=[], dirty={}, partial=False, line=workspace)
    if cwd == Path.home() or cwd.parent == cwd:
        out['line'] += ' · Select a project folder'
        return out
    stack = list(dict.fromkeys(value for key, value in MARKERS.items() if Path(key).is_file()))
    out['stack'] = stack
    counts = _workspace(stack)
    parts = [workspace, ', '.join(stack), *counts]
    if (_git('rev-parse', '--is-inside-work-tree') or '').strip() == 'true':
        branch = (_git('symbolic-ref', '--short', '-q', 'HEAD') or '').strip()
        out['branch'] = branch if _safe(branch) else ''
        head = (_git('rev-parse', '--verify', 'HEAD') or '').strip()
        if OID.fullmatch(head):
            out['head'] = head
        date = (_git('log', '-1', '--format=%cs', '--no-show-signature', *SCOPE) or '').strip()
        parts.extend([out['branch'], out['head'][:8], date if re.fullmatch(r'\d{4}-\d\d-\d\d', date) else ''])
        # A configured clean/process filter could execute arbitrary commands during status.
        config = _git('config', '--name-only', '--list', '-z')
        status = None
        if config is not None:
            flags = []
            for key in config.split('\0'):
                if key.startswith('filter.') and key.endswith(('.clean', '.process', '.required')):
                    flags.extend(['-c', key + ('=false' if key.endswith('.required') else '=')])
            status = _git(*flags, 'status', '--porcelain=v1', '-z', '--no-renames',
                          '--ignore-submodules=all', '--untracked-files=all', *SCOPE)
        prefix = _git('rev-parse', '--show-prefix')
        if status is None or prefix is None:
            out['partial'] = True
        else:
            prefix = prefix.rstrip('\n')
            for entry in status.rstrip('\0').split('\0') if status else ():
                path = entry[3:].removeprefix(prefix)
                if not _safe(path):
                    continue
                if len(out['dirty']) >= 64:
                    out['partial'] = True
                    break
                out['dirty'][path] = entry[:2] + _fingerprint(path)
        if out['partial']:
            parts.append('partial scan')
        elif out['dirty']:
            parts.append(f"{len(out['dirty'])} changed")
    else:
        parts.append('No Git context')
    out['line'] = ' · '.join(filter(None, parts))
    return out


def changes(previous, current):
    if not previous or not previous.get('line'):
        return 'First checkpoint · ' + current['line']
    notes = []
    for field in ('workspace', 'branch', 'stack'):
        if previous.get(field) != current.get(field):
            notes.append(current['line'])
            break
    old, new = previous.get('head'), current.get('head')
    paths = set()
    if old != new:
        if OID.fullmatch(old or '') and OID.fullmatch(new or ''):
            count = (_git('rev-list', '--count', old + '..' + new, *SCOPE) or '').strip()
            files = _git('diff', '--relative', '--no-renames', '--ignore-submodules=all',
                         '--no-ext-diff', '--no-textconv', '--name-only', '-z', old, new, *SCOPE)
            if files is None:
                notes.append('Commit details unavailable')
            else:
                paths.update(name for name in files.split('\0') if _safe(name))
            if count.isdecimal() and int(count):
                notes.append(f"{count} new commit{'s' if count != '1' else ''}")
            elif files:
                notes.append('HEAD changed')
        else:
            notes.append('HEAD changed')
    before, after = previous.get('dirty', {}), current.get('dirty', {})
    paths.update(k for k in before.keys() | after.keys() if before.get(k) != after.get(k) and _safe(k))
    if paths:
        names = ', '.join(sorted(paths)[:5])
        notes.append('Changed ' + names + (f' +{len(paths)-5}' if len(paths) > 5 else ''))
    if previous.get('partial') != current.get('partial'):
        notes.append('Partial scan' if current.get('partial') else 'Scan complete')
    return ' · '.join(notes)
