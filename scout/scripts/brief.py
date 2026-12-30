"""Single-project Scout session commands. Only the host agent makes decisions."""
import argparse
import fcntl
import json
import os
import re
import tempfile
import time
from pathlib import Path

if __package__:
    from . import journal, project
else:
    import journal, project

STAGES = ['Define', 'Understand', 'Design', 'Plan', 'Build']
SCENARIOS = [
    '0 → 1 - Build something new.',
    'System comprehension - Understand how something works.',
    'Feature development - Add or change functionality.',
    'Debugging - Investigate an issue.',
    'Optimization - Improve a measurable outcome.',
    'Exploration - Test an idea.',
]
ROOT = Path('.scout/sessions')
# Keep a project's session IDs and lock together when upgrading.
legacy = Path('.workbrief/sessions')
if not ROOT.exists() and legacy.is_dir():
    ROOT = legacy


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prompt(s, kind, question, choices, recommended=1):
    options = []
    for choice in choices:
        label, _, detail = choice.partition(' - ')
        require(label.strip() and detail.strip(), 'Use Label - Explanation for each choice.')
        options.append(dict(label=label.strip(), detail=detail.strip()))
    require(len({o['label'].casefold() for o in options}) == len(options), 'Use distinct labels.')
    s.pop('message', None)
    s.update(kind=kind, question=question, options=options, recommended=recommended)


def depth(s, stage):
    require(stage != 'Build' or s['approved'], 'Approve the plan before Build.')
    s.update(stage=stage, delegated=False, count=0, limit=None, depthSet=False, approved=stage == 'Build')
    prompt(s, 'depth', f'How many questions for {stage}?', [
        '1 - Keep it quick.', '3 - Cover the essentials.', '5 - Go deeper.',
        '∞ - Keep going until you say move on.'], 2)


def new(sid, title, scenario):
    s = dict(id=sid, title=title, stage='Define', scenario=scenario, summary='', plan='',
             notes='', flow=[], history=[], rev=0, count=0, limit=None,
             approved=False, depthSet=False, live=False, context=project.snapshot())
    if scenario:
        depth(s, 'Define')
    else:
        prompt(s, 'scenario', 'What would you like to do today?', SCENARIOS, 0)
    return s


def answer(s, raw, rev):
    require(rev is None or s['rev'] == rev, 'This question changed. Review the current prompt.')
    s.pop('control', None)
    kind = s['kind']
    value = raw.strip()
    require(0 < len(value) <= 12000, 'Enter a response of 1–12000 characters.')
    labels = [opt['label'] for opt in s['options']]
    value = next((label for label in labels if label.casefold() == value.casefold()), value)
    control = value.casefold().strip(' .?!').replace('’', "'")
    s.pop('message', None)
    if value not in labels and journal.control(s, control):
        return
    require(kind not in ('waiting', 'done'), 'No open question.')
    if control in ('visualize', 'summarize', 'why', "let's talk about it more", 'back', 'go back',
                   'move on', 'pause', 'dive deeper', 'challenge', 'options') and value not in labels:
        s['control'] = value
        return
    if control == 'you decide' and s['recommended'] and kind != 'approval':
        value = labels[s['recommended'] - 1]
    if kind == 'depth':
        if value.casefold() in ('infinite', 'infinity', 'eternity', '∞'):
            value = '∞'
        else:
            require(re.fullmatch('[0-9]+', value) and int(value) > 0,
                    'Enter a positive number or infinity.')
        s.update(limit=None if value == '∞' else int(value), depthSet=True)
    elif value in labels:
        pass
    elif value in [str(n+1) for n in range(len(labels))]:
        value = labels[int(value)-1]
    elif len(value) == 1 and value.upper() in 'ABCDEF'[:len(labels)]:
        value = labels[ord(value.upper())-65]
    s['history'].append(dict(stage=s['stage'], kind=kind, question=s['question'], answer=value))
    s.update(kind='waiting', question='', options=[], recommended=0)
    if kind == 'scenario':
        s['scenario'] = value
        depth(s, 'Define')
    elif kind == 'approval':
        s['approved'] = value.casefold() == 'approve'
    elif kind == 'question':
        s['count'] += 1


