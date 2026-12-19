# Git 命令速查

## 状态与信息

| 命令 | 用途 |
|---|---|
| `git status --short` | 工作区/暂存区简表（空 = 干净） |
| `git status --ignored --short \| grep '^!!' \| wc -l` | 数被忽略的条目 |
| `git log --all --oneline --decorate` | 全部提交链（含远端） |
| `git reflog --date=iso` | HEAD 移动历史，找回被 reset 的提交 |
| `git branch -a -v` | 本地+远端分支及指向 |
| `git remote -v` | 远端地址 |
| `git config user.name` / `user.email` | 当前生效的提交身份 |
| `git show --stat --oneline <c>` | 某提交改了哪些文件、增删行数 |
| `git ls-tree <c> <path>` | 某提交时某路径的 blob/tree |
| `git diff --name-status <a> <b>` | 两个状态间的差异清单 |

## 日常操作

```bash
git add -A                       # 全部暂存
git add <path>                   # 指定路径
git reset -q                     # 清空暂存区（不动工作区）
git restore <path>               # 丢弃某文件的工作区改动
git restore --staged <path>      # 从暂存区撤回
git commit -m "msg"
git commit --amend --no-edit     # 仅未推送的提交才可用
git pull --ff-only
git push origin main
git push -u origin main          # 首次建立追踪
```

## 分支

```bash
git branch <name> [<起点>]       # 建分支（不切换）
git switch -c <name>             # 建并切换
git push origin <branch>         # 把分支推到远端
git branch -d <name>             # 删本地（已合并）
git push origin --delete <name>  # 删远端
```

## 回滚与恢复

```bash
# 从某个提交取出单个文件（推荐，不改写历史）
git restore --source=<commit> -- <path>

# 生成反向提交
git revert <commit>

# 回到某个历史点（危险）
git reset --hard <commit>

# 找回被 reset 掉的提交
git reflog
git reset --hard <reflog里的哈希>

# 强推（必须已备份）
git push --force-with-lease origin main
```

## .gitignore 生效校验

```bash
git reset -q && git add -A
git diff --cached --name-only | grep -E "\.venv/|__pycache__/|node_modules/" | head
git diff --cached --name-only | wc -l
```

## 体积与敏感文件检查

```bash
# 暂存区超过 50MB 的文件
git diff --cached --name-only | while IFS= read -r f; do
  [ -f "$f" ] && { s=$(stat -c%s "$f"); [ "$s" -gt 52428800 ] && echo "$((s/1048576))MB  $f"; }
done

# 找最大几个文件
git diff --cached --name-only | while IFS= read -r f; do
  [ -f "$f" ] && printf "%s\t%s\n" "$(stat -c%s "$f")" "$f"
done | sort -rn | head -8 | awk -F'\t' '{printf "%.1f MB\t%s\n", $1/1048576, $2}'
```

## 常用 blob 哈希

- `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` = **空文件**（Git 固定的 empty blob）。`git ls-tree` 看到它说明文件被清空了。

## GitHub 限制

- 单文件硬限制 100MB，超过 50MB 警告，推荐用 Git LFS。
- 仓库建议控制在 1GB / 5GB 以内。
