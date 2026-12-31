"""Check the Markdown language switch and internal file links without a network."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
files = {p for p in root.rglob('*') if p.suffix.lower() == '.md' and
         not any(k.startswith('.') or k in {'rebuild', 'node_modules'} for k in p.relative_to(root).parts)}
for page in sorted(files):
    en = page.name.endswith('.en.md')
    other = page.with_name(page.name[:-6] + '.md') if en else page.with_suffix('.en.md')
    assert other in files, (page, other)
    body = page.read_text(encoding='utf-8')
    switch = f'[{"繁體中文" if en else "English"}]({other.name})'
    assert switch in '\n'.join(body.splitlines()[:5]), (page, switch)
    for target in re.findall(r'\]\(([^)]+)\)', body):
        if target.startswith(('http://', 'https://', '#')):
            continue
        local = (page.parent / target.split('#', 1)[0]).resolve()
        assert local.is_relative_to(root) and local.exists(), (page, target)
        if local in files and local != other:
            assert local.name.endswith('.en.md') == en, (page, target)
    if not en:
        blocks = r'```sh\n(.*?)```'
        assert re.findall(blocks, body, re.S) == re.findall(blocks, other.read_text(encoding='utf-8'), re.S), page
assert files
print('PASS', len(files)//2, 'bilingual pairs, relative links, and shell examples')
