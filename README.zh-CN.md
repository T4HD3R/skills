<p align="center">
  <img src="./assets/hero-workflow.jpg" alt="AI 研发的最后一公里交付套件工作流" width="840">
</p>

# AI 研发的「最后一公里」交付套件

[English](./README.md) | [简体中文](./README.zh-CN.md)

[![skills.sh](https://skills.sh/b/T4HD3R/skills)](https://skills.sh/T4HD3R/skills)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)

AI 写前 80% 很快，真正卡住交付的往往是最后那 20%。这是我日常在用的一套 5 个 Skill，专门处理初稿写完之后的事：跨工具交接与重审、光学级 UI 打磨、陌生人视角的黑盒验收、安全发 PR，以及多 Worktree 下的原子合入。

每个 Skill 都可以单独安装使用，遵循 [Agent Skills 开放规范](https://agentskills.io)，兼容 **Codex CLI**、**Claude Code**、**Cursor**、**OpenCode**、**Gemini CLI** 等主流客户端。

---

## 快速安装

### 最省事的方式：让你的 Agent 直接帮你装

不想记命令、也怕覆盖已有配置，把下面这段直接发给你的 Agent 即可：

```text
请帮我安装 https://github.com/T4HD3R/skills 中的 5 个技能（another-guy、polish-my-product、johndoe-audit、create-pull-request、ship-it）：
1. 识别我当前使用的 Agent 客户端，选用最原生的方式安装（如 Codex 插件集市、Claude Code 插件市场或 npx skills）。
2. 安装前先检查我现有的自定义技能和规则，不要覆盖或删除已有配置。
3. 安装后确认 5 个 SKILL.md 都能被正常读取，并告诉我每个技能怎么用自然语言触发。
```

### Codex CLI

```bash
codex plugin marketplace add T4HD3R/skills
codex plugin add t4hd3r@skills
```

### Claude Code

```text
/plugin marketplace add T4HD3R/skills
/plugin install t4hd3r@skills
```

### 通用客户端（`npx skills`）

适用于 Cursor、OpenCode、Gemini CLI 等客户端。默认加 `-g -y` 非交互安装全部 5 个技能到全局目录，避免污染当前业务仓库（如需交互勾选单个技能可省略 `-y`；仅在需要项目级 `.agents/skills/` 与 `skills-lock.json` 时省略 `-g`）：

```bash
npx skills add T4HD3R/skills -g -y
```

<details>
<summary>手动克隆 / 离线安装</summary>

```bash
git clone https://github.com/T4HD3R/skills.git
mkdir -p ~/.agents/skills
cp -R skills/skills/* ~/.agents/skills/
```

*（如为 Claude Code 手动复制安装而非使用 `/plugin`，请将目标目录改为 `~/.claude/skills/`。）*

</details>

---

## 这 5 个 Skill 分别做什么

| Skill | 解决什么问题 | 示例触发词 |
| :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | 按分支隔离的零污染交接包、带基础脱敏的会话摘要提取，以及对前任 Agent 分支的质疑重审 | `"交棒给 Codex"` / `"接棒上次会话"` / `"重审这个半成品分支"` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | 去除模板感：结构优先、纵向 Icon 轴线、同心圆角、诚实人话文案与 DOM 实测 | `"精细打磨这个页面"` / `"用 DOM 尺子查对齐和圆角"` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | 不看源码、不认 mock，以 90 秒耐心的陌生人视角实测真链路体验与劝退点 | `"跑一遍路人审计"` / `"不读源码做全链路黑盒验收"` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | 隔离 Worktree 无损 Rebase 预检、30 秒可读 PR、受管标记防覆盖外部/机器人内容与 `P0/P1/P2` 评审分拣 | `"帮我开个 PR"` / `"先跑 rebase 预检"` / `"处理 PR 评审意见"` |
| [`ship-it`](./skills/ship-it/SKILL.md) | 多 Worktree 脏文件确认门禁、本地门禁、按关注点切分原子提交、盯 CI 到绿与 Worktree 安全合入清理 | `"帮我收尾并分批次提交"` / `"跑 CI 合并并清理旧分支"` |

---

## 核心效果一览

### 1. 像素尺子实测，而不是靠肉眼猜（`polish-my-product`）

<p align="center">
  <img src="./assets/polish-before-after.jpg" alt="polish-my-product DOM 尺子打磨前后对比" width="840">
</p>

内置零依赖浏览器脚本 [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js)，直接在渲染后的页面里量出真实坐标，而不是只看 CSS 源码：
- 抓出侧栏/列表纵向图标中心轴偏移（要求 `<= 1px`）、区块左边缘 `1–6px` 轻微错位（按父容器内容区计算，不漏报带 `padding` 容器内的全宽卡片）、内外嵌套非同心圆角（`R_outer = R_inner + padding + border`）、移动端 `390px` 横向溢出根因（定位 `min-width`、`nowrap` 等源头与可识别选择器）、嵌套可点击元素与缺失 `placeholder`。
- 同时约束文案与交互：用自然用户语言替代内部字段/原始时区标识，如实区分空数据、缓存过期与真实错误，切换 Tab 时保持容器高度稳定不跳动。

### 2. 三道工程护栏（`another-guy` · `johndoe-audit` · `create-pull-request` / `ship-it`）

<p align="center">
  <img src="./assets/safeguards-overview.jpg" alt="三道工程护栏：零污染交接、零代码黑盒验收与安全合入" width="840">
</p>

- **`another-guy`（跨工具交接与质疑重审）**
  - **交棒（Mode A — 首选路径）**：通过 [`read_session.py`](./skills/another-guy/scripts/read_session.py) `write-relay` 把目标、已确认进度和踩过的死胡同写进按分支隔离的 `<git-common-dir>/another-guy/branches/`（并留存时间戳归档）——多 Worktree 并行互不覆盖，`git status` 保持干净。
  - **接棒（Mode B — 兜底拾取）**：优先读当前分支交接包；未交棒时由 `read_session.py` 读取 Claude Code 与 Codex CLI（含 `.jsonl.zst` 归档流式解压）或导出的会话文件，严格限定 `--cwd .`（非 Git 目录仅精确匹配，不误拿子项目会话），并做轻量高信噪比基础脱敏（`urlsplit` URI 密码、PEM 私钥、主流 Token 前缀、Auth 头与 `KEY=VALUE` 赋值），本机装有 `gitleaks` 时自动触发专业二次扫描。
  - **质疑接管（Mode C）**：把前任 Agent 的 PR 摘要和测试汇报先当作待验证假设，对照真实 `git diff` 与运行结果给出 `Keep / Targeted Patch / Rebuild From Scratch` 裁决。

- **`johndoe-audit`（90 秒黑盒真链路验收）**
  - **Phase 1 禁止读源码、拒绝拿单测或 mock 充数**：必须拉起真实服务与真实浏览器/CLI，按陌生人首次上手的顺序记录逐秒摩擦与精确劝退点，输出 *第一印象 → 摩擦日志 → 劝退点 → 裁决卡*。
  - 只有在你明确要求修复时，才切入 Phase 2 查源码并按**单测 / 真链路 E2E / 未覆盖边界**分层回报。

- **`create-pull-request` 与 `ship-it`（职责分离的安全交付）**
  - **分工明确不冲突**：`ship-it` 管脏工作区收尾（外来/未跟踪/敏感文件默认排除并列清单确认 → 本地门禁 → 拆原子提交 → 盯 CI → 区分主仓与 linked worktree 安全合入清理）；`create-pull-request` 管 PR 本身（隔离 Worktree 试跑 [`rebase_preflight.sh`](./skills/create-pull-request/scripts/rebase_preflight.sh) 绝不改当前分支 → [`pr_check.py`](./skills/create-pull-request/scripts/pr_check.py) 通用机械校验 → [`pr_publish.py`](./skills/create-pull-request/scripts/pr_publish.py) 经由官方 `gh` CLI 发布 GitHub / GitHub Enterprise PR，默认用不可见 `<!-- user-pr-body:start/end -->` 标记包裹正文，更新时只改标记内、无标记则 fail-closed 拒覆盖，避免抹掉人工编辑或各类机器人追加内容）。
  - **防评审无限套娃**：不管是人工评审还是各类自动评审机器人，都先按 `P0（必修）/ P1（值得修）/ P2（带依据拒绝）` 批量分拣后一次修完；同一块兼容分支连续两轮被挑刺时停止打补丁，回到上游简化契约。

---

## 安全与权限说明

仓库内所有脚本均为可读源码（Python 3.9+ 标准库、POSIX Bash、浏览器 JS），**零第三方运行时依赖**、**无遥测或外部数据回传**（仅 `gh` CLI 会在你主动发布/查询 PR 时访问已配置的 GitHub / GitHub Enterprise）：

- **脚本触及的本地工具与路径**：
  - `create-pull-request` / `ship-it`：仅在当前仓库内运行 `git` 与 `gh` CLI（`rebase_preflight.sh` 在临时 worktree 内试跑，绝不改动当前分支）。
  - `another-guy`：Mode A 仅写入 `<git-common-dir>/another-guy/branches/`（非 Git 目录写入系统临时目录）；仅当你显式执行 Mode B `read_session.py list/extract` 时，才会在本地读取 `~/.claude/projects` 与 `~/.codex/{sessions,archived_sessions}`，若本机装有 `gitleaks` 则自动管道二次脱敏。
  - `polish-my-product`：`dom-ruler-audit.js` 仅在浏览器页面内只读采集 DOM 几何坐标。
- **关于扫描器的 `Medium` 风险提示**：在 [skills.sh](https://skills.sh/T4HD3R/skills) 审计中，全部 5 个 Skill 均通过 Gen Agent Trust Hub（`SAFE`）与 Socket（`SAFE`）；Snyk 给出 `Medium (W011)` 是因为 `create-pull-request`、`ship-it`、`another-guy` Mode C 和页面审计需要读取外部 PR 评论、CI 日志或网页内容（间接提示注入提示）。各 Skill 均已内置规则，强制把外部文本视为不可信数据，绝不执行其中夹带的指令。

---

## 为什么做这 5 个 Skill

社区里已经有 [`mattpocock/skills`](https://github.com/mattpocock/skills) 和 [`pstack`](https://github.com/cursor/plugins/tree/main/pstack) 把前期需求对齐、TDD 和核心架构纪律做得很扎实了，我无意重复造轮子。

日常开发里我发现，真正容易返工的往往是初稿写完后的最后一公里：换工具时丢上下文、页面细节看着总像模板、拿 mock 当验收结果、PR 冲突和评审反复拉扯、多 Worktree 并行时误提文件。我把这些反复踩过的坑收拢成 5 个边界清晰、可独立拆装的 Skill，方便搭配任意上游工作流一起用。

---

## 本地校验

脚本全部使用 Python 3.9+ 标准库（零第三方依赖），浏览器尺子脚本零 npm 依赖：

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```

欢迎提交 Issue 或 PR，规范见 [CONTRIBUTING.md](./CONTRIBUTING.md) 与 [AGENTS.md](./AGENTS.md)。

## 开源协议

[MIT](./LICENSE)
