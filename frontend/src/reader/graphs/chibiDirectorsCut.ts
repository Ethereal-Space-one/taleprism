import type { ReaderContent } from '../../reader-types'
import { verifiedPlateEntry, type PlatePresentation } from '../platePresentation'
import { chibiPlatePresentation } from './chibiPlatePresentation'

export type ChibiSound = readonly [water: number, wind: number, fire: number]

export type ChibiDirection = {
  id: string
  look: 'ink' | 'fire'
  transition?: 'mist' | 'wind' | 'embers'
  sound: ChibiSound
}

const directions: readonly ChibiDirection[] = [
  { id: 'river-overlook', look: 'ink', transition: 'mist', sound: [0.58, 0.12, 0] },
  { id: 'wind-in-tent', look: 'ink', transition: 'wind', sound: [0.31, 0.73, 0] },
  { id: 'huanggai-departure', look: 'ink', sound: [0.64, 0.43, 0] },
  { id: 'fire-panorama', look: 'fire', transition: 'embers', sound: [0.42, 0.48, 0.79] },
  { id: 'retreat-column', look: 'ink', sound: [0.05, 0.27, 0.06] },
  { id: 'huarong-encounter', look: 'ink', sound: [0, 0.08, 0] },
]

const opening: ChibiSound = [0.34, 0.07, 0]

export function chibiDirectorsCut(
  data: ReaderContent,
  presentations: ReadonlyMap<string, PlatePresentation>,
) {
  const plates = data.config.illustrations ?? []
  if (data.config.map_profile !== 'chibi' || plates.length < directions.length) return null
  const byPlate = new Map<string, ChibiDirection>()
  const score: { after: number; sound: ChibiSound }[] = []
  for (const direction of directions) {
    const reference = chibiPlatePresentation.plates.find((plate) => plate.id === direction.id)
    const plate = plates.find((p) => p.id === direction.id || p.id === reference?.appliedId)
    const verified = plate && verifiedPlateEntry(data, plate, chibiPlatePresentation)
    const placement = plate && presentations.get(plate.id)
    // A clipped or substituted verse would move the animation and audio forward.
    const verseEnd =
      verified && 'displayAfter' in verified
        ? verified.displayAfter?.paragraphs.at(-1)?.end
        : undefined
    if (
      !plate ||
      !verified ||
      !placement ||
      (verseEnd && placement.disclosureByte < verseEnd) ||
      placement.disclosureByte <= (score.at(-1)?.after ?? -1)
    ) {
      return null
    }
    byPlate.set(plate.id, direction)
    score.push({ after: placement.disclosureByte, sound: direction.sound })
  }
  score.reverse()
  return {
    byPlate,
    soundAt(byte: number): ChibiSound {
      return score.find((beat) => byte >= beat.after)?.sound ?? opening
    },
  }
}
