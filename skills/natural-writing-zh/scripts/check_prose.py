#!/usr/bin/env python3
"""按《自然语言写作规则》做机械筛查。只用标准库，无需安装。

    python3 scripts/check_prose.py 稿子.md              # 报告，退出码 0
    python3 scripts/check_prose.py --strict 稿子.md     # 有 error 级命中时退出码 1
    python3 scripts/check_prose.py --include-quotes x.md # 连 > 引文行一起查
    python3 scripts/check_prose.py --json 稿子.md       # 输出 JSON

脚本只找可疑位置，判断仍要人工做。规则 14 的对举、规则 21 的防御句都靠意思认，
正则只能圈出候选。命中的每条都要回到 references/writing-rules.md 对照原文判断，
误报和确证都要在汇报里说清。
"""
import argparse
import json
import re
import sys
from pathlib import Path

# 规则 22⑥ 的禁用词，外加规则 22⑤ 的对照连接词。
BANNED_WORDS = [
    (r'是为了|就是为了|是要让', '规则 22⑥ 禁用词'),
    (r'在于', '规则 22⑥ 禁用词'),
    (r'难在|难就难在', '规则 22⑥ 禁用词'),
    (r'(?<![需不])要看', '规则 22⑥ 禁用词'),
    (r'还要看|取决于|看的是|算的是', '规则 22⑥ 禁用词'),
    (r'是两回事|是完全不同', '规则 22⑥ 禁用词'),
    (r'之所以', '规则 22⑥ 禁用词'),
    (r'由[^，。；]{1,20}?决定', '规则 22⑥ 禁用词'),
    (r'视[^，。；]{1,20}?而定', '规则 22⑥ 禁用词'),
    (r'受[^，。；]{1,20}?左右', '规则 22⑥ 禁用词'),
    (r'关键看|主要看', '规则 22⑥ 禁用词'),
    (r'前者|后者|其一|其二', '规则 22⑤ 禁用词'),
    (r'一方面|另一方面|一条是|另一条是', '规则 22⑤ 禁用词'),
    (r'前一种|后一种|前一项|后一项', '规则 22⑤ 禁用词'),
    (r'(?<![\u4e00-\u9fa5，、])反过来', '规则 22⑤ 禁用词'),
]

# 禁用结构与常见违规句式。
STRUCTURES = [
    (r'不是[^，。；！？]{1,30}?[，]?\s*而是', '规则 22① "不是……而是……"'),
    (r'并非[^，。；！？]{1,30}?[，]?\s*而是', '规则 22① "并非……而是……"'),
    (r'与其说[^，。；]{1,30}?[，]?\s*不如说', '规则 22① "与其说……不如说……"'),
    (r'是[^，。；]{1,30}?[，]\s*不是', '规则 22① "是……，不是……"'),
    (r'[，]\s*(是因为|正因为|就是因为|原因是|原因在于|难就难在)', '规则 22⑥ "结果，是因为原因"式'),
    (r'不能说明|不意味着|不代表|不等于|不能证明|不表示', '规则 22③ 否定推论句'),
    (r'并不说明|说明不了|推不出|不足以证明|并不能说明', '规则 22③ 否定推论句'),
    (r'(?<![规原细准否法正总税章守通])则(?![的])', '规则 22④ "A……，B 则……"式对举候选（按意思判断）'),
    (r'[，][^，。；]{2,25}却[^，。；]{0,25}[。；]', '规则 14 对举候选（两半各说一种情形，换了连接词也算）'),
    (r'如何[^。；]{0,40}?[，；][^。；]{0,40}?如何', '规则 14 对举候选（两半同构）'),
    (r'有的[^。；]{1,40}?[，]\s*有的', '规则 22⑤ "有的……，有的……"'),
    (r'对[^。；，]{1,15}来说[^。；]{1,40}?[；，][^。；]{0,20}?对[^。；，]{1,15}来说', '规则 22⑤ "对 X 来说……；对 Y 来说……"'),
]

