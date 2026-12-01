# natural-writing-zh

中文说明性文字的写作规则，做成一个 Agent Skill：24 条规则、一份交稿检查清单、一个机械筛查脚本。

规则针对的是给人读的汇报、教材、讲义、讲稿、论文、报告和技术文档。目标是读者按正常速度读一遍，每句都能读懂，不用回读、拆句或问人。

## 它管什么

- **句子**：功能词、情态强度、条件句对齐、省主语、首次出现的词、主干长度、逗号与句号、拟人、万能动词、同物同词、链式推演。
- **句与段**：句间关系要标出、提醒要带后果、一个意思不拆成两半并列、段落和标题不硬写。
- **不写什么**：防御句、七类禁用句式、"还得/还要"式的假转折。
- **改写已有文稿**：先复述再重写，只改语言不改排版。

规则只用来检查。不为通过检查套固定结构，也不为躲开模板删掉有用的句子。

## 安装

用 [skills CLI](https://github.com/vercel-labs/skills)：

```sh
npx skills add QingZhou-YangHY/natural-writing-zh --skill natural-writing-zh
```

装到 `.agents/skills/natural-writing-zh`，Pi、Codex、Cursor、Copilot 这类通用位置直接可用，Claude Code 会建一份符号链接，来源 commit 记进 `skills-lock.json`。之后用 `npx skills update` 升级。

想锁具体版本，或者装进 Pi 自己的包管理：

```bash
pi install git:github.com/QingZhou-YangHY/natural-writing-zh@v0.1.0
```

装到本机的 pi 和 codex，克隆之后跑一次脚本：

```bash
git clone https://github.com/QingZhou-YangHY/natural-writing-zh
cd natural-writing-zh && ./install.sh
```

脚本把技能软链进两个位置：pi 读 `~/.agents/skills`，codex 读 `~/.codex/skills`（Pi 1.7.0、Codex CLI 0.164 及以上都验证过）。两处放的是软链，之后 `git pull` 就完成升级。不支持软链的环境用 `./install.sh --copy`，卸载用 `./install.sh --uninstall`。

`/reload` 之后生效，`/skill:natural-writing-zh <文本>` 强制加载。其他 Agent Skills 实现把 `skills/natural-writing-zh/` 整个目录拷进去即可，脚本只用 Python 3 标准库。

## 结构

```
skills/natural-writing-zh/
├── SKILL.md                      # 六处高频硬伤、逐句检查、禁用句式、交稿流程
├── references/
│   ├── writing-rules.md          # 24 条规则全文，正误例句都在
│   └── checklist.md              # 可勾选的逐条检查清单和汇报模板
└── scripts/
    └── check_prose.py            # 机械筛查：禁用词、禁用结构、防御句候选
tools/check_skill.py              # 发布前校验仓库结构
```

`SKILL.md` 只放判断和流程，拿不准时回到 `references/writing-rules.md` 看原文例句。

## 机械筛查

```bash
python3 skills/natural-writing-zh/scripts/check_prose.py 稿子.md
python3 skills/natural-writing-zh/scripts/check_prose.py --strict 稿子.md   # 有 error 级命中时退出码 1
python3 skills/natural-writing-zh/scripts/check_prose.py --json 稿子.md
```

脚本默认跳过围栏代码、行内代码和 `>` 引文行（引文、报错信息不属于本规则的管辖范围）。稿子里要引用禁用写法时，用行内注释关掉那一行或那一段：

```markdown
这句话演示 <!-- prose-check: ignore -->

<!-- prose-check: off -->
这一段整个不查。
<!-- prose-check: on -->
```

它只圈候选。规则 14 的对举、规则 21 的防御句都得按意思判断，正则认不出来；命中的每一条都要回原文对照，误报和确证一并写进汇报。清单类文档（比如规则正文自己的禁用词表）会大面积命中，属于误报。

## 改它

```bash
python3 tools/check_skill.py   # 校验 frontmatter、相对链接、1–24 条是否齐全
```

规则编号是引用锚点，`SKILL.md`、`checklist.md` 和脚本里的"规则 14""规则 21"都按它指路。改措辞时保持编号不变；真要加条目，挂在对应小节末尾往下顺延，并同步改引用。

改完跑一遍两个脚本，再拿 `references/writing-rules.md` 里的 ✗ 例句当回归样本：

```bash
python3 skills/natural-writing-zh/scripts/check_prose.py --include-quotes skills/natural-writing-zh/references/writing-rules.md
```

## 发版

就是打一个 tag：

```bash
git tag -a v0.1.0 -m "v0.1.0: 24 条规则、检查清单、机械筛查"
git push origin main --follow-tags
```

仓库没发 npm。两种锁版本的方式：`pi install git:...@v0.1.0` 按 tag 锁，`npx skills add` 按 `skills-lock.json` 里记的 commit 锁。

- patch：措辞修正、例子调整，条目和编号不变。
- minor：新增条目或新增参考文件。
- major：调整编号或重排结构，会打断别处的引用。

## 许可

MIT。规则正文来自项目作者整理的《自然语言写作规则》。
