import type { Job } from './api'

const decisions: Record<string, string> = {
  still: '已选择静图',
  motion: '已记录动效判断',
  deferred: '已决定暂不制作',
  unassessed: '没有动静判断记录，请在逐幅审图中核对',
  'needs-review': '审图判断与成品不一致，请回到逐幅审图核对',
}

export function ReaderPackageNote() {
  return (
    <p className="asset-helper">
      分享前请核对：阅读器 ZIP 含完整原文、原文件名和已采用的素材。工程 ZIP
      还保留草稿和制作记录，请勿当作读本转发。
    </p>
  )
}

export function ReaderHealth({ result }: { result: NonNullable<Job['result']> }) {
  const health = result.reader_health
  const pending = health?.motion.filter((p) => ['unassessed', 'needs-review'].includes(p.decision))
  return (
    <details className="integrity">
      <summary>读本体检单{pending?.length ? ` · ${pending.length} 幅插图待核对` : ''}</summary>
      {health ? (
        <>
          <p>
            已从离线 ZIP 读回 {health.paragraphs} 段正文，逐段核对文字和落点；
            {health.images} 份图像、{health.audio} 份音频与采用的文件一致。
          </p>
          <p>
            原稿 SHA-256：<code>{health.original_sha256}</code>
          </p>
          {health.motion.length > 0 ? (
            <ul>
              {health.motion.map((p) => (
                <li key={p.plate}>
                  第 {p.paragraph} 段后 · {p.title}：{decisions[p.decision]}
                </li>
              ))}
            </ul>
          ) : (
            <p>没有采用段后插图，不要求添加动效。</p>
          )}
          <p>这是导出时的记录，不代替实际试读或人工签核。</p>
        </>
      ) : (
        <p>旧导出没有体检单，仍可阅读。重新导出即可检查当前版本。</p>
      )}
    </details>
  )
}
