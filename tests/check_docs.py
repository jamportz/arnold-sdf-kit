"""python3 tests/check_docs.py [--fix]: keeps the docs and the code together.

Two things in the Markdown are checked against the source, and --fix rewrites them from it:
  [`name`](path/file.cpp#L12-L20)       a link to where `name` is defined
  <!-- code: file.cpp name -->          the code block after it is a copy of that definition
Every other relative link must lead to a file."""
import glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); fix = '--fix' in sys.argv; faults = 0

def definition(path, name):
    """First and last line of the definition of `name`, comments above it included; None if there is none."""
    lines = open(path, encoding='utf-8').read().split('\n'); n = re.escape(name)
    if path.endswith('.py'): starts = [rf'^\s*(def|class) {n}\b', rf'^{n}\s*=', rf'^shader {n}\(', rf'^{n}\(']
    elif path.endswith('.sh'): starts = [rf'^{n}\b']
    else: starts = [rf'^\s*(template\s*<.*>\s*)?(static |inline |constexpr |const )*(struct|namespace) {n}\b', rf'^\s*(template\s*<.*>\s*)?[\w:<>&\*, ]*?[\w>&\*]\s+[&\*]?{n}\s*(\(|=)', rf'^#define {n}\b', rf'^{n}\b']
    for s in starts:
        for i, l in enumerate(lines):
            if not re.search(s, l) or l.lstrip().startswith(('return', '//', '#include')): continue
            end = i
            if path.endswith('.py') and re.match(r'^\s*(def|class) ', l):
                indent = len(l) - len(l.lstrip())
                while end + 1 < len(lines) and (not lines[end + 1].strip() or len(lines[end + 1]) - len(lines[end + 1].lstrip()) > indent): end += 1
            else:
                depth = 0; opened = False
                for end in range(i, len(lines)):
                    text = re.sub(r'"[^"]*"|\'[^\']\'', '', lines[end].split('//')[0]); depth += text.count('{') + text.count('(') - text.count('}') - text.count(')'); opened |= '{' in text
                    if depth <= 0 and (opened or ';' in text or path.endswith('.py')) and not lines[end].endswith('\\'): break
            while end > i and not lines[end].strip(): end -= 1
            while i and lines[i - 1].strip().startswith('//') and not re.match(r'^\s*// ----', lines[i - 1]): i -= 1
            return i, end, lines
    return None

for doc in sorted(glob.glob(ROOT + '/**/*.md', recursive=True)):
    text = old = open(doc, encoding='utf-8').read(); here = os.path.dirname(doc); say = lambda m: print(f'{os.path.relpath(doc, ROOT)}: {m}')

    def link(m):
        global faults
        name, path = m[1], m[2]; full = os.path.normpath(os.path.join(here, path)); d = os.path.isfile(full) and definition(full, name.split('(')[0].strip())
        if not d: say(f'there is no `{name}` in {path}'); faults += 1; return m[0]
        want = f'[`{name}`]({path}#L{d[0] + 1}-L{d[1] + 1})'
        if want != m[0] and not fix: say(f'`{name}` has moved in {path}'); faults += 1
        return want if fix else m[0]
    text = re.sub(r'\[`([^`]+)`\]\(([^)#\s]+\.(?:h|cpp|c|py|sh))#L[\d\-L]*\)', link, text)

    def block(m):
        global faults
        full = os.path.normpath(os.path.join(here, m[1])); d = os.path.isfile(full) and definition(full, m[2])
        if not d: say(f'there is no {m[2]} in {m[1]} to copy'); faults += 1; return m[0]
        body = d[2][d[0]:d[1] + 1]; cut = min(len(l) - len(l.lstrip()) for l in body if l.strip()); lang = {'py': 'python', 'sh': 'bash'}.get(m[1].rsplit('.', 1)[1], 'cpp')
        if body[0].startswith('shader '): lang = 'c'; body = [l.replace('{{', '{').replace('}}', '}').replace("}'''", '}') for l in body]      # OSL, held in a Python string
        want = f'<!-- code: {m[1]} {m[2]} -->\n```{lang}\n' + '\n'.join(l[cut:] for l in body) + '\n```'
        if want != m[0] and not fix: say(f'the copy of {m[2]} from {m[1]} is out of date'); faults += 1
        return want if fix else m[0]
    text = re.sub(r'<!-- code: (\S+) (\S+) -->\n```\w*\n.*?\n?```', block, text, flags=re.S)

    for target in re.findall(r'\]\((?!https?:|#|mailto:)([^)#\s]+)', re.sub(r'```.*?```', '', text, flags=re.S)):
        if not os.path.exists(os.path.join(here, target)): say(f'dead link: {target}'); faults += 1
    if text != old: open(doc, 'w', encoding='utf-8').write(text); say('rewritten')
print('docs and code agree' if not faults else f'{faults} faults'); sys.exit(bool(faults))
