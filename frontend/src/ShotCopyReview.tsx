import { useState } from 'react'

type CopyKey = { shot_id: string; field: 'title' | 'description' }
type CopySide = 'reader' | 'shot'
export type CopyChoice = CopyKey & { use: CopySide }
export type CopyReview = {
  revision: number
  reader_revision: number
  conflicts: (CopyKey & { base: string | null; reader: string; shot: string })[]
}

// A text conflict is a review request, never a successful apply (including on old clients).
export async function applyShots(
  prefix: string,
  revision: number,
  readerRevision: number,
  choices?: CopyChoice[],
): Promise<{ applied: number } | CopyReview> {
  const response = await fetch(prefix + '/production/apply', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ revision, reader_revision: readerRevision, choices }),
  })
  const body = await response.json()
  if (response.status === 409 && body.conflicts?.length) return body
  if (!response.ok || !body.applied)
    throw new Error(typeof body.detail === 'string' ? body.detail : '应用未完成，请重试。')
  return body
}

export function ShotCopyReview({
  review,
  shotTitles,
  submit,
  cancel,
}: {
  review: CopyReview
  shotTitles: Map<string, string>
  submit: (choices: CopyChoice[]) => void
  cancel: () => void
}) {
  const [picked, setPicked] = useState<Partial<Record<number, CopySide>>>({})
  const remaining = review.conflicts.length - Object.keys(picked).length
  return (
    <section className="shot-copy-review" aria-label="核对插图文字">
      <h3>核对插图文字</h3>
      <p role="status">尚未应用任何镜头。请为每处差异选择要放进读本的文字，还剩 {remaining} 项。</p>
      {review.conflicts.map((item, i) => (
        <fieldset key={item.shot_id + ':' + item.field}>
          <legend>
            {shotTitles.get(item.shot_id)} · {item.field === 'title' ? '插图名称' : '图片说明'}
          </legend>
          <p>
            {item.base === null
              ? '没有上次应用记录，请核对两个版本。'
              : '上次应用的分镜：' + (item.base || '（空）')}
          </p>
          <div className="production-fields">
            {(['reader', 'shot'] as const).map((side) => (
              <label key={side}>
                <span>
                  <input
                    type="radio"
                    name={'copy-' + i}
                    checked={picked[i] === side}
                    onChange={() => setPicked((old) => ({ ...old, [i]: side }))}
                  />
                  {side === 'reader' ? '保留阅读器文字' : '采用新分镜文字'}
                </span>
                <span>{item[side] || '（空）'}</span>
              </label>
            ))}
          </div>
        </fieldset>
      ))}
      <div className="production-toolbar">
        <button
          disabled={remaining > 0}
          onClick={() =>
            submit(
              review.conflicts.map(({ shot_id, field }, i) => ({
                shot_id,
                field,
                use: picked[i]!,
              })),
            )
          }
        >
          确认选择并应用
        </button>
        <button onClick={cancel}>暂不应用</button>
      </div>
    </section>
  )
}