def change(s, a):
    cmd = a.cmd
    if cmd in ('resume', 'checkpoint'):
        now = project.snapshot()
        s['changes'] = project.changes(s.get('context', {}), now) if cmd == 'resume' else ''
        s['context'] = now
        if s['changes']:
            s['delegated'] = False
        return
    if cmd in ('task', 'decision', 'diagram'):
        journal.record(s, a)
        return
    s.pop('control', None)
    if cmd == 'answer':
        answer(s, a.value, a.rev)
    elif cmd == 'update':
        for key in ('summary', 'notes', 'plan', 'scenario', 'flow', 'message'):
            val = getattr(a, key)
            if val is not None and val != s.get(key):
                if key == 'flow':
                    s.pop('diagram', None)
                if key in ('plan', 'scenario'):
                    s['delegated'] = False
                    s['approved'] = False
                    if s['kind'] == 'approval':
                        s.update(kind='waiting', options=[], question='', recommended=0)
                s[key] = [v.strip() for v in val.split('|') if v.strip()] if key == 'flow' else val.strip()
    elif cmd == 'depth':
        depth(s, a.stage or s['stage'])
    elif cmd == 'review':
        prompt(s, 'review', f'Review {s["stage"]}. What next?', [
            'Finish - Close this session.' if a.finish else 'Continue - Move to the next stage.',
            'Dive deeper - Explore open questions.', 'Revise - Change an earlier decision.'])
    elif cmd == 'approve':
        require(s['stage'] == 'Plan' and s['plan'], 'Set the plan in Plan first.')
        last = s['history'][-1] if s['history'] else {}
        require(s['kind'] == 'waiting' and last.get('kind') == 'review'
                and last['answer'] == 'Continue', 'Review the plan before asking for approval.')
        s['approved'] = False
        prompt(s, 'approval', 'Start development with this plan?', [
            'Approve - Begin the agreed work.', 'Revise - Adjust the plan.', 'Pause - Save for later.'], 0)
    elif cmd == 'ask':
        require(s['kind'] == 'waiting', 'Answer or review the open question first.')
        require(s['stage'] != 'Build' or s['approved'], 'Return to Plan for approval.')
        if a.kind == 'question':
            require(s['depthSet'], 'Set depth first.')
            require(s['limit'] is None or s['count'] < s['limit'], 'Budget reached. Review this stage.')
        prompt(s, a.kind, a.question, a.options, a.recommend)
    elif cmd == 'done':
        last = s['history'][-1] if s['history'] else {}
        require(s['kind'] == 'waiting' and last.get('kind') == 'review'
                and last['answer'] == 'Finish', 'Use review --finish and confirm Finish first.')
        s.update(delegated=False, kind='done', question='', options=[], recommended=0, approved=False)


def save(path, s):
    s['rev'] += 1
    current = s['count'] + int(s['kind'] == 'question')
    s['progress'] = f"{current} / {s['limit'] or '∞'}" if s['depthSet'] else ''
    blocks = ['# ' + s['title'], s['scenario'] + ' · ' + s['stage'], '## Summary', s['summary'],
              '## Plan', s['plan'], '## Notes', s['notes'], ' → '.join(s['flow']), *journal.markdown(s), '## Answers']
    for item in s['history']:
        blocks.append(f"**{item['stage']} · {item['question']}**\n\n{item['answer']}")
    if s['question']:
        blocks.extend(['## Current question', s['question']])
    if s['kind'] == 'approval':
        blocks.append('Awaiting approval')
    elif s['approved']:
        blocks.append('Plan approved')
    data = json.dumps(s, ensure_ascii=False).replace('<', r'\u003c').replace('>', r'\u003e')
    with tempfile.NamedTemporaryFile('w', dir=ROOT, delete=False, encoding='utf8') as out:
        out.write('\n\n'.join(blocks) + '\n\n<!-- scout ' + data + ' -->\n')
    os.replace(out.name, path)
    return s


def read(path):
    footer = path.read_text(encoding='utf8').rstrip().split('\n')[-1]
    for prefix in ('<!-- scout ', '<!-- workbrief '):
        if footer.startswith(prefix):
            return json.loads(footer[len(prefix):].removesuffix(' -->'))
    raise ValueError('Missing session data in ' + str(path))


