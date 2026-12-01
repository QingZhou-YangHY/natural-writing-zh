#!/usr/bin/env python3
"""发布前校验本仓库。只用标准库。

    python3 tools/check_skill.py

检查四项：frontmatter 完整、名称与目录一致、SKILL.md 里的相对链接都存在、
references/writing-rules.md 的 1–24 条齐全。改了规则正文或拆分了参考文件之后跑一遍。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = 'natural-writing-zh'
SKILL_DIR = ROOT / 'skills' / SKILL_NAME
NAME_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
LINK_RE = re.compile(r'\[[^\]\n]*\]\(([^)\n]+)\)')
MAX_SKILL_LINES = 500

errors = []


def fail(message):
    errors.append(message)


def parse_frontmatter(text):
    if not text.startswith('---\n'):
        fail('SKILL.md 开头缺 YAML frontmatter')
        return {}
    end = text.find('\n---\n', 4)
    if end == -1:
        fail('SKILL.md 的 frontmatter 没有用 --- 闭合')
        return {}
    data, key, block = {}, None, False
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        if line.startswith((' ', '\t')):
            if key:
                data[key] = (str(data.get(key, '')) + ' ' + line.strip()).strip()
            continue
        if ':' not in line:
            fail('frontmatter 有一行没有冒号: {}'.format(line.strip()))
            continue
        key, value = line.split(':', 1)
        key, value = key.strip(), value.strip()
        block = value in ('|', '>')
        data[key] = '' if block else value.strip('"')
    return data


def check_skill_md():
    path = SKILL_DIR / 'SKILL.md'
    if not path.is_file():
        fail('缺 {}'.format(path.relative_to(ROOT)))
        return
    text = path.read_text(encoding='utf-8')
    meta = parse_frontmatter(text)
    if meta.get('name') != SKILL_NAME:
        fail('frontmatter 的 name 应为 {}，实际为 {}'.format(SKILL_NAME, meta.get('name')))
    if not NAME_RE.match(SKILL_NAME):
        fail('目录名需为小写连字符格式: {}'.format(SKILL_NAME))
    description = meta.get('description', '')
    if len(description) < 40:
        fail('description 太短，触发词写清楚才有用')
    lines = text.count('\n') + 1
    if lines > MAX_SKILL_LINES:
        fail('SKILL.md 有 {} 行，超过 {} 行，细节挪到 references/'.format(lines, MAX_SKILL_LINES))
    for target in LINK_RE.findall(text):
        if target.startswith(('http://', 'https://', '#')):
            continue
        if not (SKILL_DIR / target).exists():
            fail('SKILL.md 里的相对链接指向不存在的文件: {}'.format(target))


def check_rules():
    path = SKILL_DIR / 'references' / 'writing-rules.md'
    if not path.is_file():
        fail('缺 references/writing-rules.md')
        return
    text = path.read_text(encoding='utf-8')
    numbers = set()
    for match in re.finditer(r'\*\*(\d+)\u3000', text):
        numbers.add(int(match.group(1)))
    missing = [n for n in range(1, 25) if n not in numbers]
    if missing:
        fail('writing-rules.md 缺规则编号: {}'.format(missing))
    extra = sorted(n for n in numbers if n > 24)
    if extra:
        fail('writing-rules.md 出现 24 以外的规则编号: {}'.format(extra))


def check_references():
    references = SKILL_DIR / 'references'
    for path in sorted(references.glob('*.md')):
        text = path.read_text(encoding='utf-8')
        for target in LINK_RE.findall(text):
            if target.startswith(('http://', 'https://', '#')):
                continue
            if not (path.parent / target).exists():
                fail('{} 里的相对链接指向不存在的文件: {}'.format(path.relative_to(ROOT), target))


def main():
    if not SKILL_DIR.is_dir():
        fail('缺技能目录: skills/{}'.format(SKILL_NAME))
    else:
        check_skill_md()
        check_rules()
        check_references()
    if errors:
        print('校验失败：')
        for message in errors:
            print('  - {}'.format(message))
        return 1
    print('校验通过：{} 结构完整，24 条规则齐全。'.format(SKILL_NAME))
    return 0


if __name__ == '__main__':
    sys.exit(main())
