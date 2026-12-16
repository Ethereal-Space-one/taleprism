"""Mutate the delivered bytes, not the source project or the signed historical examples."""

import io
import json
import zipfile

import pytest
from test_paragraph_narration import export
from test_plate_screening_workbench import MARK, decision, state
from test_reader_motion import RAW, motion, save
from test_reader_motion import project as project  # noqa: PLC0414 -- pytest fixture

from storygal import reader_export
from storygal.portable_reader import TEMPLATE, embed_story
from storygal.reader_health import inspect_export
from storygal.text import sha256


@pytest.fixture
def delivery(project):
    c, pid, reader, _, config = project
    base = f"/api/projects/{pid}"
    assert save(project, config).is_success
    res = c.post(
        base + "/reader/soundscapes",
        json={
            "revision": reader.load(pid)[0],
            "byte_start": reader.blocks(pid)[1]["byte_start"],
            "evidence": "雨点落进院里的水洼",
            "rain": True,
        },
    )
    assert res.is_success, res.text
    take = res.json()["takes"][0]["id"]
    assert c.patch(
        base + "/reader/soundscapes/" + take,
        json={"revision": res.json()["revision"], "status": "accepted"},
    ).is_success
    job = export(c, base)
    assert job["state"] == "completed", job
    with zipfile.ZipFile(io.BytesIO(c.get(job["result"]["download_url"]).content)) as z:
        files = {name: z.read(name) for name in z.namelist()}
    return files, job["result"]["reader_health"]


@pytest.mark.parametrize(
    ("fault", "at"),
    [
        ("word", "第 2 段"),
        ("run", "显示文字片段"),
        ("indent", "换行或缩进"),
        ("bad-offset", "rain-court"),
        ("wrong-paragraph", "rain-court"),
        ("move-sound", "第 2 段"),
        ("drop-wav", "第 2 段声景"),
        ("drop-png", "第 3 段后的插图"),
        ("embedded", "index.html"),
        ("original", "sha256"),
    ],
)
def test_offline_mutations_are_localized(delivery, fault, at):
    files, _ = delivery
    expected = json.loads(files["reader.json"])
    book = json.loads(files["reader.json"])
    block = book["blocks"][1]
    plate = book["config"]["illustrations"][0]
    if fault == "word":
        block["text"] = block["text"].replace("雨点", "云点")
    elif fault == "run":
        block["runs"][0]["text"] += "云"
    elif fault == "indent":
        block["source_gap_before"] += "  "
    elif fault == "bad-offset":
        plate["after_byte"] -= 1
    elif fault == "wrong-paragraph":
        plate["after_byte"] = block["byte_end"]  # Legitimate boundary, wrong adopted paragraph.
    elif fault == "move-sound":
        book["blocks"][2]["soundscape"] = block.pop("soundscape")
    elif fault.startswith("drop-"):
        del files[next(n for n in files if n.endswith("." + fault[5:]))]
    elif fault == "original":
        files["storygal-source/original.txt"] += b"!"
    files["reader.json"] = json.dumps(book, ensure_ascii=False).encode()
    if fault == "embedded":
        block["text"] += "！"
    files["index.html"] = embed_story(TEMPLATE, book).encode()

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as altered:
        for name, raw in files.items():
            altered.writestr(name, raw)
    with zipfile.ZipFile(output) as z, pytest.raises(ValueError, match=at):
        inspect_export(
            z,
            expected,
            expected["project"],
            expected["config"]["illustrations"],
            inventory=json.loads(files["storygal-delivery.json"]),
        )


def test_reader_job_reports_private_screening_without_publishing_notes(project, delivery):
    files, health = delivery
    assert health == {
        "paragraphs": 4,
        "images": 1,
        "audio": 1,
        "original_sha256": sha256(RAW),
        "motion": [
            {"plate": "rain-court", "title": "潮雨", "paragraph": 3, "decision": "unassessed"}
        ],
    }
    c, pid, _, _, _ = project
    base = f"/api/projects/{pid}"
    assert decision(c, base, state(c, base)).is_success
    next_job = export(c, base)
    assert next_job["result"]["reader_health"]["motion"][0]["decision"] == "still"
    assert MARK not in json.dumps(next_job["result"]["reader_health"])
    with zipfile.ZipFile(io.BytesIO(c.get(next_job["result"]["download_url"]).content)) as z:
        assert z.read("reader.json") == files["reader.json"]
        assert z.read("index.html") == files["index.html"]


@pytest.mark.parametrize(
    ("mode", "reported"),
    [
        ("static", "still"),
        ("draft", "unassessed"),
        ("reviewed", "motion"),
    ],
)
def test_static_is_valid_but_a_draft_projected_to_static_is_not_an_assessment(
    project, mode, reported
):
    c, pid, _, _, config = project
    config["illustrations"][0]["motion"] = (
        None if mode == "static" else motion(project, reviewed=mode == "reviewed")
    )
    assert save(project, config).is_success
    job = export(c, f"/api/projects/{pid}")
    assert job["state"] == "completed", job
    assert job["result"]["reader_health"]["motion"][0]["decision"] == reported


