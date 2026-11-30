# T4HD3R Agent Skills

[English](./README.md) | [简体中文](./README.zh-CN.md)

一套沉淀自真实生产项目的通用、跨 Harness Agent Skills，覆盖**跨工具无缝接力、光学级产品 UI/UX 打磨、零代码陌生人黑盒体验验收、工程级 PR 发布与端到端交付上线**。

全面兼容 **Claude Code**、**OpenAI Codex CLI**、**Antigravity**、**Cursor**、**OpenCode**、**Gemini CLI** 及所有遵循 [Agent Skills 开放规范](https://agentskills.io) 的客户端。

---

## 快速安装

### 方式 1：`npx skills`（推荐，主流客户端通用）

安装整套 Skill：

```bash
npx skills add T4HD3R/skills
```

或按需安装单个 Skill：

```bash
npx skills add T4HD3R/skills --skill another-guy
npx skills add T4HD3R/skills --skill polish-my-product
npx skills add T4HD3R/skills --skill johndoe-audit
npx skills add T4HD3R/skills --skill create-pull-request
npx skills add T4HD3R/skills --skill ship-it
```

### 方式 2：Claude Code 插件市场

```text
/plugin marketplace add T4HD3R/skills
```

### 方式 3：Antigravity 插件

直接从 `https://github.com/T4HD3R/skills` 导入或挂载（根目录已配置 [`plugin.json`](./plugin.json) 与 `skills/`）。

### 方式 4：手动克隆到 `.agents/skills/`

```bash
git clone https://github.com/T4HD3R/skills.git
cp -R skills/skills/* ~/.agents/skills/
```

---

## 协作闭环

```mermaid
flowchart LR
    AG["another-guy<br/>跨 Harness 接棒/交棒"] --> DEV["开发与迭代"]
    DEV --> PMP["polish-my-product<br/>光学对齐与生产级 UI/UX 打磨"]
    PMP --> JDA["johndoe-audit<br/>零代码视角路人体验验收"]
    JDA -->|发现体验或信任硬伤| DEV
    JDA -->|冷启动体验过关| SI["ship-it<br/>原子提交 -> 门禁 -> CI -> 合并"]
    SI -->|PR 与 Rebase 阶段| CPR["create-pull-request<br/>无损预检 + 高可读 PR 发布"]
    SI -->|阶段收尾交棒| AG
```

每个 Skill 都可 **100% 独立使用**，组合安装时按职责自动协同。

---

## Skill 目录

| 名称 | 分类 | 核心能力 | 内置辅助资源 | 常用触发词 |
| :--- | :--- | :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | 协同与接力 | 在 `.git/another-guy/` 写入零污染中转包，并内置跨 Claude Code / Codex CLI / Antigravity 会话日志脱敏提取器。 | `read_session.py`、`relay-schema.md` | `"交棒"`、`"接棒"`、`"同步进度"`、`"another guy"` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | 产品打磨 | 融合 Apple HIG 与 Impeccable 工艺标准：骨架优先于涂装、尺子级边缘与纵向 Icon 中心轴对齐、同心圆角、完整状态机与去 AI 味。 | `dom-ruler-audit.js`、`craft-rubric.md`、`optical-alignment.md` | `"去AI味"`、`"精细打磨"`、`"光学对齐"`、`"polish my product"` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | 黑盒验收 | 严格禁止 Phase 1 读取源码，以只有 90 秒耐心的 X/HN/GitHub 陌生人视角实测产品、README 安装防抢注与真实外部项目试跑。 | `persona-checklists.md` | `"路人审计"`、`"黑盒验收"`、`"John Doe test"` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | 交付与 Git | 临时 worktree 无损 rebase 预检、跟随仓库语言的 30 秒可读 PR、fail-closed 保护 PR Agent 区块、GitHub/GHE/Gitea 自动发布与理性处理机器人反馈。 | `rebase_preflight.sh`、`pr_check.py`、`pr_publish.py`、`pr-template.md` | `"创建PR"`、`"更新PR"`、`"处理PR Agent反馈"` |
| [`ship-it`](./skills/ship-it/SKILL.md) | 交付与 Git | 端到端交付编排：分支守卫 → 本地门禁 → 按关注点拆分英文/仓库语言原子提交 → Diff 自审 → 发 PR → 盯 CI 修复 → 合并并同步主干。 | — *（存在 `create-pull-request` 时自动委派 PR 环节）* | `"收尾"`、`"分批次提交"`、`"开PR跑CI合并"`、`"ship it"` |

---

## 核心设计亮点

- **零个人与环境耦合**：所有辅助脚本仅用 Python 3.9+ 标准库（`pr_publish.py` 使用 UTF-8 临时 `--body-file` 规避 Windows 命令行长度和编码坑；全程纯 LF 换行）。
- **`another-guy` 不污染工作区**：交棒中转包存放在 `<git-common-dir>/another-guy/latest.md`，`git status` 零可见、多 worktree 与跨 Harness 自动共享。
- **`polish-my-product` 用实测像素说话**：[`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js) 可直接注入 Playwright / Chrome DevTools / 浏览器控制台，自动抓出 `> 1px` 的纵向图标中心偏移、`1–6px` 左边缘未对齐、非同心圆角、缺 placeholder 与横向溢出。
- **`johndoe-audit` 的零代码防火墙**：Phase 1 禁止读源码和堆栈，杜绝 Agent 用内部兜底逻辑替产品开脱，真实还原路人会在哪一步直接关掉标签页。

---

## 本地校验与测试

零第三方依赖（需 Python 3.9+ 与 Node.js 18+）：

```bash
python -B scripts/validate_repo.py
python -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
```

欢迎提 Issue 或 PR 改进，详见 [CONTRIBUTING.md](./CONTRIBUTING.md) 与 [AGENTS.md](./AGENTS.md)。

## 开源协议

[MIT](./LICENSE)
