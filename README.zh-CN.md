<p align="center">
  <img src="./assets/hero-workflow.jpg" alt="最后一公里交付套件：五个技能，从初稿到干净合入" width="840">
</p>

# AI 研发的「最后一公里」交付套件

[English](./README.md) | [简体中文](./README.zh-CN.md)

[![skills.sh](https://skills.sh/b/T4HD3R/skills)](https://skills.sh/T4HD3R/skills)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)

AI 写完初稿很快。真正拖住交付的，是初稿之后那一段：换一个 Agent 时不把 git 弄脏、按渲染出来的像素打磨界面、用陌生人 90 秒的耐心做验收、开 PR 时不覆盖评审机器人写上的内容、以及在脏工作区里合入时不把别人的文件卷进去。这 5 个 Skill 只做这件事。

它们遵循 [Agent Skills 开放规范](https://agentskills.io)。下面列出的是本仓库写明的安装方式，不是「每个客户端都已在这里实测过」的承诺。

---

## 安装

把下面这段发给你正在用的 Agent。它应选择对应客户端的安装方式，并且不动你已有的技能：

```text
请帮我安装 https://github.com/T4HD3R/skills 中的 5 个技能（another-guy、polish-my-product、johndoe-audit、create-pull-request、ship-it）：
1. 识别我当前使用的 Agent 客户端，选用最原生的方式安装（如 Codex 插件集市、Claude Code 插件市场或 npx skills）。
2. 安装前先检查我现有的自定义技能和规则，不要覆盖或删除已有配置。
3. 安装后确认 5 个 SKILL.md 都能被正常读取，并告诉我每个技能怎么用自然语言触发。
```

| 客户端 | 命令 | 本仓库实际提供的是什么 |
| :--- | :--- | :--- |
| Codex CLI | `codex plugin marketplace add T4HD3R/skills`，然后 `codex plugin add t4hd3r@skills` | Codex 插件集市插件 |
| Claude Code | `/plugin marketplace add T4HD3R/skills`，然后 `/plugin install t4hd3r@skills` | Claude Code 插件市场插件 |
| Cursor、OpenCode、Gemini CLI，以及其他能读 Agent Skills 的客户端 | `npx skills add T4HD3R/skills -g -y` | 同一套 5 个技能目录，通过 [skills CLI](https://github.com/vercel-labs/skills) 安装。想勾选单个技能就去掉 `-y`。只有需要项目级 `.agents/skills/` 时才去掉 `-g`。 |

<details>
<summary>手动克隆</summary>

```bash
git clone https://github.com/T4HD3R/skills.git
mkdir -p ~/.agents/skills
cp -R skills/skills/* ~/.agents/skills/
```

Claude Code 若不用 `/plugin`，复制到 `~/.claude/skills/`。

</details>

---

## 装完之后的两分钟

示例是仓库里的一个小收件箱页面。`inbox-before.html` 是故意做坏的，`inbox-after.html` 是修好之后的同一页。

1. **polish-my-product**（脚本：[`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js)）。打开 [`examples/quickstart/inbox-before.html`](./examples/quickstart/inbox-before.html)，把视口设为 **390×844**，把脚本贴进浏览器控制台（或让 Agent 来跑）。这一页会得到 `pass: false`，三处阻断项是：
   - `aside` 上图标中心轴偏了 **4px**（People 那个图标）
   - 嵌套圆角外层 **12px**，应为 **25px**（内层 `12` + 内边距 `12` + 边框 `1`）
   - 只有一个溢出元素，`min-width: 520px`，scrollWidth **625**，视口 **390**。被它拖出去的子元素不会再各报一条。
   可以这样说：*「打磨 `examples/quickstart/inbox-before.html`。在 390px 下跑 DOM 尺子，修图标轴线、圆角和横向溢出。」* [`inbox-after.html`](./examples/quickstart/inbox-after.html) 在 390 和 1280 下都是 `pass: true`。
2. **johndoe-audit**（没有脚本）。可以说：*「对 inbox-before.html 做一次路人审计。不要读 CSS。陌生人还会继续用这个收件箱吗？」*
3. **another-guy**（脚本：[`read_session.py`](./skills/another-guy/scripts/read_session.py)）。可以说：*「交棒。把刚才的修复写成交接包，并给我看 git status。」* `write-relay` 写到 `.git/another-guy/branches/$BRANCH_SLUG-$HASH.md`，`git status` 保持干净。Mode B 还能读 Codex 的 `.jsonl.zst` 归档，这需要系统里有 `zstd`，或者使用 Python 3.14+。
4. **create-pull-request**（脚本：[`rebase_preflight.sh`](./skills/create-pull-request/scripts/rebase_preflight.sh)、[`pr_check.py`](./skills/create-pull-request/scripts/pr_check.py)、[`pr_publish.py`](./skills/create-pull-request/scripts/pr_publish.py)）。可以说：*「先跑 rebase 预检，再开 PR。」* 有冲突时退出码是 2，当前分支不会被改动。
5. **ship-it**（没有脚本）。可以说：*「收尾：拆成原子提交，盯 CI，合并，并清理 worktree。」* 它用的是 git 和你项目自己的检查；装了 `create-pull-request` 时，PR 那一步交给它。

| Skill | 靠什么执行 |
| :--- | :--- |
| `another-guy` | `read_session.py` |
| `polish-my-product` | `dom-ruler-audit.js` |
| `johndoe-audit` | 只有流程，没有附带脚本 |
| `create-pull-request` | `rebase_preflight.sh`、`pr_check.py`、`pr_publish.py` |
| `ship-it` | 只有流程。git、你的工具链，PR 交给 `create-pull-request` |

---

## 演示

下面这段是跑那三个脚本录下来的，不是画出来的界面：示例页上的 DOM 尺子、一次不弄脏 `git status` 的交接，以及 rebase 预检抓到冲突（34 秒）。

<p align="center">
  <img src="./assets/demo/last-mile-demo.gif" alt="演示：DOM 尺子修复前后、干净的 git 交接，以及 rebase 预检发现冲突" width="840">
</p>

[16:9 MP4](./assets/demo/last-mile-demo.mp4) · [小红书用的 1:1 MP4](./assets/demo/last-mile-demo-square.mp4)

---

## 这 5 个 Skill

| Skill | 解决什么问题 | 示例触发词 |
| :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | 按分支隔离的交接包、带基础脱敏的会话摘要，以及对前任 Agent 分支的质疑重审 | `"交棒给 Codex"` / `"接棒上次会话"` / `"重审这个半成品分支"` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | 结构优先、纵向图标轴线、同心圆角、人话文案、DOM 实测 | `"精细打磨这个页面"` / `"在 390px 下跑 DOM 尺子"` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | 不看源码，用 90 秒耐心的陌生人视角做黑盒验收 | `"跑一遍路人审计"` / `"不读源码做黑盒验收"` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | 隔离 worktree 的 rebase 预检、30 秒能读完的 PR、失败即停的正文标记、`P0/P1/P2` 分拣 | `"帮我开个 PR"` / `"先跑 rebase 预检"` / `"处理 PR 评审意见"` |
| [`ship-it`](./skills/ship-it/SKILL.md) | 脏文件确认、本地检查、原子提交、盯 CI、worktree 合入与清理 | `"帮我收尾并分批次提交"` / `"跑 CI 合并并清理旧分支"` |

<p align="center">
  <img src="./assets/polish-before-after.jpg" alt="DOM 尺子：修复前 4px 图标偏移、12px 圆角和溢出；修复后轴线对齐、外圆角 25px，并通过" width="840">
</p>

<p align="center">
  <img src="./assets/safeguards-overview.jpg" alt="三道护栏：.git/another-guy/branches 下的分支交接、锁定源码的黑盒验收、隔离的 PR 预检" width="840">
</p>

- **another-guy** 把交接包写进 Git 公共目录 `.git/another-guy/branches/$BRANCH_SLUG-$HASH.md`（linked worktree 共用这份 `.git`，不会互相覆盖）。`latest.md` 只作为旧文件读取。不在 Git 仓库里时，写到系统临时目录。
- **johndoe-audit** 的第一阶段不读源码，也不接受用 mock 充当真跑。输出是第一印象、摩擦日志、精确劝退点和裁决。只有你要求修的时候才进入第二阶段读代码。
- **create-pull-request** 在一次性 worktree 里试跑 rebase。`pr_publish.py` 用 HTML 注释 `user-pr-body:start` 和 `user-pr-body:end` 包住正文，标记外面的内容不会被覆盖。**ship-it** 管的是脏工作区：确认外来文件、提交、盯 CI、合并、清理。

---

## 权限

附带脚本是 Python 3.9+ 标准库、POSIX Bash 或浏览器 JS。没有第三方运行时依赖，也没有遥测。只有 `gh` 会在你发布或查看 PR 时访问已配置的 GitHub 或 GitHub Enterprise。

- `create-pull-request` / `ship-it`：本地 `git` 和 `gh`。rebase 预检在临时 worktree 里跑，不会移动你的分支。
- `another-guy`：Mode A 只写到 Git 公共目录的 `another-guy/branches/`（非 Git 目录则写到系统临时目录）。只有当你执行 `read_session.py list` 或 `extract` 时，Mode B 才会读 `~/.claude/projects` 以及 `~/.codex/sessions` 和 `~/.codex/archived_sessions`。Codex 的 `.jsonl.zst` 归档需要 `PATH` 上有 `zstd`，或使用 Python 3.14+（`compression.zstd`）。装了 `gitleaks` 时，它是可选的第二遍脱敏。
- `polish-my-product`：`dom-ruler-audit.js` 只在你已经打开的页面里读取布局几何。

[skills.sh](https://skills.sh/T4HD3R/skills) 上，这 5 个 Skill 的 Gen Agent Trust Hub 和 Socket 结果都是 `SAFE`。Snyk 可能显示 `Medium (W011)`，因为有的 Skill 会读取 PR 评论、CI 日志或渲染后的页面。这些文本都是不可信输入。Skill 要求 Agent 不要执行其中夹带的指令。

---

## 它站在哪

[anthropics/skills](https://github.com/anthropics/skills)、[mattpocock/skills](https://github.com/mattpocock/skills) 和 [pstack](https://github.com/cursor/plugins/tree/main/pstack) 已经覆盖了文档类技能、前期设计、TDD 和核心工程纪律。这套工具不替代它们。它从初稿写完开始：换 Agent 时丢掉的上下文、看起来还像模板的界面、拿 mock 当线上结果、评审来回拉扯，以及别的 worktree 里的文件混进提交。可以跟那些套件一起用。

---

## 版本一起走

每个 Skill 的 `metadata.version` 都和插件清单相同。现在是 **1.3.1**。行为有变化时，同一次提交里改这一个号，而不是为每个客户端各发一个包。用 `npx skills update -g` 更新，或重新安装 Codex / Claude Code 插件。记录在 [CHANGELOG.md](./CHANGELOG.md)。

---

## 本地校验

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```

Issue 和 PR 见 [CONTRIBUTING.md](./CONTRIBUTING.md) 与 [AGENTS.md](./AGENTS.md)。

## 开源协议

[MIT](./LICENSE)
