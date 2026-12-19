# 阶段 1：原文讲评课件（PPTX）制作规范

调用 `tencent-pptx` 技能。本文档只记录本流水线特有的页型模板与踩坑。

## 标准页型表（13 页模板）

| # | 页型 | 角色 | 版式 | 核心内容 | 素材来源 |
|---|---|---|---|---|---|
| 01 | 封面 | hero | 全幅图+骑线文字 | 试题英文名+课型+一句主题 | ImageGen 水彩/插画（prompt 含主体/场景/风格/色彩/禁忌「no people no text」） |
| 02 | 课堂流程 | supporting | 左标题+右内容 | 四环节列表 | — |
| 03 | 时间结构情节链 | supporting | 图表+洞察 | 六节点横链：绿实线框=原文，琥珀虚线框=续写区，底部时间轴+「下降—解决段」判断 | 依据第 0 步分析 |
| 04 | 情感曲线 | supporting | 图表+洞察 | 折线+拐点标注触发事件；续写段虚线；底部规则句「回升必须由事件引起」 | 情感变化分析 |
| 05 | 人物关系图 | supporting | 居中图+底注 | 节点+带原文引句的连线；标注「☆合理新增」线 | 关系分析 |
| 06 | 段首句约束 | supporting | 非对称双栏 60:40 | P1/P2 巨字锚点+引句+约束；右栏两条红线 | 段首句约束 |
| 07 | 伏笔—回收 | supporting | 左标题+右内容 | 5 行「原文埋线 → 回收位置·功能」对照 | 伏笔分析 |
| 08 | 转场 | transition | 居中大字 | 「领取你的任务单」+三色点 | — |
| 09 | 三类任务单说明 | supporting | N卡片横排(3卡) | A/B/C 卡：内容+你做的事+适用人群；底部「支架不是标签」提醒条 | 支架设计 |
| 10 | 分层语料 | supporting | 非对称双栏 65:35 | 左词库 chips，右句型/策略/功能三组 | 分层语料 |
| 11 | 范文赏析 | hero | 左范文卡+右讲评 | 范文（Georgia，语料加粗）+3 条讲评点+「参考·非唯一」章 | 参考范文 |
| 12 | 自检清单 | supporting | 左标题+右内容 | 5 条带 □ 的清单+作业栏 | — |
| 13 | 结束金句 | hero | 居中金句 | 原文最有力的一句话+蒙版底图（复用封面图） | — |

## 配图规则

- 全篇只生 1 张 L1 主视觉（封面），结束页复用加蒙版——控制 ImageGen 积分消耗；
- prompt 模板：`Soft watercolor illustration of ...（主体场景）; ...（氛围）; flat watercolor texture, gentle cream and warm green palette, no people, no text, no watermark.`；
- 生成后必须 Read 检查：内容、水印（发现水印用 PIL/anaconda 裁剪：`im.crop((0,0,w,int(h*0.945)))`）、比例、风格；
- 情节链/曲线/关系图属结构化元素，用 SVG 绘制（viewBox 与 width/height 比例一致）。

## 踩坑记录（交付前必查）

1. **媒体丢失（已发生）**：slidep 导出的 PPTX，rels 引用 `media/imageN.svg` 但包内无 `ppt/slides/media/` 目录 → 预览全空白。**每次交付前 unzip 检查**；修复路径：editor_sdk `save_file` 另存新路径（原路径被编译服务占用时报 occupied）→ 包级修补。
2. **SVG 转 PNG 兜底**：svgBlip 嵌入在部分预览器不渲染。用无头 Chrome 光栅化（注意 sandbox 失败需 `--no-sandbox`）：`"$CHROME" --headless --no-sandbox --disable-gpu --screenshot=out.png --window-size=W,H file.svg`；SVG 根的 width/height 属性改为 2 倍可得高清 PNG。
3. **裸 `&`**：JSX 里写 `relieved &amp; awed`，转换器会把裸 `&` 写进 SVG → XML 解析报错横幅烙进 PNG。渲染前用 `re.sub(r'&(?!amp;|lt;|gt;|quot;|#)', '&amp;', s)` 清洗。
4. **包级修补脚本**：zipfile 复制 + 替换 media + rels 指向 .png + 删除 `<a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">`（svgBlip）+ 清理 Content_Types 的 svg Default。
5. **文件占用**：原文件被 slidep 编译服务占用 → editor 另存新路径 + `os.replace` 覆盖回原名；daemon 只监听 pages/*.jsx，外部覆盖安全。
