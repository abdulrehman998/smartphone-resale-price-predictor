// Identical logo on every screen: rotated gradient square + "Resale" + "IQ".
export default function Logo({ onClick }) {
  const content = (
    <>
      <span className="logo-mark" aria-hidden="true" />
      <span>
        Resale<span className="logo-accent">IQ</span>
      </span>
    </>
  )
  if (onClick) {
    return (
      <button type="button" className="logo" onClick={onClick} aria-label="ResaleIQ, back to intro">
        {content}
      </button>
    )
  }
  return <span className="logo">{content}</span>
}
