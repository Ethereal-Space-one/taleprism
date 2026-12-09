# ![Taleprism](docs/media/taleprism-chibi-title.webp)

**简体中文** · [English](README.en.md)

**以原文为底，让插图、声景与图解随叙事展开。** Taleprism 可以把一章小说做成离线读本。哪一段值得配图，哪一句之后才能响起风声，都由作者决定。

[**在线读《赤壁》 →**](https://ethereal-space-one.github.io/taleprism/)　不用安装。准备创作，可以直接跳到[用自己的小说做一页](#用自己的小说先做一页)。

![《赤壁》读本原封面：暮色江岸，人物望向江面](docs/media/chibi-cover.webp)

*《赤壁》 · 实际读本封面*

## 一处画面，一处声音

在《赤壁》里查找 `旗旛轉動`，点段末的「听此处声景 · 风声」。这一阵合成风声属于这段文字，不是整章的背景乐。「风先入帐」的静图要稍后才出现。正常向前读会触发自动演绎；跳读不会把错过的声音一齐补播。

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/media/chibi-wind-in-tent.webp" alt="《赤壁》风先入帐：帐帘与布尾掀起，灯火照亮案前" width="100%"><br>
<strong>《赤壁》 · 风先入帐</strong><br>
读到旗旛转动，才听见这一阵风。
</td>
<td width="50%" valign="top">
<img src="docs/media/the-door-left-open.webp" alt="《留门》修鞋铺外，黄色小靴留在干门槛上" width="100%"><br>
<strong>《留门》 · 街雨落在门外</strong><br>
黄靴不动，雨和车声只经过这一段。
</td>
</tr>
</table>

《赤壁》的战区地图、阵营和事件随正文展开，回读会收起后文的结果。[《留门》只读示例](docs/DOWNLOADS.md#仅试读--reader-only)里，雨线只落在右侧湿路上。读者可以选「安静阅读」、暂停或静音；开启系统「减少动态效果」，插图保持静止。

## 用自己的小说，先做一页

1. **准备一章。** 下载并解压 [AI 创作入门包](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-agent-starter.zip)，把有权使用的 UTF-8 文本 `chapter.txt` 放在 `prompts/` **旁边**，用 Codex 或 Claude Code 打开这个目录。不用先安装制作台，也不需要 Taleprism 密钥。
2. **把这句话交给 Agent：**

   > 先读 chapter.txt、prompts/01-source.md 和 prompts/03-shot-plan.md。不改原文，不生图。选最多三处值得配图的段落，不适合就留白。每处抄出逐字原句，说明图放在哪里、此刻能揭示什么、哪些信息要留到后文。若是续图，注明沿用哪一幅、保留什么、为何改变。推断另列。先给我一页 Markdown 镜头方案，等我确认。

3. **检查第一份结果。** 拿方案中的一句回原文定位。假如这一段只写车铃声，画面或图注就不该先告诉读者骑车人是谁。你选定镜头之后，再用自己的工具生图；整章只保留文字也可以。只有聊天框，没有本地文件访问？[见附件与纯文字手顺](prompts/START-HERE.md#中文手顺)。

<a id="不必让每幅画都动"></a>

## 从一页方案到可分享的读本

镜头方案是作者的工作笔记，不是可以直接导入制作台的工程。想成书时，解压[制作台源码包](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-workbench-source.zip)，进入含 `start.sh` 的 `taleprism/` 目录，运行 `./start.sh`。首次需联网安装依赖（Python 3.11+、uv、Node.js 22.12+、npm），之后用 `./run.sh`。[安装说明](docs/快速上手.md)。

在「用自己的图文开始」导入原文，按需选插图、朗读、声景，或全不选。把已采用的素材放到对应段落，**从上一段读过来**，一起核对画面、图注、替代文字与声音有没有提前透露后文。

把**整个独立阅读器 ZIP** 发给读者；对方完整解压后打开 `index.html`，无需联网，也不会调用 AI。**可编辑工程 ZIP 自己留作备份**，不要把私人参考图和防剧透笔记当读本发出去。[从第一章到离线读本的完整步骤](docs/FIRST-CHAPTER.md)

<a id="拆开一部成品或者做自己的"></a>

## 作品、下载与版本

想拆开一部成品？[《赤壁》作品包](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-chibi-work.zip)适合看群像与战局，[《末班灯》作品包](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-last-light-work.zip)适合练习三镜头的人物、机位和道具连续性。**每部只需一包**：解压后打开 `Reader/index.html` 试读，要编辑则把同包的 `Project.zip` 导入制作台，不要导入外层 ZIP。《留门》和《留白处》只提供读本。

[v0.9.6 发布说明](https://github.com/Ethereal-Space-one/taleprism/releases/tag/v0.9.6) · [作品与下载清单](docs/DOWNLOADS.md)。这一版改进的是创作流程，没有重制已有作品，也没有替换在线《赤壁》。
