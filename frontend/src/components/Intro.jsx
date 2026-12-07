import { useEffect, useRef, useState } from 'react'
import Backdrop from './Backdrop'
import Logo from './Logo'

const STAGE_W = 560
const STAGE_H = 640
const FIT_QUERY = '(min-width: 1040px)' // two columns: the intro fits the window height
const LEAVE_MS = 700
const TICK_MS = 55 // +1% per tick: 0 → 100% in ~5.5s
const LOOP_AT = 140 // ticks 100..140 hold at 100% (~2.2s), then restart

const LABELS = ['Reading specifications…', 'Comparing market listings…', 'Price ready']
const labelFor = (p) => (p < 40 ? 0 : p < 100 ? 1 : 2)

const CALLOUTS = [
  { top: 104, width: 260, label: 'Brand', value: 'Apple' },
  { top: 222, width: 248, label: 'Storage', value: '256 GB' },
  { top: 340, width: 244, label: 'Condition', value: 'Used, good' },
  { top: 458, width: 238, label: 'PTA', value: 'Approved', positive: true },
]

// Progress line that runs on its own and loops. The percentage and bar are
// written straight to the DOM; React only re-renders when the label changes.
function ProgressLine() {
  const [label, setLabel] = useState(0)
  const pctRef = useRef(null)
  const fillRef = useRef(null)

  useEffect(() => {
    let current = -1
    const render = (n) => {
      const p = Math.min(100, n)
      if (pctRef.current) pctRef.current.textContent = `${p}%`
      if (fillRef.current) fillRef.current.style.width = `${p}%`
      const l = labelFor(p)
      if (l !== current) {
        current = l
        setLabel(l)
      }
    }

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      render(33)
      return
    }

    let n = 0
    render(n)
    const id = setInterval(() => {
      n = n + 1 > LOOP_AT ? 0 : n + 1
      render(n)
    }, TICK_MS)
    return () => clearInterval(id)
  }, [])

  return (
    <div className="progress">
      <div className="progress-row">
        <span>{LABELS[label]}</span>
        <span className="progress-pct" ref={pctRef}>0%</span>
      </div>
      <div className="progress-track">
        <div className="progress-fill" ref={fillRef} />
      </div>
    </div>
  )
}

// The 560×640 scan stage is drawn at fixed coordinates (as in the design)
// and scaled as a whole: to the column width, and on wide screens also to the
// available height so the intro never needs scrolling.
function ScanStage() {
  const wrapRef = useRef(null)
  const [view, setView] = useState({ scale: 1, fit: false })

  useEffect(() => {
    const el = wrapRef.current
    if (!el) return
    const mq = window.matchMedia(FIT_QUERY)
    const ro = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect
      const fit = mq.matches
      const scale = Math.min(1, width / STAGE_W, fit && height > 0 ? height / STAGE_H : 1)
      setView((v) => (v.scale === scale && v.fit === fit ? v : { scale, fit }))
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  return (
    <div
      className="stage-wrap"
      ref={wrapRef}
      style={view.fit ? undefined : { height: STAGE_H * view.scale }}
    >
      <div className="stage" style={{ transform: `translate(-50%, -50%) scale(${view.scale})` }}>
        <div className="stage-glow" aria-hidden="true" />
        <div className="stage-shadow" aria-hidden="true" />

        <div className="phone" aria-hidden="true">
          <span className="phone-btn b1" />
          <span className="phone-btn b2" />
          <div className="phone-back">
            <div className="phone-sheen" />
            <div className="phone-shade" />
            <div className="camera">
              <span className="lens l1" />
              <span className="lens l2" />
              <span className="lens l3" />
              <span className="flash" />
            </div>
          </div>
        </div>

        <div className="scan-frame" aria-hidden="true">
          <span className="bracket tl" />
          <span className="bracket tr" />
          <span className="bracket bl" />
          <span className="bracket br" />
          <div className="scan-band" />
        </div>

        {CALLOUTS.map((c) => (
          <div
            key={c.label}
            className={`callout ${c.positive ? 'positive' : ''}`}
            style={{ top: c.top, width: c.width }}
          >
            <div className="callout-text">
              <span>{c.label}</span>
              <strong>{c.value}</strong>
            </div>
            <span className="callout-line" aria-hidden="true" />
            <span className="callout-pin" aria-hidden="true" />
          </div>
        ))}

        <svg className="tag-string" aria-hidden="true" width="120" height="120" viewBox="0 0 120 120">
          <path d="M8 4 C 40 10, 30 60, 62 82" fill="none" stroke="#C9B27A" strokeWidth="1.5" />
        </svg>
        <div className="price-tag">
          <div className="price-tag-body">
            <span className="price-tag-hole" aria-hidden="true" />
            <span className="price-tag-label">Fair price</span>
            <strong>Rs 140,000</strong>
            <span className="price-tag-range">
              <b>−7%</b><span>Rs 130,200</span>
              <b>+7%</b><span>Rs 149,800</span>
            </span>
          </div>
        </div>

        <p className="stage-status">
          <span className="dot-positive" aria-hidden="true" />
          Device detected
        </p>
      </div>
    </div>
  )
}

export default function Intro({ onStart }) {
  const [leaving, setLeaving] = useState(false)

  // Play the exit transition, then open the form.
  function start() {
    if (leaving) return
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    setLeaving(true)
    setTimeout(onStart, reduce ? 0 : LEAVE_MS)
  }

  return (
    <div className={`screen intro ${leaving ? 'leaving' : ''}`}>
      <Backdrop variant="intro" />
      {leaving && <div className="warp" aria-hidden="true" />}

      <header className="container header">
        <Logo />
      </header>

      <main className="container intro-grid">
        <section className="intro-copy">
          <h1 className="intro-title">What's your phone really worth?</h1>
          <p className="intro-lead">
            Tell us about your phone and our price model estimates a fair resale price, with a range
            to bargain within.
          </p>

          <div className="intro-actions">
            <ProgressLine />
            <button type="button" className="cta" onClick={start} disabled={leaving}>
              Start predicting
            </button>
          </div>

          <p className="trust">
            Built on real OLX listings and retrained every week.{' '}
            <span className="nowrap">Free, no sign-up.</span>
          </p>
        </section>

        <div className="intro-visual">
          <ScanStage />
        </div>
      </main>
    </div>
  )
}
