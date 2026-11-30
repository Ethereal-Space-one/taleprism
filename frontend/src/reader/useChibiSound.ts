import { useEffect, useRef, useState } from 'react'
import type { ChibiSound } from './graphs/chibiDirectorsCut'

const silence: ChibiSound = [0, 0, 0]

function createSound() {
  const context = new AudioContext()
  const buffer = context.createBuffer(1, context.sampleRate * 5, context.sampleRate)
  const samples = buffer.getChannelData(0)
  let slow = 0
  for (let n = 0; n < samples.length; n++) {
    const noise = Math.random() * 2 - 1
    slow = 0.94 * slow + 0.06 * noise
    const position = n / samples.length
    const seam = Math.min(1, position * 38, (1 - position) * 38)
    samples[n] = seam * (slow * (0.72 + 0.18 * Math.sin(position * Math.PI * 4)) + noise * 0.26)
  }
  const source = context.createBufferSource()
  source.buffer = buffer
  source.loop = true

  const channels = [
    { type: 'lowpass', frequency: 340, volume: 0.19 },
    { type: 'bandpass', frequency: 740, volume: 0.086 },
    { type: 'highpass', frequency: 2400, volume: 0.095 },
  ] as const
  const gains = channels.map(({ type, frequency }) => {
    const band = context.createBiquadFilter()
    band.type = type
    band.frequency.value = frequency
    band.Q.value = 0.56
    const gain = context.createGain()
    gain.gain.value = 0
    source.connect(band).connect(gain).connect(context.destination)
    return gain.gain
  })
  source.start()

  return {
    resume: () => context.resume(),
    levels(levels: ChibiSound | null, immediate: boolean) {
      const now = context.currentTime
      gains.forEach((gain, index) => {
        const target = (levels ?? silence)[index] * channels[index].volume
        gain.cancelScheduledValues(now)
        if (immediate) gain.setValueAtTime(target, now)
        else gain.setTargetAtTime(target, now, levels ? 0.64 : 0.14)
      })
    },
    close: () => context.close(),
  }
}

/** Create and resume the audio graph only in response to a reader's gesture. */
export function useChibiSound(levels: ChibiSound | null, muted: boolean) {
  const engine = useRef<ReturnType<typeof createSound> | null>(null)
  const latest = useRef({ levels, muted })
  latest.current = { levels, muted }
  const [needsGesture, setNeedsGesture] = useState(false)
  const update = () => {
    const current = latest.current
    const silent = current.muted || document.hidden
    engine.current?.levels(silent ? null : current.levels, silent)
  }

  useEffect(() => {
    update()
  }, [levels, muted])

  useEffect(() => {
    const hide = () => engine.current?.levels(null, true)
    document.addEventListener('visibilitychange', update)
    window.addEventListener('pagehide', hide)
    window.addEventListener('pageshow', update)
    return () => {
      document.removeEventListener('visibilitychange', update)
      window.removeEventListener('pagehide', hide)
      window.removeEventListener('pageshow', update)
      void engine.current?.close().catch(() => {})
      engine.current = null
    }
  }, [])

  return {
    needsGesture,
    unlock() {
      if (typeof AudioContext !== 'function') return
      try {
        engine.current ??= createSound()
        const current = engine.current
        void current.resume().then(
          () => {
            if (engine.current !== current) return
            setNeedsGesture(false)
            update()
          },
          () => {
            if (engine.current === current) setNeedsGesture(true)
          },
        )
      } catch {
        // Audio availability must never prevent reading the fixed source.
      }
    },
  }
}