def test_failure_keeps_last_download_and_cleans_partial(project, monkeypatch):
    from storygal import reader_export

    c, pid, reader, _, cfg = project
    assert save(project, cfg).is_success
    base = f"/api/projects/{pid}"
    good = export(c, base)
    before = c.get(good["result"]["download_url"]).content
    original_write = zipfile.ZipFile.write

    def omit_image(z, filename, *args, **kwargs):
        if not str(filename).endswith(".png"):
            return original_write(z, filename, *args, **kwargs)

    monkeypatch.setattr(reader_export.zipfile.ZipFile, "write", omit_image)
    failed = export(c, base)
    assert failed["state"] == "failed" and "第 3 段" in failed["error"], failed
    assert c.get(good["result"]["download_url"]).content == before
    assert not any(
        failed["id"] in f.name for f in (reader.store.project_dir(pid) / "exports").iterdir()
    )


def test_missing_author_audio_names_affected_paragraph_and_keeps_old_download(project, delivery):
    c, pid, reader, _, _ = project
    base = f"/api/projects/{pid}"
    good = c.get(base + "/jobs").json()[0]
    aid = c.get(base + "/reader/content").json()["blocks"][1]["soundscape"]["id"]
    reader.soundscapes.path(pid, aid).unlink()  # Only this fixture's generated WAV.
    failed = export(c, base)
    assert (
        failed["state"] == "failed" and "第 2 段" in failed["error"] and "声景" in failed["error"]
    )
    assert c.get(good["result"]["download_url"]).is_success


@pytest.mark.parametrize(
    ("damage", "filename", "location"),
    [
        ("replace", "assets/reader.js", "assets/reader.js"),
        ("replace", "assets/reader.css", "assets/reader.css"),
        ("replace", "storygal-delivery.json", "清单"),
        ("duplicate", "index.html", "重复"),
    ],
)
def test_valid_crc_does_not_prove_a_complete_reader(project, monkeypatch, damage, filename, location):
    """A writer can emit a well-formed ZIP with the wrong runtime or a duplicate member."""
    import warnings

    c, pid, reader, _, cfg = project
    assert save(project, cfg).is_success
    base = f"/api/projects/{pid}"
    good = export(c, base)["result"]
    before = c.get(good["download_url"]).content
    original = zipfile.ZipFile.write

    def change_entry(z, path, arcname, *args, **kwargs):
        if str(arcname).replace("\\", "/") == filename:
            if damage == "replace":
                # Preserve length: a size-only comparison is not sufficient either.
                data = path.read_bytes()
                return z.writestr(filename, bytes([data[0] ^ 1]) + data[1:])
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Duplicate name")
                z.writestr(filename, b"earlier copy")
                return original(z, path, arcname, *args, **kwargs)
        return original(z, path, arcname, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "write", change_entry)
    failed = export(c, base)
    assert failed["state"] == "failed", failed["state"]
    assert location in failed["error"], failed["error"]
    assert c.get(good["download_url"]).content == before
    assert not any(
        failed["id"] in p.name for p in (reader.store.project_dir(pid) / "exports").iterdir()
    )


@pytest.mark.parametrize("name", ["reader.js", "reader.css", "runtime-checksums.json"])
@pytest.mark.parametrize("damage", ["missing", "corrupt"])
def test_reader_runtime_preflight_and_failed_export_preserve_last_zip(project, name, damage):
    c, pid, _, _, config = project
    assert save(project, config).is_success
    base = f"/api/projects/{pid}"
    previous = export(c, base)
    assert previous["state"] == "completed", previous
    url = previous["result"]["download_url"]
    original = c.get(url).content
    assert original.startswith(b"PK")
    assert c.get(base + "/delivery").json()["ready_for_export"]

    asset = reader_export.REPO / "frontend/dist/reader" / name
    valid = asset.read_bytes()
    if damage == "missing":
        asset.unlink()
    else:
        asset.write_bytes(b"incomplete")
    state = c.get(base + "/delivery").json()
    engine = next(check for check in state["checks"] if check["id"] == "engine")
    assert not state["ready_for_export"] and not engine["passed"]
    assert name in engine["detail"]
    failed = export(c, base)
    assert failed["state"] == "failed", failed
    assert engine["detail"] in failed["error"]
    assert c.get(base + "/delivery").json()["latest"]["id"] == previous["id"]
    assert c.get(url).content == original

    asset.write_bytes(valid)
    assert c.get(base + "/delivery").json()["ready_for_export"]
