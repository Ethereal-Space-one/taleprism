# ![Taleprism](docs/media/taleprism-chibi-title.webp)

[简体中文](README.md) · **English**

**Taleprism turns a chapter into an illustrated, offline edition without rewriting the prose.** The author decides which passage needs a picture and which line the reader must reach before a sound can play.

[**Read Chibi (Red Cliffs) online →**](https://ethereal-space-one.github.io/taleprism/) No installation needed. Here to make your own? [Start with one chapter](#start-with-one-chapter).

![Chibi’s original cover: two figures look out across the river at dusk](docs/media/chibi-cover.webp)

*Chibi (Red Cliffs) · The actual reader cover*

## One image, one sound

In *Chibi*, search for `旗旛轉動` and choose **听此处声景 · 风声** at the end of the passage. The synthesized wind belongs to that line, not the whole chapter. The still frame of the tent appears a little later. Reading forward can trigger cues automatically; jumping ahead does not play all the cues you skipped.

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/media/chibi-wind-in-tent.webp" alt="Chibi: fabric stirs inside a tent while a lamp lights the table" width="100%"><br>
<strong>Chibi · The wind enters first</strong><br>
You hear the wind only as the flags begin to turn.
</td>
<td width="50%" valign="top">
<img src="docs/media/the-door-left-open.webp" alt="The Door Left Open: yellow boots sit on the dry threshold of a shoe repair shop" width="100%"><br>
<strong>The Door Left Open · Rain outside</strong><br>
The boots stay still. Rain and a passing car belong to one passage.
</td>
</tr>
</table>

Chibi’s map, factions and events unfold with the prose. Going back hides later outcomes again. In the [reader-only edition of *The Door Left Open*](docs/DOWNLOADS.md#仅试读--reader-only), only the wet road on the right moves. Readers can choose quiet reading, pause, mute sound or use the system’s reduced-motion setting to keep illustrations still.

## Start with one chapter

1. **Bring a chapter you have the right to use.** Extract the [AI Author Starter](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-agent-starter.zip). Save the UTF-8 text as `chapter.txt` **next to** the `prompts/` folder and open that directory in Codex or Claude Code. No workbench installation or Taleprism key is needed yet.
2. **Give your agent this prompt:**

   > Read chapter.txt, prompts/01-source.md and prompts/03-shot-plan.md. Keep the source unchanged and do not generate images. Pick up to three places where a picture would help; none is fine. For each, quote the exact line, place the picture and say what it may reveal now and what must wait. For a continuation, name the chosen reference frame, what stays and why anything changes. Separate inference from fact. Give me a one-page Markdown shot plan and wait for my review.

3. **Check the first result.** Find one quoted line in your original. If all the reader has heard is a bicycle bell, neither the picture nor its caption should identify the rider yet. Generate art with your chosen tools only after you select a moment. A text-only chapter is also a finished choice. [Use the attachment or text-only walkthrough](prompts/START-HERE.md#english-walkthrough) if your agent cannot open a local folder.

<a id="not-every-picture-needs-to-move"></a>

## From the plan to a book you can share

The Markdown plan is an author’s note, not an importable project. To make the book, extract the [workbench source ZIP](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-workbench-source.zip), open its `taleprism/` directory containing `start.sh` and run `./start.sh`. First setup needs a connection, Python 3.11+, uv, Node.js 22.12+ and npm. Use `./run.sh` for later sessions. [Setup details (Chinese)](docs/快速上手.md).

Choose **用自己的图文开始** (“Start with your own text and image”), import the source, then choose illustration, narration, ambience or none. Place the media you adopt and **read in from one paragraph earlier**. Check the image, caption, alt text and sound for details the reader shouldn’t know yet.

Send the **whole standalone reader ZIP**. The recipient extracts it and opens `index.html`; reading works offline and does not call AI. **Keep the editable project ZIP as your private backup**, not as the reader download. [First chapter to offline reader: full walkthrough](docs/FIRST-CHAPTER.md#in-english)

<a id="open-a-finished-work-or-make-your-own"></a>

## Works, downloads and releases

Open the [Chibi bundle](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-chibi-work.zip) to see how an ensemble and a battle unfold, or the [Last Light bundle](https://github.com/Ethereal-Space-one/taleprism/releases/download/v0.9.6/taleprism-last-light-work.zip) to study character, camera and prop continuity across three shots. **One ZIP per work:** extract it and open `Reader/index.html` to read; to edit, import the enclosed `Project.zip`, not the outer archive. *The Door Left Open* and *The Margin* are reader-only.

[v0.9.6 release notes](https://github.com/Ethereal-Space-one/taleprism/releases/tag/v0.9.6) · [Works and downloads](docs/DOWNLOADS.md#works-and-downloads). This release changed the authoring workflow; it did not rebuild the existing books or replace the live Chibi edition.
