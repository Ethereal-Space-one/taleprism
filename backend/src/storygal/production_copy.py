"""Merge only the public-facing text of previously placed storyboard illustrations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .review import ConflictError


class CopyChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shot_id: str = Field(min_length=1, max_length=64)
    field: Literal["title", "description"]
    use: Literal["reader", "shot"]


class CopyConflict(ConflictError):
    def __init__(self, conflicts):
        super().__init__("插图文字需要逐项选择。本次尚未应用任何镜头。")
        self.conflicts = conflicts


def shot_copy(shot):
    return {"title": shot["title"], "description": shot["moment"][:300]}


def load_bases(store, pid):
    # Only an apply on this installation can establish a trusted baseline. Neither
    # editable reader JSON nor a restored bundle can claim that text was generated.
    with store.db() as db:
        return {
            row["plate_id"]: {"title": row["title"], "description": row["description"]}
            for row in db.execute("SELECT * FROM reader_copy_bases WHERE project_id=?", (pid,))
        }


def save_bases(db, pid, bases):
    db.executemany(
        "INSERT OR REPLACE INTO reader_copy_bases(project_id,plate_id,title,description) "
        "VALUES(?,?,?,?)",
        [(pid, key, value["title"], value["description"]) for key, value in bases.items()],
    )


def merge_copy(plates, incoming, bases, choices):
    """Return the entire resolved set or fail without applying even one field."""
    resolutions = {(c.shot_id, c.field): c.use for c in choices}
    if len(resolutions) != len(choices):
        raise ValueError("同一项插图文字不能重复选择。")
    result = {}
    conflicts = []
    for key, new in incoming.items():
        merged = result[key] = new.copy()
        if key not in plates:
            continue
        for field, value in new.items():
            current = plates[key].get(field, "")
            base = bases.get(key, {}).get(field)
            if current == value or current == base:
                continue
            if base == value:
                merged[field] = current
                continue
            # Both changed, or this is an old project with no trustworthy base.
            shot_id = key.removeprefix("plan-")
            use = resolutions.pop((shot_id, field), None)
            if use == "reader":
                merged[field] = current
            elif use is None:
                conflicts.append(
                    {
                        "shot_id": shot_id,
                        "field": field,
                        "base": base,
                        "reader": current,
                        "shot": value,
                    }
                )
    if resolutions:
        raise ConflictError("插图文字核对项已变，请重新应用。")
    if conflicts:
        raise CopyConflict(conflicts)
    return result


def validate_copy(plate, shot, bases):
    """Reader edits are valid; a change to the underlying shot needs reapplication."""
    base = bases.get(plate["id"])
    for field, value in shot_copy(shot).items():
        if value == plate.get(field, ""):
            continue
        if base is None:
            # A legacy/portable project can still export its existing arrangement
            # as-is. Re-applying a shot, however, always requires a choice.
            return False
        if value != base[field]:
            raise ValueError(
                "插图名称或图片说明尚未核对，请到「章节制作方案」应用已确认镜头并核对文字。"
            )
    return True
