# 回滚与恢复决策手册

## 第一步永远是诊断，不是动手

按顺序跑，跑完再判断：

```bash
git status --short | head -20
git log --all --oneline --decorate | head -20
git reflog --date=iso | head -30
git remote -v
```

## 判断"坏掉"发生在哪一次提交

对每个可疑提交：

```bash
git show --stat --oneline <commit>
```

看两类信号：
- 大量 `deletions(-)` 且集中在某个文件 → 文件被删或被清空
- 只有 `README.md` 之类的小改动 → 多半是无关提交，别被它的说明文字误导

再用 `git ls-tree <commit> <path>` 逐提交比对 blob 哈希，找出最后一次哈希是"完整内容"的提交，那就是回滚目标。

### 案例：文件被清空而非删除

现象：目录里有这个文件，`ls` 能看到，但用不了。

```bash
ls -l paper-quick-reader/SKILL.md       # 0 字节
git ls-tree HEAD paper-quick-reader/SKILL.md
# 100644 blob e69de29bb2d...  → Git 的 empty blob
git show --stat --oneline fdd604f
# paper-quick-reader/SKILL.md | 324 ----...  → 就是这次清空的
```

后续提交如果只是 revert 别的提交、或改 README，**不会自动把内容救回来**。必须显式回滚或 `git restore --source`。

## 决策树

```
用户想恢复内容，且分支已共享/有他人协作？
├─ 是 → git revert <坏提交>  或  git restore --source=<好提交> -- <path> + 新 commit
└─ 否 → 用户是否明确要求"回滚到某个历史"/"清掉那些提交"？
        ├─ 是 → reset --hard + 备份分支 + force-with-lease
        └─ 否 → 优先 restore（不改写历史），并说明区别
```

## 强制推送标准流程（含有 5 个检查点）

1. **工作区干净**：`git status --short` 输出为空。不干净就 `git stash` 或先提交。
2. **确认远端位置**：`git fetch origin -q && git log --oneline -1 origin/main`，避免与更新后的远端冲突。
3. **备份并推远端**：
   ```bash
   git branch backup-before-rollback <当前HEAD>
   git push origin backup-before-rollback
   ```
4. **回滚 + 核对差异**：
   ```bash
   git reset --hard <目标提交>
   git diff --name-status origin/main HEAD
   ```
   差异清单必须只包含预期项；若出现意外的大量删除，立刻停手，用 `git reset --hard backup-before-rollback` 复原。
5. **强推 + 核验**：
   ```bash
   git push --force-with-lease origin main
   git fetch origin -q
   git log --oneline -4 origin/main
   git ls-tree origin/main <关键文件>
   ```

完成后在回复中告知备份分支名，问是否删除，别自己删。

## .git 目录丢失怎么办

症状：`fatal: not a git repository (or any of the parent directories): .git`

不要试图从零 `git init`（会丢历史与 remote）。远端有完整历史时直接补回：

```bash
git clone <remote-url> /tmp/repo-clone
cp -r /tmp/repo-clone/.git <仓库目录>/.git
cd <仓库目录> && git status --short
```

之后本地文件会显示为未跟踪或已修改，重新 `git add -A` 即可。若不慎把大文件复制进了工作目录，用 `.gitignore` 排除而不是误删 `.git`。

## 常见误判

| 现象 | 容易误判成 | 实际 |
|---|---|---|
| `ls` 能看到文件但内容为空 | 文件没被删 | 被清空，blob 是 `e69de29` |
| 一堆 `LF will be replaced by CRLF` | 编码错误 | Windows 换行符转换，正常 |
| MCP 搜索仓库报"资源不存在或无权限" | 仓库没了 | 私有仓库/权限范围问题，`get_file_contents` 可能仍可读 |
| `git push` 被拒（non-fast-forward） | 推送失败要重试 | 远端有本地没有的提交，先 `fetch` 看清，别直接 `--force` |
