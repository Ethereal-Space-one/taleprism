"""Check the actual offline ZIP before exposing its download. No author notes enter the archive."""

import hashlib
import json
from collections import defaultdict
from zipfile import BadZipFile

from . import plate_screening as screening
from .portable_reader import DATA_TAG
from .reader import paragraphs
from .text import sha256


def require(ok, detail):
    if not ok:
        raise ValueError("读本体检：" + detail)


def check_rows(book, source, expected):
    """Use original paragraph boundaries, not a second copy of the exported block list."""
    originals = paragraphs(source)
    blocks = book["blocks"]
    require(len(blocks) == len(originals), "正文段落数量不一致，请按原文重新导出。")
    uses = defaultdict(list)
    previous = 0
    for n, (block, original, selected) in enumerate(
        zip(blocks, originals, expected["blocks"], strict=True), 1
    ):
        loc = f"第 {n} 段"
        start, end = original["byte_start"], original["byte_end"]
        for k in ("byte_start", "byte_end", "text", "id"):
            require(block.get(k) == original[k], f"{loc}：正文或字节落点与原文不一致（{k}）。")
        require(
            block.get("source_gap_before") == source[previous:start].decode(),
            f"{loc}：换行或缩进不一致。",
        )
        previous = end
        cursor = start
        for run in block["runs"]:
            left, right = run["byte_start"], run["byte_end"]
            require(
                left == cursor
                and left < right <= end
                and source[left:right] == run["text"].encode(),
                f"{loc}：显示文字片段或边界与原文不一致。",
            )
            cursor = right
            if run.get("take_id"):
                uses[run["take_id"]].append((loc + "对白", "audio"))
        require(cursor == end, f"{loc}：显示文字片段不完整。")
        for role, label in (("narration", "朗读"), ("soundscape", "声景"), ("audio", "对白")):
            require(
                block.get(role) == selected.get(role), f"{loc}：{label}与已采用的段落落点不一致。"
            )
        for role, label in (("narration", "朗读"), ("soundscape", "声景")):
            if cue := block.get(role):
                uses[cue["id"]].append((loc + label, "audio"))
        for cue in block.get("audio", []):
            uses[cue["take_id"]].append((loc + "对白", "audio"))
    return originals, uses


def motion_summary(book, source, sheet, author_plates, image_bytes):
    # Reuse the existing editable worksheet's byte/image/position reconciliation.
    # A null playback projection may have originated from an unreviewed recipe.
    if not author_plates:
        return []
    current = screening.make_worksheet(book, source, image_bytes)
    carriers = screening.carriers_for_book(book, current, source)
    reviewed = {}
    if sheet:
        reconciled, _ = screening.reconcile(current, sheet)
        reviewed = {
            r["plate_id"]: r
            for r in screening.assess(current, reconciled, source, carriers=carriers)["plates"]
        }
    paragraph_by_end = {p["byte_end"]: n for n, p in enumerate(book["blocks"], 1)}
    rows = []
    for plate in author_plates:
        pid = plate["id"]
        record = reviewed.get(pid)
        if record and record["decision"] != "unassessed":
            decision = record["decision"] if not record["errors"] else "needs-review"
        elif "motion" in plate and plate["motion"] is None:
            decision = "still"  # Author chose static; not human sign-off.
        elif (plate.get("motion") or {}).get("reviewed") and pid in carriers:
            decision = "motion"
        else:
            decision = "unassessed"
        rows.append(
            {
                "plate": pid,
                "title": plate["title"],
                "paragraph": paragraph_by_end[plate["after_byte"]],
                "decision": decision,
            }
        )
    return rows


