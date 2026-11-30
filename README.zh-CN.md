# T4HD3R Agent Skills — AI 研发的「最后一公里」交付套件

[English](./README.md) | [简体中文](./README.zh-CN.md)

**AI 写前 80% 很快，但真正拖垮交付的是最后那 20%。这 5 个 Skill 专治「初稿写完之后」的一切真实痛点。**

沉淀自大量真实跨工具开发、UI 重构、线上排障与多人协同 PR 对话，开箱兼容 **OpenAI Codex CLI**、**Claude Code**、**Antigravity**、**Cursor**、**OpenCode**、**Gemini CLI** 及所有遵循 [Agent Skills 开放规范](https://agentskills.io) 的客户端。

---

## 为什么做这 5 个 Skill（以及我们不做什么）

我们无意重复造轮子。社区里已经有 [`mattpocock/skills`](https://github.com/mattpocock/skills) 和 [`poteto/pstack`](https://github.com/cursor/plugins/tree/main/pstack) 这样非常优秀的套件，把前期需求对齐、TDD 和单 Agent 架构纪律做得足够好了。

**这套技能组的定位很克制：把前人停下之后的「最后一公里」打穿**——接手另一个 Agent 写歪的分支、拿着像素尺子去 AI 味、用零代码路人视角把假测试逼出原形、让 PR Agent 停止挤牙膏式无限挑刺、在多 Worktree 并行现场稳稳合入主干。

| 套件 | 主战场 | 核心解决什么问题 |
| :--- | :--- | :--- |
| **`mattpocock/skills`** | **0 → 1 立项与 TDD** | 深度追问对齐（`/grill-me`）、拆解任务（`/implement-spec`）、测试驱动开发（`/tdd`） |
| **`poteto/pstack`** | **1 → 80 核心编码纪律** | 架构选型（`/architect`）、根因排查（`/hunt`）、反垃圾代码总控（`/poteto-mode`） |
| **`T4HD3R/skills`（本仓库）** | **80 → 100 最后一公里** | 跨工具接棒与质疑重审（`another-guy`）、像素尺子级 UI 打磨（`polish-my-product`）、90 秒路人真链路黑盒验收（`johndoe-audit`）、防挤牙膏 PR 发布（`create-pull-request`）、多 Worktree 安全收尾合入（`ship-it`） |

```mermaid
flowchart LR
    UP["上游初稿完成<br/>(mattpocock / pstack / 任意 Agent)"] --> AG["another-guy<br/>跨 Harness 接棒与质疑重审"]
    AG --> PMP["polish-my-product<br/>光学对齐、诚实文案与完整状态机"]
    PMP --> JDA["johndoe-audit<br/>90秒零代码真链路路人验收"]
    JDA -->|发现体验硬伤或假数据| AG
    JDA -->|冷启动体验过关| SI["ship-it<br/>Worktree防误提 -> 门禁 -> 原子提交"]
    SI -->|Rebase预检与发PR| CPR["create-pull-request<br/>30秒可读PR + P0/P1/P2防挤牙膏"]
    CPR -->|CI全绿合并| DONE["真正可上线"]
    SI -->|中途切换工具| AG
```

5 个 Skill 均 **100% 独立可用**，全部安装时自动串联成闭环。

---

## 全平台快速安装指南

### 方式 1：Codex CLI 原生集市（Codex 推荐）

仓库已内置并通过 `codex-cli` 实测校验的 `.agents/plugins/marketplace.json` 与 `.codex-plugin/plugin.json`：

```bash
codex plugin marketplace add T4HD3R/skills
codex plugin add t4hd3r-engineering-skills@t4hd3r-skills
```

也可以直接在 Codex 交互界面输入 `/plugins`，搜索并安装 **T4HD3R Last-Mile Skills**。

如果你只想单独把 Skill 装进 Codex（不走插件包）：

```bash
npx skills add T4HD3R/skills -a codex -g
# 或只装其中某一个 Skill：
npx skills add T4HD3R/skills --skill another-guy -a codex -g
```

### 方式 2：`npx skills` 全客户端通用安装

一条命令安装整套（按交互提示选择对应客户端）：

```bash
npx skills add T4HD3R/skills
```

或显式指定客户端（加上 `-g` 安装为全局技能，跨仓库生效）：

```bash
npx skills add T4HD3R/skills -a claude-code -g   # Claude Code
npx skills add T4HD3R/skills -a codex -g         # OpenAI Codex CLI
npx skills add T4HD3R/skills -a antigravity -g   # Antigravity
npx skills add T4HD3R/skills -a cursor -g        # Cursor
npx skills add T4HD3R/skills -a opencode -g      # OpenCode
npx skills add T4HD3R/skills -a gemini-cli -g    # Gemini CLI
```

按需单装任意 1 个 Skill：

```bash
npx skills add T4HD3R/skills --skill another-guy
npx skills add T4HD3R/skills --skill polish-my-product
npx skills add T4HD3R/skills --skill johndoe-audit
npx skills add T4HD3R/skills --skill create-pull-request
npx skills add T4HD3R/skills --skill ship-it
```

### 方式 3：Claude Code 插件市场

```text
/plugin marketplace add T4HD3R/skills
```

### 方式 4：Antigravity 插件

直接填入仓库地址 `https://github.com/T4HD3R/skills` 安装（根目录已配置 [`plugin.json`](./plugin.json) 与 `skills/`）。

### 方式 5：手动克隆 / 离线环境目录速查

```bash
git clone https://github.com/T4HD3R/skills.git
cp -R skills/skills/* ~/.agents/skills/
```

| 客户端 | 全局 Skill 目录 | 项目级目录 |
| :--- | :--- | :--- |
| **跨客户端通用标准** | `~/.agents/skills/` | `.agents/skills/` |
| **OpenAI Codex CLI** | `~/.codex/skills/` | `.agents/skills/` |
| **Claude Code** | `~/.claude/skills/` | `.claude/skills/` |
| **Antigravity** | `~/.gemini/antigravity/skills/` *（或你的 Magpie 资源库）* | `.agents/skills/` |
| **Cursor** | `~/.cursor/skills/` | `.cursor/skills/` |

### 方式 6：懒人绝招——把这段提示词直接发给你的 Agent 帮你装

懒得记命令、怕装错目录或覆盖原有配置？把下面整段话复制发给 **Codex / Claude Code / Antigravity / Cursor**：

```text
请帮我安装来自 https://github.com/T4HD3R/skills 的这套技能包：
1. 先识别我当前使用的 Agent 客户端和配置体系（例如 Codex 插件集市或 ~/.codex/skills、Claude Code 插件或 ~/.claude/skills、Antigravity 插件、或通用的 ~/.agents/skills 与 npx skills）。
2. 安装前先检查我本地已有的技能和 AGENTS.md 规则——绝对不要覆盖、删除或破坏我现有的自定义配置。
3. 使用当前客户端最原生、最干净的方式安装全部 5 个技能（another-guy、polish-my-product、johndoe-audit、create-pull-request、ship-it）。
4. 安装后核对 5 个 SKILL.md 都能被正确读取（如果本地克隆了仓库顺手跑一遍 validate_repo.py），然后告诉我每个技能现在可以直接怎么用自然语言触发。
```

---

## 实战图鉴：每个 Skill 到底解决什么痛点（含真实案例与输出切片）

下面 5 个技能的每一条规则和脚本，都来自真实项目里踩过的坑——换模型失忆、侧栏图标差 3px、拿 mock 糊弄验收、PR 机器人一推就挤 3 条牙膏、多 Worktree 并行把别人未跟踪文件提交上去。

---

### 1. [`another-guy`](./skills/another-guy/SKILL.md) — 跨工具无缝接棒、`.zst` 归档直读与「质疑接管」

> **真实痛点**：Claude 写到一半上下文爆了，切去 Codex 得重讲二十分钟前因后果；更常见的是，你让快模型写完一个 PR，越看越觉得它只治了表面症状、单测全靠 mock，现在想叫更强的模型过来**重审并接管重做**，而不是顺着它的错误继续砌砖。

- **核心能力**：
  - **Mode A（交棒）**：把任务目标、已确认事实、**已经踩过的死胡同**写进 `<git-common-dir>/another-guy/latest.md`（<= 150 行），跨 Worktree、跨客户端共享，同时让 `git status` **保持 100% 干净**。
  - **Mode B（接棒）**：哪怕上个 Agent 临走忘写交接文档，内置的 [`read_session.py`](./skills/another-guy/scripts/read_session.py) 也能直接扫描 **Claude Code**、**Codex CLI**（同时支持实时 `.jsonl` 与动辄几十 MB 的 `.jsonl.zst` 归档流式解压）和 **Antigravity** 本地对话，自动剔除系统注入模板并完成密钥脱敏，再拿 Git 实况校验它有没有「嘴上说做完、代码根本没合」。
  - **Mode C（质疑接管）**：把前任 Agent 的 PR、诊断结论和自称通过的测试**一律当成待证伪假设**。先还原用户最初真实意图，再逐条对照源码与运行实况抓出“假根因 / 过度防御 / mock 充数”，给出 **`Keep（保留）/ Targeted Patch（定点修）/ Rebuild From Scratch（推倒重来）`** 裁决。

#### 脱敏战例：拆穿前任 Agent「测试全绿」的半成品 PR

| 没用 `another-guy` 之前 | 用了 `another-guy`（Mode B + Mode C）之后 |
| :--- | :--- |
| 前任 Agent 改完结算逻辑发了 PR，宣称“单测 14/14 全绿”。人工只看摘要差点合并；切到更强模型如果直接接着改，又会被它的错误假设带偏。 | `read_session.py extract --harness codex --latest` 一键拉出脱敏会话并对比 `origin/main...HEAD`：抓到它不仅绕过了共享定价引擎、单测还全靠 stub 模拟；立刻给出 **`Rebuild From Scratch`** 裁决并从根因一次改对。 |

**真实脚本输出切片**（`python3 -B skills/another-guy/scripts/read_session.py extract --harness codex --latest --cwd .`）：

```markdown
# Cross-Harness Session Digest (codex)
- **Session ID**: `01a21b6c-cf49-7b41-a1b8-c399d81bc8eb`
- **Workspace**: `/workspace/billing-engine`
- **Source**: `~/.codex/archived_sessions/2026/11/rollout-2026-11-27-01a21b6c.jsonl.zst`

## Conversation Turns (Secret-Redacted)
### USER
PR 评审说半小时边界处的回收金额少算了，并且日志里有 [REDACTED_KEY]。先用真实数据核对，不要直接猜。

### ASSISTANT
已修改 `src/settlement/recovery.ts`，单元测试全部通过（14/14）。

## Touched Files Observed
- `src/settlement/recovery.ts`
- `tests/recovery.mock.test.ts`
```

- **直接这样喊它**：`"交棒给 Codex"` / `"接棒我上一次的 Claude 对话"` / `"重审另一个 Agent 做的这个 PR，看看根因对不对"` / `"接管半成品"`

---

### 2. [`polish-my-product`](./skills/polish-my-product/SKILL.md) — 像素尺子级光学对齐、去 AI 味与产品化文案

> **真实痛点**：AI 搭出来的页面乍一看像模像样，真用到线上到处露怯：左侧栏宽窄不一的图标中心轴肉眼就能看出在左右晃、外框和内嵌卡片用了一模一样的圆角、切换 Tab 时下面整块页面上下蹦迪、界面上直接给用户甩出“上海时间（IANA 时区直译）”“指标口径”这种内部黑话、一长段二级灰字让人根本不想看。

- **核心能力**：
  - **骨架优先 + 反破窗铁律**：先理顺信息密度、分组和视觉层级再谈换肤；严格守住项目工程规范，但**绝不被旧页面的粗糙写法拉低新界面标准**。
  - **光学尺子刚性标准**：固定 Icon 槽位让纵向中心轴偏差 `<= 1px`、内外嵌套执行同心圆角公式（`R_outer = R_inner + padding + border`）、数字列强制 `tabular-nums`、交互 Tab 切换高度零跳动。
  - **诚实、人话、可读的产品文案**：封杀技术黑话与生硬 IANA 时区词（`上海时间` -> `北京时间`，晦涩口径词 -> `指标定义`）；如实区分**缺数据**、**数据过期**和**真实错误原因**（不再含糊甩锅给“网络错误”或“不是最新状态”）；长段说明分组加粗划重点，拒绝整块淡灰糊墙。
  - **电子 DOM 尺子实测**：把 [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js) 直接注入浏览器（Playwright / Chrome DevTools MCP / ego-browser / 控制台），横跨 **4 套分辨率（1440 / 1100 / 820 / 390）与深浅色模式**自动抓像素缺陷。

#### 脱敏战例：把“AI 模板感”工作台磨成 Apple HIG 水准

| 没用 `polish-my-product` 之前 | 用了 `polish-my-product` 之后 |
| :--- | :--- |
| 侧栏菜单图标纵向中心轴漂移 `3.4px`；时间提示直白写着“上海时间”；无数据时弹窗甩锅“不是最新状态”；弹窗内嵌卡片圆角全写死 `12px`，边缘像咬合不齐的齿轮。 | 所有前导 Icon 装入统一 `20px` 居中槽（`deltaPx: 0.0`）；改为“北京时间”并区分“暂无数据 / 数据已过期 / 请求超时”；内外圆角严格同心（`24px / 12px`），390px 窄屏零横向溢出。 |

**真实脚本输出切片**（浏览器运行 [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js) 返回）：

```json
{
  "viewport": { "width": 390, "height": 844, "scrollWidth": 412, "hasHorizontalOverflow": true },
  "summary": {
    "horizontalOverflowCount": 1,
    "verticalIconAxisMismatchCount": 1,
    "leadingEdgeNearMissCount": 2,
    "nonConcentricRadiiCount": 1,
    "missingPlaceholderCount": 1,
    "missingOverscrollContainCount": 1,
    "nestedInteractiveCount": 0
  },
  "pass": false,
  "verticalIconAxes": [
    { "container": "aside.nav-rail", "itemCount": 6, "minCenterX": 26.5, "maxCenterX": 29.9, "deltaPx": 3.4 }
  ],
  "nonConcentricRadii": [
    { "parent": "div.card-shell", "child": "div.inner-badge", "outerR": 12, "innerR": 12, "pad": 12, "expectedOuterR": 24 }
  ]
}
```

- **直接这样喊它**：`"帮我精细打磨这个页面"` / `"去 AI 味、用尺子查一下对齐和圆角"` / `"优化文案可读性，把内部黑话去掉"` / `"polish my product"`

---

### 3. [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) — 只有 90 秒耐心的「路人甲」真链路黑盒验收

> **真实痛点**：让同一个 AI 去测自己刚写完的功能，它总会偷看一眼源码，然后替自己找台阶下：“哦这里卡住是因为本地走了 mock 兜底，上线就好了”。真实从 X、Hacker News 或 GitHub 点进来的陌生人可不管你源码写得多优雅——第 22 秒看到假数字，直接 Ctrl+W 关页面走人。

- **核心能力**：
  - **Phase 1 零代码防火墙**：严格禁止读任何 `src/`、配置文件和后台日志！只允许看页面渲染、公开 README 和真实终端输出，不准替任何报错或假数据找借口。
  - **真链路全栈硬门禁**：**拒绝拿单元测试、mock 夹具或只跑残缺单端来充当黑盒验收**！必须拉起真实服务端 + 真实前端/客户端（Web 用真实浏览器、原生桌面用无障碍自动化、Electron 用 `--remote-debugging-port` CDP），跑不通就直接标 `Blocked / 未验证`。
  - **残酷四段式体验报告**：*10 秒第一印象*、*逐秒摩擦与劝退日志*、*精确劝退秒数*、*毒舌裁决卡（会不会 Star / 付费 / 转发）*；仅当你明确说“切回工程师修掉它”，才允许进 Phase 2 查源码并按**单测 vs 真链路 E2E vs 人工边界**严格分层交付。

#### 脱敏战例：提前拦住一个「演示按钮很完美、真输入就露馅」的发布事故

| 没用 `johndoe-audit` 之前 | 用了 `johndoe-audit` 之后 |
| :--- | :--- |
| 作者本地点默认预设按钮和 mock 单测全绿，以为随时可以发 X 官宣，README 上的 CLI 安装命令也没在仓库外单独测过。 | 路人甲一上来就跳过预设按钮、输了真实公开账号：结果 22 秒吐出毫无提示的虚假估算数据，48 秒发现详情页和对比页同一个账号算出来两个分数，README 里的 `npx` 在空目录根本跑不起来——上线前当场拦住。 |

**真实报告输出切片**（Phase 1 路人视角原声）：

```markdown
1. 10 秒第一印象
   看起来是个开发者审计工具，但副标题只是把下面三张卡片的文字复述了一遍。

2. 逐秒摩擦与劝退日志
   - 0:00  在 390x844 手机宽度打开首页。顶部标签换行后把主按钮挤出了右边界。[烦躁]
   - 0:22  没点默认示例，自己输入了一个真实公开账号。界面直接给出了看起来很真的粉丝和互动率，没有任何“演示/估算”提示。[信任归零]
   - 0:48  切到对比标签页，同一个账号前后两页算出的得分居然对不上。[直接劝退]

3. 精确劝退点
   `0:22` —— 真查一个账号却在没有警告的情况下给我看假数。

4. 毒舌裁决卡
   - 会不会 Star / 付费 / 转发？：Hard No
   - 最显业余的 3 件事：(1) 把假数据当真结果展示 (2) 跨页面数字自相矛盾 (3) 手机端首屏溢出
```

- **直接这样喊它**：`"按路人审计跑一遍黑盒验收"` / `"启动真实前后端做全链路实测，不准读源码"` / `"去空目录冷启动试跑一下我们的 README"` / `"John Doe test"`

---

### 4. [`create-pull-request`](./skills/create-pull-request/SKILL.md) — 无损 Rebase、锁文件核对与防 PR Agent 挤牙膏

> **真实痛点**：AI 时代的 PR 有两大折磨：(1) 动辄贴几百行文件名流水账，人类 Reviewer 看五分钟还不知道改了啥意图；(2) PR Agent（或各类自动评审机器人）一推代码就挤牙膏式吐 3 条建议，改完一轮又吐 3 条无限套娃；或者手动 `gh pr edit` 一更新描述就把机器人生成的摘要区块全覆盖没了。

- **核心能力**：
  - **隔离 Worktree 无损 Rebase 预检**：[`rebase_preflight.sh`](./skills/create-pull-request/scripts/rebase_preflight.sh) 先在临时目录做试跑，遇到冲突立刻中止并把双方人类可读的提交人/时间/意图摆出来（绝不直接打印裸 SHA 或自动 `--ours/--theirs` 瞎解），原分支纹丝不动。
  - **30 秒看懂的高信噪比 PR + 理解债/锁文件防线**：跟随仓库主语言输出 TL;DR + 根因与取舍 + 分层验证；检查关键非显然逻辑有没有补中文/英文意图注释（消除 Review 理解债务）；只要改了依赖清单，必查 lockfile 同步与 `--frozen-lockfile`。
  - **Fail-Closed 保护 PR Agent 区块**：[`pr_publish.py`](./skills/create-pull-request/scripts/pr_publish.py) 兼容 GitHub / GHE / Gitea，更新前先拉取现网正文，**如果无法精确定位 PR Agent 区块边界就直接中止绝不覆盖**，且全程用 UTF-8 `--body-file` 规避 Windows 编码和命令行长度坑。
  - **`P0 / P1 / P2` 分级停损 + 2 轮收敛熔断**：一轮收到机器人多条反馈时先全量分级（`P0 必修 / P1 值得修 / P2 理性拒绝并给出源码依据`），合并成一次根因修复；**连续 2 轮围绕同一兜底/启发式分支反复挑刺时，立刻熔断停止打补丁，回查上游契约做减法**。

#### 脱敏战例：终结 PR 机器人连续 5 轮挤牙膏

| 没用 `create-pull-request` 之前 | 用了 `create-pull-request` 之后 |
| :--- | :--- |
| 每次 push 都被机器人吐 3 条防御性挑刺，连改 4 轮把简单函数叠出 6 个兜底分支；删了根依赖却漏更新 `pnpm-lock.yaml`；更新 PR 正文还不小心清掉了机器人自动生成的变更导览。 | 执行 `P0/P1/P2` 一次性分拣：补齐 lockfile 同步（`P0`）、依据类型契约直接回绝过度防御（`P2`）、触发 **2 轮熔断** 回到上游统一归一化输入砍掉整条启发式分支，再通过 `pr_publish.py` 无损更新（`preserved_pr_agent: true`）。 |

**真实脚本输出切片**（`pr_publish.py --dry-run` 返回 + 机器人评审台账）：

```json
{
  "platform": "github",
  "action": "update (dry-run)",
  "number": 822,
  "title": "fix(settlement): 统一回收边界归一化并同步 pnpm-lock.yaml",
  "preserved_pr_agent": true
}
```

| 机器人反馈 | 分级 | 处置结论 |
| :--- | :--- | :--- |
| 移除根依赖后未重新生成 `pnpm-lock.yaml` | `P0 — 必须修复` | 已重新生成锁文件并通过 `pnpm install --frozen-lockfile` 校验 |
| 内部函数缺少入参判空防御 | `P2 — 理性拒绝` | 上游边界已做严格校验与收窄，内部重复判空属防御 bloat |
| 连续第 2 轮针对半点兼容启发式分支挑边界 | `触发 2 轮熔断` | 停止补丁，改在入口统一规整时段结构，彻底删除兼容分支 |

- **直接这样喊它**：`"帮我创建 PR"` / `"先跑 rebase 预检看看有没有冲突"` / `"按 P0/P1/P2 处理 PR Agent 反馈并无损更新 PR"`

---

### 5. [`ship-it`](./skills/ship-it/SKILL.md) — 多 Worktree 脏文件守卫、原子提交与收尾上线

> **真实痛点**：本地同时开了 3 个 `git worktree` 或让多个 Agent 并行干活时，随手一句 `git add .` 就会把隔壁任务的未跟踪文件一把兜进自己的 PR；或者在 `main` 上一通猛改直接提交，跳过测试 hooks 炸穿远端 CI。

- **核心能力**：
  - **多 Worktree 与未跟踪文件归属守卫**：提交前先比对当前任务涉及文件 vs 隔壁 worktree/协作者留下的未跟踪文件，把外来改动明确隔离，绝不误提、也绝不误删。
  - **全自动端到端收尾流水线**：共享分支守卫 -> 项目本地质量门禁 -> 按关注点拆出干净的 Conventional Commits 原子提交（`schema -> backend -> ui -> tests/docs`）-> Diff 自检防密钥/调试日志泄漏 -> 授权门控 -> 委派 `create-pull-request` 发 PR -> 盯 CI 自动修红 -> 合并并列出过时分支与 `worktree` 清单安全清理。

#### 脱敏战例：在多任务并行仓库里干净切出 3 个原子提交

| 没用 `ship-it` 之前 | 用了 `ship-it` 之后 |
| :--- | :--- |
| 仓库里同时挂着 2 个并行工作树遗留的未跟踪目录，模型一激动直接 `git add -A` 顺带把 14 个文件打包成一坨 `"update"`。 | 守卫先锁定并排除 4 个外来未跟踪文件，新建 `feat/custom-dashboard-presets`，本地门禁全绿后按「Schema → UI 预设 → 测试」拆出 3 个清晰提交，CI 全绿合入并清理旧 Worktree。 |

**真实流水线产物切片**（Step 3 拆出的干净提交历史）：

```text
9c41e0b test(dashboard): 补齐预设看板拖拽持久化与空态回退测试
3f82a19 feat(dashboard): 新增开箱即用看板预设与 AI 自定义入口
1d09b44 feat(schema): 定义看板组件注册表与布局持久化契约
```

- **直接这样喊它**：`"帮我收尾"` / `"检查脏文件归属，分批次原子提交"` / `"开 PR 盯 CI 全绿后合并并清理分支和 worktree"` / `"ship it"`

---

## 4 套直接抄作业的实战连招（Playbooks）

### 连招 1：救火接管——另一个 Agent 写的分支让你不放心

```text
用 $another-guy Mode C 提取最近一次 Codex 对话并核对当前分支 diff。
把它的汇报和测试结果先当成待证伪假设，对照源码和真实运行情况给我一个 Keep / Patch / Rebuild 裁决；
确认修好后直接接 $create-pull-request 发 PR。
```

### 连招 2：发版前双保险——像素尺子 + 路人突击抽查

```text
先用 $polish-my-product 把这个页面磨一遍（在桌面端和 390px 手机端跑通 dom-ruler-audit.js 并检查深浅色截图）。
打磨完切换 $johndoe-audit Phase 1：不准看源码，拉起真实前后端跑冷启动黑盒测试，告诉我陌生人会在第几秒关掉页面。
```

### 连招 3：治好 PR Agent 挤牙膏死循环

```text
用 $create-pull-request Step 5 对这一轮所有 PR Agent 反馈做 P0/P1/P2 分级：
只根因修复 P0/P1，P2 写清技术理由不修；如果同一块逻辑连续两轮被挑刺，直接触发熔断简化上游契约。
最后通过 pr_publish.py 保留 PR Agent 区块并更新说明。
```

### 连招 4：和 `mattpocock` / `pstack` 组最强全链路

1. `/grill-me` + `/tdd`（`mattpocock`）或 `/poteto-mode` + `/hunt`（`pstack`）→ 把前期对齐、架构和核心功能写出来。
2. `another-guy` → 跨工具接棒，或者重审低质量模型交出的半成品。
3. `polish-my-product` + `johndoe-audit` → 真像素、真文案、真链路压测过关。
4. `ship-it` + `create-pull-request` → 防多 Worktree 误提交、原子拆包、防机器人挤牙膏、CI 全绿收尾合并。

---

## 技能速查表

| 名称 | 分类 | 一句话定位 | 内置脚本与参考文档 |
| :--- | :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | 接棒与接管 | `.git/another-guy/latest.md` 零污染中转 + Claude/Codex(`.zst`)/Antigravity 日志脱敏直读 + Mode C 质疑接管 | `read_session.py`、`relay-schema.md` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | 产品打磨 | 骨架优先、反破窗、纵向 Icon 轴线与同心圆角、诚实人话文案、4 端像素尺子实测 | `dom-ruler-audit.js`、`craft-rubric.md`、`optical-alignment.md` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | 路人黑盒验收 | 零代码防火墙 + 拒收 mock 真链路全栈门禁，90 秒路人视角抓真实劝退点 | `persona-checklists.md` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | 交付与 PR | 隔离 Worktree 无损预检、30 秒可读 PR、lockfile 核对、fail-closed 护机器人区块与 P0/P1/P2 停损 | `rebase_preflight.sh`、`pr_check.py`、`pr_publish.py`、`pr-template.md` |
| [`ship-it`](./skills/ship-it/SKILL.md) | 端到端收尾 | 多 Worktree 脏文件守卫、本地门禁、原子提交拆分、CI 盯修、合并与分支清理 | — *（存在 `create-pull-request` 时自动委派 PR 环节）* |

---

## 本地校验与测试

零第三方依赖（只需 Python 3.9+，JS 语法检查需 Node.js 18+）：

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```

`validate_repo.py` 会自动拦截不合规的 Skill frontmatter、6 套插件集市清单（Codex / Claude Code / Antigravity / `skills.sh`）不一致、CRLF 换行、意外提交的 `.pyc`、失效相对链接，以及本地绝对路径或未脱敏密钥泄漏。

欢迎提交 Issue 或 PR 共建，规范详见 [CONTRIBUTING.md](./CONTRIBUTING.md) 与 [AGENTS.md](./AGENTS.md)。

## 开源协议

[MIT](./LICENSE)
