---
name: git-workflow
display_name: Git 使用与版本回滚
display_name_en: Git Workflow & Recovery
description: "Git 日常操作、提交推送、历史排查、误删/误清空文件回滚与强制推送的安全流程。当用户说「看看 git 历史」「回滚到某个版本」「把改动 push 到 github」「提交一下」「撤销刚才的提交」「文件被删了/被清空了怎么恢复」「配置 gitignore」「建个仓库/克隆」时使用。内含强制推送前的备份分支规范、Windows/Git Bash 注意事项、以及大文件与凭证泄漏检查。Use when the user needs git commit/push, history inspection, rollback, recovery of deleted or emptied files, or .gitignore setup."
category: 开发工具
version: 1.0.0
author: 王源帅
agent_created: true
---

# Git 使用与版本回滚

面向本机环境（Windows + Git Bash / WorkBuddy Bash 工具）的 Git 实操手册。**核心原则：先看清状态，再动手；任何改写历史的操作都要留后路。**

## 一、铁律（每次都必须遵守）

1. **动任何东西之前先跑状态三件套**：
   ```bash
   git status --short | head -20
   git log --all --oneline --decorate | head -20
   git remote -v
   ```
   再补 `git reflog --date=iso | head -30`——reflog 能看到被 reset 丢弃的提交，是最后的救命绳。
2. **工作区不干净时禁止 `reset --hard`**。先 `git status` 确认输出为空，或先 `git stash`。
3. **强制推送前必须留备份分支**，并把它推到远端：
   ```bash
   git branch backup-before-<动作> <当前HEAD>
   git push origin backup-before-<动作>
   ```
   本地分支不算备份——只有推到远端才不会跟着本地一起被覆盖。
4. **优先 `git push --force-with-lease`，不用 `--force`**。前者在远端被别人改过时拒绝覆盖。
5. **不改全局配置**。仓库身份只写到 local：`git config user.name/user.email`（不加 `--global`）。邮箱用 `<用户名>@users.noreply.github.com` 可避免暴露真实邮箱。
6. **不擅自强推、不擅自删除他人提交**。改写历史属于破坏性操作，需用户明确要求；若只是想恢复文件，优先用 `git restore --source=<commit> -- <path>` 生成一个新提交，而不是重写历史。
7. 推送前检查**凭证**与**大文件**：见第六节。

## 二、日常流程

```bash
git status --short                  # 看改动
git add -A                          # 暂存（已配好 .gitignore 后可放心用 -A）
git commit -m "类型: 简述"           # 提交
git push origin main                # 推送；首次可 git push -u origin main
```

提交信息用中文或 `type: subject` 均可，关键是要能说清"这次改了什么"。用户要求"提交并 push"时，把 add / commit / push 一次做完，不要分步问。

拉取更新：`git pull --ff-only`（避免意外产生 merge commit）。

## 三、历史排查：找出"是在哪一步坏掉的"

用户说"回滚到没有 XXX 的历史"时，按这个顺序定位：

```bash
git log --all --oneline --decorate
git show --stat --oneline <可疑提交>       # 看这个提交动了哪些文件、增删多少行
git ls-tree <提交> <目录或文件>            # 看该提交时文件的 blob 哈希
git diff --name-status <旧提交> HEAD       # 两个状态之间的全部差异
```

**关键坑：文件"还在"不等于"没被删"。**
`show --stat` 显示 `324 deletions(-)` 但你 `ls` 又能看到这个文件，说明它只是被**清空成 0 字节**（或后续被重建为空文件）。用这两条确认：

```bash
ls -l <文件>                              # 0 字节就是被清空
git ls-tree HEAD <文件>                   # blob e69de29...（40位 e69de29 开头）是空文件标志
```

回滚目标 = **破坏性提交之前的最后一个完整提交**，而不是"看起来文件存在的提交"。

## 四、回滚与恢复：三条路径怎么选

| 场景 | 做法 | 是否改写历史 |
|---|---|---|
| 只想恢复少数文件 | `git restore --source=<commit> -- <path>` 然后正常 commit | 否，最安全 |
| 撤销某个历史提交的影响 | `git revert <commit>`（生成反向提交） | 否，适合已共享的分支 |
| 彻底回到某个历史点 | `git reset --hard <commit>` + 备份分支 + `--force-with-lease` | **是**，仅用户明确要求时用 |