def inspect_export(z, expected, project, author_plates, worksheet=None, *, inventory):
    """Inspect a newly built Reader ZIP against the live project's selected publication snapshot."""

    def read(name):
        try:
            return z.read(name)
        except (KeyError, BadZipFile):
            raise ValueError(f"读本体检：离线包缺少或损坏 {name}，请重新导出。") from None

    names = z.namelist()
    require(len(names) == len(set(names)), "离线包内有重复文件名，请重新导出。")
    book = json.loads(read("reader.json"))
    html = read("index.html").decode()
    require(html.count(DATA_TAG) == 1, "离线入口缺少唯一正文数据区。")
    payload = html.partition(DATA_TAG)[2].partition("</script>")[0]
    require(json.loads(payload) == book, "打开 index.html 看到的内容与 reader.json 不一致。")
    source = read("storygal-source/source.utf8.txt")
    for field, blob in (
        ("sha256", read("storygal-source/original.txt")),
        ("canonical_sha256", source),
    ):
        require(
            sha256(blob) == project[field] == book["project"][field], f"原稿指纹不一致（{field}）。"
        )
    blocks, uses = check_rows(book, source, expected)
    ends = {p["byte_end"]: i for i, p in enumerate(blocks, 1)}
    conf = book["config"]
    for i, p in enumerate(conf.get("illustrations", [])):
        pos = p["after_byte"]
        label = "插图 " + p["id"]
        require(pos in ends, f"{label}：位置 {pos} 不在完整段落之后。")
        planned = expected["config"]["illustrations"]
        require(i < len(planned) and p == planned[i], f"{label}：图或段落与已采用的编排不一致。")
        uses[p["image_asset_id"]].append((f"第 {ends[pos]} 段后的{label}", "image"))
    require(book == expected, "离线读本与已采用的编排不一致，请重新生成。")
    if conf.get("cover_asset_id"):
        uses[conf["cover_asset_id"]].append(("封面", "image"))
    for s in conf.get("scenes", []):
        uses[s["asset_id"]].append(("场景 " + s["id"], "image"))
    for p in book["presentations"]:
        uses[p["image_asset_id"]].append(("呈现 " + p["id"], "image"))
        for cast in p["cast"]:
            uses[cast["figure_asset_id"]].append(("呈现 " + p["id"], "figure"))
    for c in book["characters"].values():
        if c.get("figure_id"):
            uses[c["figure_id"]].append(("人物 " + c["id"], "figure"))
    media = book["media"]
    for aid, references in uses.items():
        loc = references[0][0]
        require(
            aid in media and all(media[aid]["type"] == k for _, k in references),
            f"{loc}：素材 {aid} 缺失或类型不符。",
        )

    # Verify the bytes that were actually compressed, not only their CRC. Keep
    # media diagnostics tied to the paragraph even if an entry is missing.
    labels = {}
    files = inventory["files"]
    for aid, asset in media.items():
        loc = uses[aid][0][0] if uses[aid] else "素材表"
        ext = ".wav" if asset["type"] == "audio" else ".png"
        path = f"media/{aid}{ext}"
        require(asset["url"] == "./" + path, f"{loc}：素材 {aid} 不是包内地址。")
        require(
            files.get(path, {}).get("sha256") == asset["sha256"],
            f"{loc}：{path} 与已采用的文件不一致。",
        )
        labels[path] = loc
    manifest = "storygal-delivery.json"
    require(
        read(manifest) == json.dumps(inventory, ensure_ascii=False, indent=2).encode(),
        "离线包内的交付清单与导出时不一致。",
    )
    for path, entry in files.items():
        label = labels.get(path, "离线包")
        try:
            with z.open(path) as item:
                actual = hashlib.file_digest(item, "sha256").hexdigest()
        except (KeyError, BadZipFile):
            raise ValueError(f"读本体检：{label}缺少或损坏 {path}。") from None
        require(
            actual == entry["sha256"] and z.getinfo(path).file_size == entry["bytes"],
            f"{label}：{path} 与交付清单不一致。",
        )
    require(set(names) == set(files) | {manifest}, "离线包文件与交付清单不一致。")
    rows = motion_summary(
        book, source, worksheet, author_plates, lambda aid: read(media[aid]["url"][2:])
    )
    return {
        "paragraphs": len(blocks),
        "images": sum(a["type"] in ("image", "figure") for a in media.values()),
        "audio": sum(a["type"] == "audio" for a in media.values()),
        "original_sha256": project["sha256"],
        "motion": rows,
    }
