---
name: continuation-legend
description: 把一篇读后续写材料（PDF/docx/文本/图片）做成课堂可投屏的「对话式故事弧说明图例」——6 格分镜卡片：AI 生成半写实画风全身人物插图 + 英文对白气泡 + 原文引句 + 主题注释，交付 base64 内嵌的单文件 HTML。触发词：读后续写图例、故事弧图例、对话形式图例、story arc legend、把续写做成图例/课件图。当用户给出续写材料并要求仿照某种图例样式（分镜卡片+气泡）生成说明图时使用本技能。
agent_created: true
---

# Continuation Legend — 读后续写对话式图例生成器

## Overview

把一篇读后续写（续写材料 + 段落开头语）转化为一张 6 格「故事弧」图例：每格 = AI 生成的半写实画风全身插图 + 不挡脸的对白气泡 + 原文金句 + 一句点评，并标注每格对应续写第几段。成品为字体加大加深（气泡/引句 36px）、一排 2 张的单文件 HTML，适合教室投屏。样式与提示词规格全部沉淀在 `references/style-guide.md`，生成前必读。

## Workflow

### Step 1 — 读取材料，提炼六格故事弧

1. 读取续写材料（PDF 用 workbuddy-pdf skill；docx/txt 直接读；扫描图用 ViewImage）。
2. 按六格模板切分情节（见 style-guide 第五节）：① Conflict ② Temptation ③ Turning Point ④ Rising Tension ⑤ The Turn ⑥ Reward/Theme。
3. 逐一锁定：每格的**原文动作描写**（画图用）、**原文台词/金句**（气泡与 quote 用）、该格对应续写第几段（页面图例标注 Para 1 / Para 2）。文字必须能在原文找到依据，禁止自编。

### Step 2 — 与用户确认画风参照（如未提供）

1. 询问是否有画风参照图（用户常用半写实动漫风截图）；没有则确认目标画风描述。
2. 确认主角设定：年龄（通常 18 岁学生）、性别、着装（需跨图一致）。
3. 提醒：ImageGen 每张约 5–10 积分，6 张约 30–60 积分，经确认后再生成。

### Step 3 — 生成 6 张分镜图

1. 先读 `references/style-guide.md` 第三节的提示词必含要素（年龄、服装一致、全身出镜、动作贴原文、画面无文字）。
2. 用 ImageGen 逐张生成：`image1` 传主角画风参照图，`input_fidelity: "high"`，尺寸 1024x1024，quality high。成年配角用另一张参照单独生成。
3. 可并行为多张独立分镜发起生成；被拒绝/取消时停下询问用户。
4. **每张生成后必须用 ViewImage 校验**：年龄感、服装跨图一致、全身（坐姿为头到腿）、动作是否符合原文、人脸在画面中的位置。不合格的图带修正点重做，不要凑合。

### Step 4 — 组装单文件 HTML

1. 复制 `assets/legend_template.html` 到工作目录（它含 `{{IMG1}}`–`{{IMG6}}` 占位符与全部课堂版样式：2 列网格、1280px 容器、36px 气泡/引句、#111 深色文字）。
2. 按 Step 3.4 记录的**人脸位置**选择每格气泡角落与限宽（映射表见 style-guide 第二节），修改各格 `bubble` 的 class（tl/tr/bl/br/bc）与 `max-width`；六格文字内容按 Step 1 的提炼填入。
3. 运行内嵌脚本产出成品：

```bash
python <skill_dir>/scripts/embed_images.py \
  --template legend_template.html \
  --output "C:/Users/<user>/Desktop/<文件名>.html" \
  图1.png 图2.png 图3.png 图4.png 图5.png 图6.png
```

4. 用 present_files 打开成品，并附文字摘要（六格结构、对应段落、修正记录）。

## Resources

- `assets/legend_template.html` — 成品模板（含占位符 `{{IMG1}}`–`{{IMG6}}`；课堂版规格已内置，改内容勿改样式基线）。
- `scripts/embed_images.py` — 把图片 base64 内嵌进模板，产出单文件 HTML。
- `references/style-guide.md` — 硬性规格与踩坑经验：课堂排版规格、气泡防挡脸映射表、ImageGen 提示词模式、逐图校验点、六格故事弧模板。**Step 3 前必读。**