# 防御句的典型开头，规则 21。只有一种改法：整句删除。
DEFENSIVE = [
    '需要说明的是', '值得一提的是', '需要指出的是', '必须指出', '应当说明',
    '本节仅', '本文仅', '仅讨论', '不在本文', '另当别论', '不排除',
    '具体还需结合', '还需结合实际情况', '这里说的', '所谓',
    '别把', '不要把', '无须等到', '不必等到', '当然也', '也不失为',
]

# 表示转折的"还"族，规则 1。命中后要人工确认是转折义。
TURN_HAI = [
    r'还得', r'还要', r'还需', r'还须', r'还应', r'还需要',
    r'仍需', r'仍要', r'仍得', r'仍然需要', r'依然要', r'依然需要',
    r'还是得', r'照样要', r'照样得', r'依旧要', r'照旧要',
]

CLOSING_CLICHE = [
    r'只是开了?个?头', r'才刚(刚)?开始', r'任重(而)?道远', r'只是第一步',
    r'跨过了?(第一道)?门槛', r'来日方长', r'且行且珍惜',
]

INLINE_CODE = re.compile(r'`[^`\n]*`')
HEADING = re.compile(r'^(#{1,6})\s+(.*)$')
TABLE_SEP = re.compile(r'^\s*\|?[\s:|-]+\|[\s:|-]*$')


def build_patterns():
    patterns = []
    for pattern, label in BANNED_WORDS + STRUCTURES:
        patterns.append(('error', label, re.compile(pattern)))
    for word in DEFENSIVE:
        patterns.append(('error', '规则 21 防御句候选', re.compile(re.escape(word))))
    for pattern in TURN_HAI:
        patterns.append(('warn', '规则 1 转折义"还"族，确认是否转折', re.compile(pattern)))
    for pattern in CLOSING_CLICHE:
        patterns.append(('warn', '规则 15 格言式收尾候选', re.compile(pattern)))
    return patterns


PATTERNS = build_patterns()


def strip_markup(line):
    """把行内代码和链接地址换成等长空白，保留字符下标。"""
    def blank(match):
        return re.sub(r'[^\n]', ' ', match.group(0))

    line = INLINE_CODE.sub(blank, line)
    line = re.sub(r'\]\([^)\n]*\)', lambda m: ']' + ' ' * (len(m.group(0)) - 1), line)
    return line


def iter_blocks(text, include_quotes):
    """按段切分，去掉围栏代码、frontmatter 和引文行。返回 (行号, 行文本, 段尾标记)。"""
    lines = text.splitlines()
    start = 0
    if lines and lines[0].strip() == '---':
        for index in range(1, len(lines)):
            if lines[index].strip() == '---':
                start = index + 1
                break
    in_fence = False
    paused = False
    current_para = []
    for index in range(start, len(lines)):
        raw = lines[index]
        if raw.lstrip().startswith('```') or raw.lstrip().startswith('~~~'):
            in_fence = not in_fence
            if current_para:
                yield current_para
            current_para = []
            continue
        if in_fence:
            continue
        lowered = raw.lower()
        if 'prose-check: off' in lowered:
            paused = True
            if current_para:
                yield current_para
            current_para = []
            continue
        if 'prose-check: on' in lowered:
            paused = False
            continue
        if paused:
            continue
        if 'prose-check: ignore' in lowered:
            continue
        stripped = raw.strip()
        if not stripped or TABLE_SEP.match(raw):
            if current_para:
                yield current_para
            current_para = []
            continue
        if stripped.startswith('>') or stripped.startswith('<!--'):
            if current_para:
                yield current_para
            current_para = []
            if include_quotes and stripped.startswith('>'):
                current_para = [(index + 1, stripped.lstrip('> '), False)]
                yield current_para
                current_para = []
            continue
        current_para.append((index + 1, strip_markup(stripped), False))
    if current_para:
        yield current_para


def check_heading(lineno, text):
    hits = []
    body = text.lstrip('#').strip()
    if re.search(r'[，。；：]', body) or re.search(r'(要|会|应当|应该|可以|需要)$', body):
        hits.append(('warn', '规则 15 小标题疑为句子或含标点', lineno, 1, body))
    if re.search(r'(机制|耦合|维度|路径|范式|赋能|闭环|抓手|底层逻辑)', body):
        hits.append(('warn', '规则 15 小标题疑为自造压缩词', lineno, 1, body))
    return hits


