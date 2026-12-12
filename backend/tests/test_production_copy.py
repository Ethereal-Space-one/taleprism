"""Production -> reader -> actual offline ZIP, using synthetic text and a local image."""

import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from storygal.app import create_app
from storygal.portable_reader import DATA_TAG
from storygal.text import sha256

RAW = "第一章　归途\n风停了。\n站台上的灯亮着。".encode()


@pytest.fixture
def project(tmp_path):
    c = TestClient(create_app(tmp_path))
    p = c.post(
        "/api/projects", files={"file": ("novel.txt", RAW)}, data={"rights_status": "owned"}
    ).json()
    return c, p["id"]


def place(c, pid):
    r = c.app.state.reader
    out = io.BytesIO()
    Image.new("RGB", (80, 45), "teal").save(out, "PNG")
    asset = r.upload(pid, 0, out.getvalue(), "scene", "synthetic")
    r.accept(pid, r.load(pid)[0], asset["id"], "accepted")
    shot = {
        "id": "lamp",
        "title": "灯",
        "moment": "站台亮了",
        "after_byte": r.blocks(pid)[-1]["byte_end"],
        "image_asset_id": asset["id"],
        "evidence": "灯亮着",
        "framing": "近景",
        "avoid": "不出现下一段人物",
    }
    save_shot(c, pid, shot)
    assert apply(c, pid).json() == {"applied": 1}
    return shot


def save_shot(c, pid, shot):
    prod = c.app.state.production
    prod.save(pid, prod.load(pid)[0], sha256(RAW), {"shots": [shot]}, approve="lamp")


def edit(c, pid, **changes):
    r = c.app.state.reader
    revision, config = r.load(pid)
    config["illustrations"][0].update(changes)
    response = c.patch(f"/api/projects/{pid}/reader", json={"revision": revision, **config})
    assert response.is_success, response.text


def apply(c, pid, choices=(), **override):
    data = {
        "revision": c.app.state.production.load(pid)[0],
        "reader_revision": c.app.state.reader.load(pid)[0],
        "choices": list(choices),
    }
    return c.post(f"/api/projects/{pid}/production/apply", json=data | override)


def archive(c, pid, *, blocked=False, legacy=False):
    prefix = f"/api/projects/{pid}"
    jid = c.post(prefix + "/reader/exports").json()["job_id"]
    job = next(row for row in c.get(prefix + "/jobs").json() if row["id"] == jid)
    path = c.app.state.store.project_dir(pid) / "exports" / (jid + ".zip")
    if blocked:
        assert job["state"] == "failed" and "核对" in job["error"] and not path.exists()
        return
    assert job["state"] == "completed", job
    assert bool(job["result"].get("copy_notice")) == legacy
    assert job["result"]["archive_sha256"] == sha256(path.read_bytes())
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and z.read("storygal-source/original.txt") == RAW
        data = json.loads(z.read("reader.json"))
        manifest = json.loads(z.read("storygal-delivery.json"))
        assert manifest["versions"] == data["versions"]
        assert data["versions"]["reader_revision"] == c.app.state.reader.load(pid)[0]
        assert data["versions"]["production_revision"] == c.app.state.production.load(pid)[0]
        for name, item in manifest["files"].items():
            raw = z.read(name)
            assert item == {"sha256": sha256(raw), "bytes": len(raw)}
        embed = z.read("index.html").decode().split(DATA_TAG)[1].split("</script>")[0]
        assert json.loads(embed) == data
        assert b"reader_copy_bases" not in z.read("reader.json")
        for key, media in data["media"].items():
            assert sha256(z.read("media/" + key + ".png")) == media["sha256"]
        return data["config"]["illustrations"]


@pytest.mark.parametrize(
    "author,incoming,expected",
    [
        ({"title": "手写"}, {"moment": "新说明"}, ("手写", "新说明")),
        ({"description": "手写"}, {"title": "新标题"}, ("新标题", "手写")),
        ({"description": ""}, {}, ("灯", "")),
        ({"title": "相同"}, {"title": "相同"}, ("相同", "站台亮了")),
        ({}, {"moment": "界" * 301}, ("灯", "界" * 300)),
    ],
)
def test_fields_are_independent_and_apply_is_idempotent(project, author, incoming, expected):
    c, pid = project
    r = c.app.state.reader
    shot = place(c, pid)
    edit(c, pid, motion=None, **author)
    if incoming:
        save_shot(c, pid, shot | incoming)
    assert apply(c, pid).is_success
    first = r.load(pid)
    assert apply(c, pid).is_success and r.load(pid) == first
    (plate,) = archive(c, pid)
    assert (plate["title"], plate["description"]) == expected
    assert plate["motion"] is None
    assert all(plate[key] == shot[key] for key in ("after_byte", "image_asset_id"))


KEEP = {"shot_id": "lamp", "field": "title", "use": "reader"}
TAKE = {"shot_id": "lamp", "field": "description", "use": "shot"}


