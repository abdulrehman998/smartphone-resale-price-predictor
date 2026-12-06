// Static background from the design: two soft colour glows and a
// perspective grid floor. Nothing here animates, so it costs nothing per frame.
export default function Backdrop({ variant = 'intro' }) {
  return (
    <div className={`backdrop backdrop-${variant}`} aria-hidden="true">
      <div className="floor" />
    </div>
  )
}
