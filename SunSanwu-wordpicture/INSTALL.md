# 安装与分发（给别人装）

本技能是「纯文件 + Python 脚本」，没有服务端、不需要密钥，装好即用。给别人发**一个 zip** 就够。

## 一、先检查：本机装没装

macOS / Linux：

```bash
ls ~/.workbuddy/skills/SunSanwu-wordpicture/SKILL.md
```

Windows（PowerShell）：

```powershell
Test-Path "$env:USERPROFILE\.workbuddy\skills\SunSanwu-wordpicture\SKILL.md"
```

返回存在 → 已装，跳到第四节「装完验证」。返回不存在 → 按下面装。

## 二、路线 A：装压缩包（推荐）

1. 拿到 `SunSanwu-wordpicture.zip`（约 30MB，含词库 vocab.db）。
2. 解压到技能目录，**保证目录层级是 `skills/SunSanwu-wordpicture/SKILL.md`**：

```bash
# macOS / Linux
mkdir -p ~/.workbuddy/skills
unzip SunSanwu-wordpicture.zip -d ~/.workbuddy/skills/
```

```powershell
# Windows
$d = "$env:USERPROFILE\.workbuddy\skills"
New-Item -ItemType Directory -Force -Path $d | Out-Null
Expand-Archive SunSanwu-wordpicture.zip -DestinationPath $d -Force
```

3. 确认没多套一层：如果出现 `skills/SunSanwu-wordpicture/SunSanwu-wordpicture/SKILL.md`，把里层内容上移一级。

## 三、路线 B：压缩包装不上（企业管控 / 解压失败 / 技能列表不认）

按这个顺序退：

**B1 先确认是不是目录层级问题。** 九成的"装了不显示"都是多套了一层目录，或 `SKILL.md` 的文件名被改成了 `SKILL.md.txt`。改好重启 WorkBuddy 即可。

**B2 去 GitHub 取 handraw 骨架，再把本包叠上去。**

仓库：`https://github.com/yang0/handraw-style`（镜像 `https://github.com/yangzec/handraw-style`）

1. 对 Agent 说一句：`帮我安装这个 Skill：https://github.com/yang0/handraw-style`，它会自动拉取并配置风格库。
2. 手工装也行：把仓库内容放到 `~/.workbuddy/skills/handraw-style/`，其中必须有 `SKILL.md`。
3. 再把本包解压到 `~/.workbuddy/skills/SunSanwu-wordpicture/`。
4. 两者是叠加不是替换：handraw 提供手绘风格编号库（FA/FB/FC…、SC/IG…、C-01～C-36）与出图思路，本技能自带取词、造句、建页、自检脚本，以及词库 `vocab.db`（不再带 xlsx/docx 源表）。**画面风格的 prompt 骨架与本技能的 `references/prompt.md` 一致**（本技能用的就是它的 `S35-01` 风格），不必再从 handraw 里抄。

```bash
# 叠好后的结构
~/.workbuddy/skills/
├── handraw-style/            # B2 装的骨架
│   └── SKILL.md
└── SunSanwu-wordpicture/     # 本技能
    ├── SKILL.md
    ├── scripts/
    ├── references/
    └── assets/sources/       # 词库 vocab.db（SQLite，五张表）
```

**B3 完全装不上技能系统时**，把 `SunSanwu-wordpicture/` 整个目录拷给同事，让他放在任意位置，直接用 Python 调脚本：

```bash
python3 /任意路径/SunSanwu-wordpicture/scripts/lookup_word.py ability --note
python3 /任意路径/SunSanwu-wordpicture/scripts/build_page.py --data words.json --out 词卡.html
```

脚本内部全用相对自身位置的路径，放哪里都能跑，不依赖技能系统。

## 四、装完验证（必做）

```bash
cd ~/.workbuddy/skills/SunSanwu-wordpicture
python3 scripts/doctor.py
```

要看到 15 项全 `PASS`，最后一行 `✓ 可用`。它会检查：

- Python ≥ 3.8
- `Pillow`（出图后处理）、`openpyxl`（批量收尾出 Excel）；`python-docx` 只在读旧源表、或跑 `build_pack.py` 建库时需要
- 词库 `assets/sources/vocab.db` 是否在、五张表条数对不对（w3100 3098 / ext 6434 / pocket 3100 / note 32214 / dic 54624），以及 `assets/sources/` 里有没有残留 xlsx/docx
- 六个脚本是否在
- 实取一个词，看能不能读出释义

缺依赖：

```bash
python3 -m pip install openpyxl python-docx Pillow
```

## 五、常见问题

| 症状 | 原因 | 解法 |
|---|---|---|
| 技能列表里看不到 | 目录多套一层 / 文件名变了 | 路径必须是 `skills/SunSanwu-wordpicture/SKILL.md` |
| 装了但要重启才有 | 技能列表启动时扫描 | 重启 WorkBuddy |
| 中文文件名变乱码（Windows） | 解压工具编码 | 用 `Expand-Archive` 或 7-Zip 设 UTF-8 |
| `FileNotFoundError` 指到 `~/Downloads` | 沙箱不直读该目录 | 先把文件复制进工作区，再 `--dict` 指过去 |
| `ModuleNotFoundError: openpyxl` | 依赖没装 | 见上一条安装命令 |
| 取词很慢（8 秒/次） | 每次都要扫 9 万行表 | 正常；批量时用一次 `--json` 取多个词 |

## 六、打包给别人

更新完技能后重新打包：

```bash
cd ~/.workbuddy/skills
zip -r -X SunSanwu-wordpicture.zip SunSanwu-wordpicture \
  -x "*.DS_Store" -x "__pycache__/*" -x "*.pyc" -x "*/data/words.json"
```

也可以直接跑本技能自带的 `scripts/pack.py`，产物默认落在技能上级目录。