def sessions():
    return sorted(ROOT.glob('[0-9]*.md'), key=lambda p: p.stat().st_mtime_ns, reverse=True)


def write(path, action):
    with (ROOT / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path is None:
            sid = str(max([int(p.stem) for p in sessions()] or [0])+1).zfill(3)
            return save(ROOT / (sid+'.md'), action(sid))
        s = read(path)
        action(s)
        return save(path, s)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--session')
    sub = parser.add_subparsers(dest='cmd', required=True)
    journal.arguments(sub)
    p = sub.add_parser('new')
    p.add_argument('title', nargs='?', default='New session')
    p.add_argument('--scenario', default='')
    for name in ('list','show','approve','screen','focus','done','export'):
        sub.add_parser(name)
    sub.add_parser('serve').add_argument('--no-open', action='store_true')
    sub.add_parser('wait').add_argument('seconds', nargs='?', type=float, default=30)
    sub.add_parser('depth').add_argument('stage', nargs='?', choices=STAGES)
    sub.add_parser('review').add_argument('--finish', action='store_true')
    p = sub.add_parser('ask')
    p.add_argument('question')
    p.add_argument('options', nargs=3)
    p.add_argument('--recommend', type=int, choices=[0,1,2,3], default=1)
    p.add_argument('--kind', choices=['question','milestone','discussion'], default='question')
    p = sub.add_parser('answer')
    p.add_argument('value')
    p.add_argument('--rev', type=int)
    p = sub.add_parser('update')
    for key in ('summary','notes','plan','scenario','flow','message'):
        p.add_argument('--'+key)
    a = parser.parse_args()
    os.umask(0o077)
    require(not ROOT.parent.is_symlink() and not ROOT.is_symlink(), 'Use a local session directory.')
    if a.cmd == 'new':
        ROOT.mkdir(parents=True, exist_ok=True)
        ignore = ROOT.parent / '.gitignore'
        if not ignore.exists() and not ignore.is_symlink():
            ignore.write_text('sessions/\n', encoding='utf8')
    if a.cmd == 'new':
        s = write(None, lambda sid: new(sid, a.title, a.scenario))
    elif a.cmd == 'list':
        for path in sessions():
            s = read(path)
            print(s['id'], s['title'], s['stage'], s['kind'])
        return
    else:
        paths = [p for p in sessions() if a.session is None or p.stem == a.session]
        require(paths, 'No matching session. Use new to begin.')
        path = paths[0]
        require(not path.is_symlink(), 'Use a local session file.')

        def get():
            return read(path)

        def submit(rev, value):
            return write(path, lambda s: answer(s, value, rev))

        if a.cmd == 'status':
            print(journal.status(get()))
            return
        if a.cmd == 'focus':
            import shlex
            import subprocess
            import sys
            require(sys.platform == 'darwin', 'Run screen in an interactive terminal.')
            command = 'cd ' + shlex.quote(str(Path.cwd())) + ' && ' + shlex.join(
                [sys.executable, str(Path(__file__).resolve()), '--session', path.stem, 'screen'])
            script = '''on run argv
                tell application "Terminal"
                    do script (item 1 of argv)
                    activate
                end tell
            end run'''
            subprocess.run(['osascript', '-e', script, command], check=True)
            return
        if a.cmd == 'screen':
            import screen
            return screen.run(get, submit)
        if a.cmd in ('serve','export'):
            import viewer
            if a.cmd == 'serve':
                return viewer.serve(get, submit, not a.no_open)
            output = path.with_suffix('.html')
            require(not output.is_symlink(), 'Choose a local export path.')
            output.write_text(viewer.render(get(), False), encoding='utf8')
            print(output.resolve())
            return
        if a.cmd in ('show','wait'):
            s = get()
            if a.cmd == 'wait':
                end = time.monotonic() + a.seconds
                while not s.get('control') and s['kind'] not in ('waiting','done') and time.monotonic() < end:
                    time.sleep(.25)
                    s = get()
        else:
            s = write(path, lambda s: change(s, a))
    print(json.dumps(s, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
