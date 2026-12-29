"""Optional structured evidence, execution records and out-of-band requests."""

def arguments(sub):
    for name in ('resume', 'checkpoint', 'status'):
        sub.add_parser(name)
    p = sub.add_parser('decision')
    for field in ('choice', 'why', 'alternatives', 'revisit'):
        p.add_argument(field)
    p = sub.add_parser('diagram')
    p.add_argument('type', choices=['architecture', 'flow', 'sequence', 'clear'])
    p.add_argument('edges', nargs='*', metavar='FROM|TO|LABEL|DETAIL')
    p = sub.add_parser('task')
    p.add_argument('name')
    p.add_argument('status', choices=['pending', 'active', 'blocked', 'done'])
    p.add_argument('--owner')
    p.add_argument('--after', action='append')
    p.add_argument('--verification')


def status(s):
    tasks = s.get('tasks', [])
    done = sum(t['status'] == 'done' for t in tasks)
    progress = f"{s['stage']} · {done}/{len(tasks)} tasks" if tasks else s['stage']
    if not tasks and s.get('progress'):
        progress += ' · ' + s['progress'] + ' questions'
    if s['kind'] == 'done':
        return progress + ' · Session complete'
    blocked = [t['name'] for t in tasks if t['status'] == 'blocked']
    active = [t['name'] for t in tasks if t['status'] == 'active']
    todo = [t['name'] for t in tasks if t['status'] == 'pending']
    if blocked:
        progress += ' · Blocked on ' + blocked[0]
    if active:
        progress += ' · Working on ' + active[0]
    next_step = s['question'] or next(iter(todo), '') or s['plan'] or 'Review findings'
    if s['approved'] and s['stage'] == 'Plan':
        next_step = 'Begin Build'
    return progress + ' · Next: ' + next_step[:130]


def control(s, text):
    if text == 'where are we':
        s['message'] = status(s)
    elif text == 'challenge me':
        s.update(control=text, message='Checking assumptions and risks…')
    elif text == 'run with it':
        if s['approved'] and s['stage'] == 'Build':
            s.update(delegated=True, control=text, message='Routine choices delegated within the approved plan.')
        else:
            s.update(message='Approve a plan and enter Build before delegating routine choices.')
    elif text == 'ask me again':
        s.update(delegated=False, message='Routine decisions are back with you.')
    else:
        return False
    return True


def task(s, a):
    tasks = s.setdefault('tasks', [])
    index = {t['name']: t for t in tasks}
    old = index.get(a.name, {})
    depends = old.get('depends', []) if a.after is None else list(dict.fromkeys(filter(None, a.after)))
    if not a.name.strip() or any(d not in index for d in depends):
        raise ValueError('Name the task and add prerequisites first.')
    # Every prerequisite must exist and the graph must remain acyclic.
    pending, seen = list(depends), set()
    while pending:
        name = pending.pop()
        if name == a.name:
            raise ValueError('Circular dependency.')
        if name not in seen:
            pending.extend(index[name]['depends'])
            seen.add(name)
    if a.status in ('active', 'done'):
        if not s['approved'] or s['stage'] != 'Build':
            raise ValueError('Approve the plan and enter Build before starting work.')
        if any(index[d]['status'] != 'done' for d in depends):
            raise ValueError('Complete prerequisites first.')
    if a.status != 'done' and any(a.name in t['depends'] and t['status'] in ('active','done') for t in tasks):
        raise ValueError('Reopen dependent tasks first.')
    record = dict(name=a.name, status=a.status, owner=a.owner or old.get('owner','Unassigned'),
                  depends=depends, verification=(a.verification or '').strip())
    if a.status == 'done' and not record['verification']:
        raise ValueError('Report verification evidence or an explicit limitation.')
    if old:
        old.update(record)
    else:
        tasks.append(record)


def record(s, a):
    if a.cmd == 'task':
        task(s, a)
    elif a.cmd == 'decision':
        if not all(v.strip() for v in (a.choice,a.why,a.alternatives,a.revisit)):
            raise ValueError('Include the choice, rationale, alternatives and revisit condition.')
        s.setdefault('decisions', []).append(dict(stage=s['stage'], choice=a.choice, why=a.why,
                                                   alternatives=a.alternatives, revisit=a.revisit))
    elif a.cmd == 'diagram':
        if a.type == 'clear':
            s.pop('diagram', None)
            s['flow'] = []
            return
        edges = []
        for raw in a.edges:
            fields = [v.strip() for v in raw.split('|', 3)]
            if len(fields) < 3 or not all(fields[:3]):
                raise ValueError('Use source|target|label|optional detail.')
            edges.append(dict(source=fields[0], target=fields[1], label=fields[2],
                              detail=fields[3] if len(fields) == 4 else ''))
        if not edges:
            raise ValueError('Include at least one connection.')
        s.update(diagram=dict(type=a.type, edges=edges), flow=[])


def markdown(s):
    blocks = []
    if s.get('context', {}).get('line'):
        blocks += ['## Project', s['context']['line']]
    if s.get('changes'):
        blocks.append(s['changes'])
    if s.get('diagram'):
        blocks.append('## ' + s['diagram']['type'].capitalize())
        for e in s['diagram']['edges']:
            blocks.append(f"{e['source']} → {e['target']} · {e['label']}  {e['detail']}".strip())
    if s.get('decisions'):
        blocks.append('## Decisions')
        for d in s['decisions']:
            blocks.append(f"**{d['stage']} · {d['choice']}**\n\n{d['why']}\n\n"
                          f"Alternatives — {d['alternatives']}\n\nRevisit — {d['revisit']}")
    if s.get('tasks'):
        blocks.append('## Execution')
        for t in s['tasks']:
            after = ' · After ' + ', '.join(t['depends']) if t['depends'] else ''
            blocks.append(f"**{t['name']}** · {t['owner']} · {t['status']}{after}\n\n{t['verification']}".strip())
    return blocks
