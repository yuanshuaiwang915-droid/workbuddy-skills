# 图例规格与提示词模式（读后续写对话式图例）

本文件沉淀 2026-11-06「诚实主题」案例中反复打磨出的硬性规格，后续生成必须沿用。

## 一、成品硬性规格（课堂投影用）

- 布局：**一排 2 张**分镜面板，容器 `max-width:1280px`；`@media (max-width:700px)` 降为单列。
- 气泡文字：**36px**，颜色 `#111`，加粗（font-weight:600+）；说话人标签 17px 大写。
- 图下文字：引句 `quote` 36px 粗体 #111；斜体注释 `note` 30px #333；分类标签 `tag` 20px。
- 分镜标题（panel-head）：clamp(19px,2vw,24px)。
- 底部图例指南：16px，#111。
- 字体：Google Fonts `Fredoka`（标题/气泡）+ `Nunito`（正文）。
- 图片以 base64 内嵌，交付**单文件 HTML**，可离线双击打开或投屏。
- 每格结构：`panel-head（编号+场景名）` → `scene（图+绝对定位气泡）` → `panel-foot（tag + quote + note）`；页面底部有 "How to read this story-arc legend" 列表，并标注每格对应续写第几段（Para 1 / Para 2 徽章）。

## 二、气泡方位规则（不挡脸）

生成图片后**必须先用 ViewImage 确认每张图人脸位置**，再按位置选气泡角落；默认可用映射：

| 人脸位置 | 气泡安全角落 |
|---|---|
| 画面中上/中央 | 底部左右角（bl/br）或 bc；tl/tr 需限宽 ≤42–50% 并确认不越界 |
| 中偏左上 | 右上（tr），气泡压住另一侧背景物体 |
| 中偏右上 | 左上（tl） |
| 人物全身居中站立 | 顶两角或底两角，宽度 ≤54% |

- 双气泡：分别放对角（如 bl + br），避免同侧堆叠。
- 气泡限宽用内联 `style="max-width:NN%"`，范围 42%–68%。
- 36px 大字下气泡很高，从底角生长比从顶角更安全（人脸多在中上部）。

## 三、图片生成规格（ImageGen，image-to-image）

- 尺寸 1024x1024，quality high，`input_fidelity: "high"`，人物参照图作为 `image1`（女主单独一张时用女性参照）。
- 参照图仅锁**画风+发型轮廓**；年龄、体型、服装由提示词显式约束。

提示词必含要素（缺一不可，均为本案例踩坑后固化的要求）：

1. **年龄**：读后续写主角多为高中生——显式写 "an 18-YEAR-OLD HIGH SCHOOL STUDENT: youthful teenage face, softer jaw, big bright eyes, slim boyish build, NOT a mature man"。
2. **服装跨图一致**：每张提示词重复同一套服装描述（案例用 "light blue open shirt over white T-shirt, dark trousers, white sneakers"）。
3. **全身出镜**："FULL-BODY SHOT: entire figure from head to toe, wide camera angle"；坐姿场景写 "seated full figure visible from head to legs"。
4. **动作贴合原文**：从续写材料中摘出原文动作描写（如 "my hands shaking on the wheel"、"put the note under its windshield wiper"）译成场景指令，禁止自创夸张姿势。
5. **画面无文字**：结尾加 "No text, no speech bubbles, no watermark"（气泡由 HTML 叠加，便于改文案不重画图）。
6. 成年配角（如老师/失主）可单独用女性参照生成，注明年龄段（如 "a poised woman in her forties"）。

## 四、生成流程中的校验点

1. 每张图生成后用 ViewImage 核验：年龄感、服装一致性、全身/坐姿全身、动作是否符合原文、人脸位置。
2. 不合格就带修正点重新生成该张，不要凑合。
3. 六格文字（标题/气泡/引句/注释）必须能在原文中找到依据：优先直接引用原句；对话类气泡可轻度改写，注释复述原文事实。
4. "My stomach tightened into a knot" 这类情绪句要挂在**引发情绪的那一格**（听到 "quite noticeable" 之后），不要按出场顺序机械分配。

## 五、六格故事弧模板（可按材料调整）

① Conflict（冲突开端）② Temptation / Inner Struggle（内心挣扎）③ Turning Point（转折，常对应 Para 1 段首句）④ Rising Tension（紧张升级，Para 1）⑤ The Turn（转机/点题句，Para 1）⑥ Reward / Theme（回报与主题，Para 2 段首句）。

标题用短语，气泡放原文台词，quote 放原文金句，note 一句话复述情节+点评。