def test_review_is_atomic_revision_bound_and_remembers_the_shot_not_the_override(project):
    c, pid = project
    r = c.app.state.reader
    shot = place(c, pid)
    edit(c, pid, title="手写", description="手写说明")
    save_shot(c, pid, shot | {"title": "新标题", "moment": "新说明"})
    before = r.load(pid)
    response = apply(c, pid)
    assert response.status_code == 409
    fields = response.json()["conflicts"]
    assert [f["base"] for f in fields] == ["灯", "站台亮了"]
    assert apply(c, pid, [KEEP]).status_code == 409
    assert apply(c, pid, [KEEP, KEEP, TAKE]).status_code == 400
    assert apply(c, pid, [KEEP, TAKE, TAKE | {"shot_id": "missing"}]).status_code == 409
    assert r.load(pid) == before
    assert not c.get(f"/api/projects/{pid}/delivery").json()["ready_for_export"]
    archive(c, pid, blocked=True)
    edit(c, pid, title="二次手写")
    assert apply(c, pid, [KEEP, TAKE], reader_revision=before[0]).status_code == 409
    assert apply(c, pid, [KEEP, TAKE]).is_success
    after = r.load(pid)
    assert apply(c, pid).is_success and r.load(pid) == after
    (plate,) = archive(c, pid)
    assert (plate["title"], plate["description"]) == ("二次手写", "新说明")
    save_shot(c, pid, shot | {"title": "下一稿", "moment": "新说明"})
    assert apply(c, pid).json()["conflicts"][0]["base"] == "新标题"


def test_restored_copy_cannot_claim_a_trusted_baseline(project, tmp_path):
    c, pid = project
    place(c, pid)
    edit(c, pid, title="旧标题", description="旧图注")
    backup = c.get(f"/api/projects/{pid}/bundle")
    assert backup.is_success
    original = c
    c = TestClient(create_app(tmp_path / "other-installation"))
    restored = c.post("/api/project-bundles", files={"file": ("old.zip", backup.content)})
    assert restored.is_success, restored.text
    other = restored.json()["id"]
    assert any(
        "缺少上次应用记录" in w["detail"]
        for w in c.get(f"/api/projects/{other}/delivery").json()["warnings"]
    )
    snapshot = archive(c, other, legacy=True)
    shot = c.app.state.production.load(other)[1]["shots"][0]
    save_shot(c, other, shot | {"moment": "修改后重新确认的图注"})
    assert snapshot == archive(c, other, legacy=True)
    response = apply(c, other)
    assert response.status_code == 409
    assert [f["base"] for f in response.json()["conflicts"]] == [None, None]
    assert apply(c, other, [KEEP, TAKE | {"use": "reader"}]).is_success
    assert apply(c, other).is_success
    assert snapshot == archive(c, other)
    assert apply(original, pid).is_success


def test_plain_reader_stays_text_only(project):
    c, pid = project
    assert archive(c, pid) == []


def test_reader_removal_retires_baseline_and_unselected_shot_is_not_silently_dropped(project):
    c, pid = project
    r = c.app.state.reader
    shot = place(c, pid)
    edit(c, pid, description="作者保留的文字")
    before = r.load(pid)
    second = shot | {"id": "wind", "after_byte": r.blocks(pid)[1]["byte_end"], "evidence": "风停了"}
    save = c.app.state.production
    save.save(pid, save.load(pid)[0], sha256(RAW), {"shots": [second]}, approve="wind")
    assert apply(c, pid).status_code == 400
    assert r.load(pid) == before
    r.save(pid, before[0], before[1] | {"illustrations": []})
    r.save(pid, r.load(pid)[0], before[1])
    save_shot(c, pid, shot)
    assert apply(c, pid).json()["conflicts"][0]["base"] is None


def test_incoming_only_change_needs_apply_before_export_and_stale_choices_are_rejected(project):
    c, pid = project
    shot = place(c, pid)
    save_shot(c, pid, shot | {"title": "新标题"})
    archive(c, pid, blocked=True)
    edit(c, pid, title="手写")
    conflict = apply(c, pid).json()
    assert len(conflict["conflicts"]) == 1
    save_shot(c, pid, shot | {"title": "更新标题"})
    assert apply(c, pid, [KEEP], revision=conflict["revision"]).status_code == 409
    assert apply(c, pid, [KEEP]).is_success
    assert archive(c, pid)[0]["title"] == "手写"


def test_removing_unedited_shot_does_not_cause_revision_churn_after_restart(project, tmp_path):
    c, pid = project
    first = place(c, pid)
    other = first | {
        "id": "wind",
        "after_byte": c.app.state.reader.blocks(pid)[1]["byte_end"],
        "evidence": "风停了",
    }
    prod = c.app.state.production
    prod.save(pid, prod.load(pid)[0], sha256(RAW), {"shots": [first, other]}, approve="wind")
    assert apply(c, pid).json() == {"applied": 2}
    save_shot(c, pid, first)
    assert apply(c, pid).json() == {"applied": 1}
    edit(c, pid, title="我保留的标题")
    before = c.app.state.reader.load(pid)
    restart = TestClient(create_app(tmp_path))
    assert apply(restart, pid).json() == {"applied": 1}
    assert restart.app.state.reader.load(pid) == before
