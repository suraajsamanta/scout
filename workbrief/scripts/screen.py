"""Optional full-screen client for a Workbrief session on a POSIX terminal."""

import curses
import sys
import textwrap
import time
import unicodedata


def clean(value):
    return " ".join("".join(ch for ch in str(value or "") if ch.isprintable() or ch.isspace()).split())


def cells(char):
    if unicodedata.combining(char):
        return 0
    return 2 if unicodedata.east_asian_width(char) in "WF" else 1


def clip(text, width):
    for i, char in enumerate(text):
        width -= cells(char)
        if width < 0:
            return text[:i]
    return text


def lines(text, width):
    for part in textwrap.wrap(clean(text), width):
        while part:
            line = clip(part, width)
            yield line
            part = part[len(line):]


def options(state):
    if state["kind"] in ("waiting", "done"):
        return []
    return [*state.get("options", []), {"label": "Other" if state.get("options") else "Write an answer"}]


def draw(screen, state, selected, draft, offset, muted, notice):
    height, width = screen.getmaxyx()
    screen.erase()
    if height < 10 or width < 36:
        screen.addstr(0, 0, "Enlarge terminal to 36 x 10"[:max(0, width - 1)])
        screen.refresh()
        return 0

    margin = 3 if width >= 70 else 1
    width -= 2 * margin

    def put(y, text, attr=0):
        screen.addstr(y, margin, clip(text, width), attr)

    stage = clean(state.get("stage")) or "Start"
    progress = clean(state.get("progress"))
    if state.get('delegated'):
        progress += ' · Routine choices delegated'
    put(0, f"Workbrief  /  {stage}  {progress}", curses.A_BOLD)
    for y, field in enumerate(("summary", "plan"), 1):
        fallback = state.get('context', {}).get('line') if field == 'summary' else None
        text = clean(state.get(field) or fallback) or "—"
        if clip(text, width - 9) != text:
            text = clip(text, width - 10) + "…"
        put(y, f"{field.capitalize():8} {text}")
    put(3, "─" * width, curses.A_DIM)

    choices = options(state)
    heading = {"waiting": "Waiting for the next question…", "done": "Session complete"}.get(state["kind"], "")
    body = []
    for item in (state.get('changes'), state.get('message')):
        if item:
            body.extend((line, 0) for line in lines(item, width))
    body += [(line, curses.A_BOLD) for line in lines(state.get("question") or heading, width)]
    if state['kind'] in ('approval', 'review'):
        for field in ('summary', 'plan'):
            text = clean(state.get(field))
            if clip(text, width - 9) != text:
                body.extend((line, 0) for line in lines(field.capitalize() + '  ' + text, width))
    if choices and height >= 17:
        body.append(("", 0))
    focus = len(body)
    for i, item in enumerate(choices):
        active = i == selected
        if active:
            focus = len(body)
        label = clean(item["label"])
        if i + 1 == state.get("recommended") and i < len(choices) - 1:
            label += " (Recommended)"
        if item.get("detail"):
            label += " - " + clean(item["detail"])
        for j, line in enumerate(lines(label, width - 5)):
            marker = chr(65 + i) if state["kind"] == "depth" else str(i + 1)
            prefix = ("›" if active else " ") + f" {marker}  " if j == 0 else "     "
            body.append((prefix + line, curses.A_REVERSE if active else 0))

    available = height - 6
    bottom = max(0, len(body) - available)
    offset = min(max(0, focus - available // 2 if offset is None else offset), bottom)
    for y, (text, attr) in enumerate(body[offset:offset + available], 4):
        put(y, text, attr)
    if bottom:
        count = f" PgUp/PgDn  {offset+1}–{offset+available}/{len(body)} "
        screen.addstr(3, margin + width - len(count), count)

    if draft is not None:
        tail = clip(draft[::-1], width - 4)[::-1]
        put(height - 2, "> " + tail + "▏", curses.A_BOLD)
        put(height - 1, notice or "Enter send   Esc cancel")
    else:
        mute = "m unmute" if muted else "m mute"
        hint = "↑↓ or type count   Enter confirm" if state["kind"] == "depth" else "↑↓ or number   Enter confirm"
        put(height - 2, notice or (hint if choices else ""), curses.A_BOLD)
        put(height - 1, ("Tab custom   " if choices else "") + mute + "   q quit")
    screen.refresh()
    return offset


def interact(screen, read, submit):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    screen.timeout(200)
    muted = False
    selected, offset, draft, notice = 0, 0, None, ""
    revision = None
    refresh = 0
    while True:
        if time.monotonic() >= refresh:
            state = read()
            refresh = time.monotonic() + .25
            if state["rev"] != revision:
                notice = "Question changed. Draft discarded." if draft else ""
                if state.get("control"):
                    notice = "Sent to agent · " + clean(state["control"])
                if revision is not None:
                    curses.flushinp()
                revision = state["rev"]
                selected, offset, draft = 0, 0, None
                if state["kind"] in ("approval", "review"):
                    offset = 0
                if state["kind"] == "approval":
                    selected = next((i for i, item in enumerate(options(state))
                                     if item["label"] == "Pause"), len(options(state)) - 1)
                if state["kind"] in ("milestone", "approval") and not muted:
                    curses.beep()
        choices = options(state)
        offset = draw(screen, state, selected, draft, offset, muted, notice)
        try:
            key = screen.get_wch()
        except curses.error:
            continue
        if key == curses.KEY_RESIZE:
            continue
        if key in (curses.KEY_PPAGE, curses.KEY_NPAGE):
            step = max(1, screen.getmaxyx()[0] - 7)
            offset += step if key == curses.KEY_NPAGE else -step
            continue
        if draft is None and key == "q":
            return
        if draft is None and key == "m":
            muted = not muted
            continue
        if not choices or screen.getmaxyx()[0] < 10 or screen.getmaxyx()[1] < 36:
            continue
        notice = ""
        if key in ("\n", "\r", curses.KEY_ENTER):
            if draft is None and selected == len(choices) - 1:
                draft = ""
                continue
            answer = draft.strip() if draft is not None else choices[selected]["label"]
            if not answer:
                notice = "Enter an answer or press Esc."
                continue
            try:
                submit(revision, answer)
            except ValueError as error:
                notice = clean(error)
            else:
                draft = None
            refresh = 0
        elif draft is not None:
            if key == "\x1b":
                draft = None
            elif key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
                draft = draft[:-1]
            elif key == "\x15":
                draft = ""
            elif isinstance(key, str) and key.isprintable():
                draft += key
        elif key == "\t":
            selected, draft, offset = len(choices) - 1, "", None
        elif key in (curses.KEY_UP, curses.KEY_DOWN):
            selected = (selected + (1 if key == curses.KEY_DOWN else -1)) % len(choices)
            offset = None
        elif state["kind"] == "depth" and isinstance(key, str) and (key.isdecimal() or key.lower() in ("i", "e", "∞")):
            selected, draft, offset = len(choices) - 1, key, None
        elif isinstance(key, str) and key.upper() in "ABCDEFG"[:len(choices)]:
            selected, offset = ord(key.upper()) - 65, None
        elif isinstance(key, str) and key in "123456789" and int(key) <= len(choices):
            selected, offset = int(key) - 1, None


def run(read, submit):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Open Workbrief screen in an interactive terminal.")
    if hasattr(curses, "set_escdelay"):
        curses.set_escdelay(40)
    try:
        curses.wrapper(interact, read, submit)
    except KeyboardInterrupt:
        pass