def check_sentence_shape(lineno, sentence):
    """规则 6、7 的启发式检查：谓语前过长、主谓之间加逗号。"""
    hits = []
    first_comma = sentence.find('，')
    if first_comma >= 26:
        hits.append(('warn', '规则 6 第一处逗号在 26 字之后，查主干是否拖到句尾', lineno, 1, sentence[:20] + '……'))
    m = re.search(r'[^，。；：！？]{5,}[，]\s*(是(?!说|否)|就|也|都|还|往往|常常|通常|均|皆)', sentence)
    if m:
        hits.append(('warn', '规则 7 疑在主谓或动宾之间加逗号', lineno, m.start(), m.group(0)))
    return hits


def check_text(text, include_quotes=False):
    hits = []
    for para in iter_blocks(text, include_quotes):
        last_index = len(para) - 1
        for position, (lineno, line, _) in enumerate(para):
            heading = HEADING.match(line)
            if heading:
                hits.extend(check_heading(lineno, line))
                continue
            for level, label, pattern in PATTERNS:
                for match in pattern.finditer(line):
                    hits.append((level, label, lineno, match.start() + 1, match.group(0).strip()))
            listy = re.match(r'^(-|\*|\d+\.|\|)\s', line)
            for sentence in re.split(r'(?<=[。！？])', line):
                if sentence.strip() and not listy:
                    hits.extend(check_sentence_shape(lineno, sentence.strip()))
            # 段尾句单独过规则 15 的删除检查。
            if position == last_index:
                tail = line.strip()
                if re.search(r'[，；][^，。；]{4,16}[，]\s*[^，。；]{4,16}[。！？]?$', tail) and \
                        re.search(r'(却|但|只有|才|少|多|不如|未必|往往|反而)', tail):
                    hits.append(('warn', '规则 15 段尾句疑似对仗或得失对比', lineno, 1, tail[-24:]))
    return sorted(hits, key=lambda item: (item[2], item[3], item[1]))


def report(paths, include_quotes, as_json, strict):
    all_hits = []
    counts = {'error': 0, 'warn': 0}
    for path in paths:
        file = Path(path)
        text = file.read_text(encoding='utf-8')
        hits = check_text(text, include_quotes)
        all_hits.append((str(file), hits))
        for level, _, _, _, _ in hits:
            counts[level] += 1

    if as_json:
        payload = {
            'files': [
                {
                    'path': name,
                    'hits': [
                        {'level': level, 'rule': rule, 'line': line, 'col': col, 'text': snippet}
                        for level, rule, line, col, snippet in hits
                    ],
                }
                for name, hits in all_hits
            ],
            'counts': counts,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for name, hits in all_hits:
            if not hits:
                print('{}: 机械筛查没有命中。仍需对着 24 条人工过一遍。'.format(name))
                continue
            print('{}: {} 处候选'.format(name, len(hits)))
            for level, rule, line, col, snippet in hits:
                print('  {}:{}:{}  [{}] {}  ← {}'.format(
                    name, line, col, 'error' if level == 'error' else 'warn ', rule, snippet))
        print('\n合计 error {} 处、warn {} 处。'.format(counts['error'], counts['warn']))
        print('正则只圈候选：对举（14）、防御句（21）、转折"还"（1）要回到规则原文逐句判断，')
        print('误报和确证都写进汇报。')

    if strict and counts['error']:
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description='按《自然语言写作规则》筛查中文文稿。')
    parser.add_argument('paths', nargs='+', help='要检查的文本或 Markdown 文件')
    parser.add_argument('--strict', action='store_true', help='有 error 级命中时退出码 1')
    parser.add_argument('--include-quotes', action='store_true', help='把 > 引文行也查一遍')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    args = parser.parse_args()
    missing = [p for p in args.paths if not Path(p).is_file()]
    if missing:
        print('找不到文件: {}'.format(', '.join(missing)), file=sys.stderr)
        return 2
    return report(args.paths, args.include_quotes, args.json, args.strict)


if __name__ == '__main__':
    sys.exit(main())