### 完整回滚流程（用户说"回滚到某历史并 push"时照做）

```bash
# 0. 确认干净
git status --short            # 必须为空
git fetch origin -q
git log --oneline -1 origin/main   # 确认远端位置

# 1. 备份当前远端状态，并推到远端
git branch backup-before-rollback <当前HEAD>
git push origin backup-before-rollback

# 2. 回滚
git reset --hard <目标提交>

# 3. 核对差异（应只包含预期恢复的文件）
git diff --name-status origin/main HEAD
git diff --stat origin/main HEAD | tail -5

# 4. 强推
git push --force-with-lease origin main

# 5. 核验
git fetch origin -q
git log --oneline -4 origin/main
git ls-tree origin/main <关键文件>
```

回滚完成后**明确告诉用户备份分支还在**，问是否需要删除；不要擅自删掉备份。

## 五、.gitignore

在仓库根目录建 `.gitignore`，常规排除项：

```gitignore
# Python
__pycache__/
*.py[cod]
.venv/
venv/
# Node
node_modules/
# 构建与缓存
dist/
build/
.cache/
# 凭证（重要）
.env
.env.*
*.pem
*.key
credentials.json
secrets.json
# 系统
.DS_Store
Thumbs.db
desktop.ini
__MACOSX/
# 编辑器与临时文件
.idea/
.vscode/
~$*
*.tmp
```

注意：`.gitignore` **只对未跟踪文件生效**。已经提交过的文件要先 `git rm --cached <文件>` 才会被忽略。改完 gitignore 后先 `git reset -q && git add -A` 重算暂存区，再用 `git diff --cached --name-only | grep -E '...'` 校验排除是否生效。

## 六、推送前的安全检查

```bash
# 超过 50MB 的文件（GitHub 单文件硬限制 100MB，>50MB 会警告）
git diff --cached --name-only | while IFS= read -r f; do
  [ -f "$f" ] && { s=$(stat -c%s "$f"); [ "$s" -gt 52428800 ] && echo "$((s/1048576))MB  $f"; }
done

# 暂存区里是否混进凭证类文件
git diff --cached --name-only | grep -Ei '\.env|\.pem|\.key|credential|secret|token|\.git/'
```

`.git/` 目录绝不能被复制、移动或删除。若某次操作后 `git status` 报 `fatal: not a git repository`，说明 `.git` 丢了——**从远端重新 clone 一份，把干净的 `.git` 拷回来**，本地文件原样保留：

```bash
git clone <remote-url> /tmp/repo-clone
cp -r /tmp/repo-clone/.git <仓库目录>/.git
git status --short     # 会显示为未跟踪/已修改，重新 add 即可
```

## 七、本机环境注意事项

- Bash 工具跑在 **Git Bash** 上：路径用 `/c/Users/...` 或 `C:/Users/...` 正斜杠形式，别用反斜杠裸路径。
- 中文目录名/文件名可直接用，但涉及 `xargs -0`、管道拼接时优先用 `while IFS= read -r` 循环，避免编码问题。
- Windows 上 `git add` 常见成片的 `LF will be replaced by CRLF` 警告，属正常换行符转换，不影响提交；输出很大时用 `2>/dev/null` 或重定向到文件再看摘要。
- 没有 `gh` CLI 时，用 GitHub MCP 工具（如 `get_file_contents`、`get_me`）核验远端文件树，或 `git fetch` + `git ls-tree origin/main` 直接查。
- 提交身份只查得到空值时，说明本机未配置；按铁律第 5 条设置仓库级 local 身份即可提交。

## 八、交付回复该说什么

操作完成后，回复里要带上：目标提交哈希、推送结果（`old..new  main -> main` 或 `forced update`）、恢复了哪个文件多少行、备份分支名与是否保留、以及尚未清理的残留物。**不要让用户去翻折叠的工具输出才能知道结果。**

更细的命令速查见 `references/commands.md`，回滚决策细节见 `references/recovery.md`。
