import { useEffect, useId, useMemo, useRef, useState } from 'react'

const MAX_RESULTS = 60

// Searchable combobox: brand's common chipsets first, then everything else.
// Free text is allowed, since a phone may have a chipset we have not seen.
export default function ChipsetSelect({ value, onChange, brandChipsets, allChipsets, brandLabel }) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const wrapRef = useRef(null)
  const listRef = useRef(null)
  const listId = useId()

  const groups = useMemo(() => {
    const q = query.trim().toLowerCase()
    const match = (c) => !q || c.toLowerCase().includes(q)
    const top = brandChipsets.filter(match)
    const topSet = new Set(top)
    const rest = allChipsets.filter((c) => !topSet.has(c) && match(c)).slice(0, MAX_RESULTS)
    return [
      { label: `Common for ${brandLabel}`, items: top },
      { label: q ? 'Other matches' : 'All chipsets', items: rest },
    ].filter((g) => g.items.length)
  }, [query, brandChipsets, allChipsets, brandLabel])

  const flat = useMemo(() => groups.flatMap((g) => g.items), [groups])

  useEffect(() => {
    if (!open) return
    const onDoc = (e) => {
      if (!wrapRef.current?.contains(e.target)) setOpen(false)
    }
    document.addEventListener('pointerdown', onDoc)
    return () => document.removeEventListener('pointerdown', onDoc)
  }, [open])

  useEffect(() => {
    if (!open) return
    listRef.current
      ?.querySelector(`[data-index="${active}"]`)
      ?.scrollIntoView({ block: 'nearest' })
  }, [active, open])

  const openList = () => {
    setQuery('')
    setActive(Math.max(flat.indexOf(value), 0))
    setOpen(true)
  }

  const pick = (chip) => {
    onChange(chip)
    setOpen(false)
    setQuery('')
  }

  const onKeyDown = (e) => {
    if (!open && (e.key === 'ArrowDown' || e.key === 'Enter')) {
      e.preventDefault()
      openList()
      return
    }
    if (!open) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActive((i) => Math.min(i + 1, flat.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActive((i) => Math.max(i - 1, 0))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (flat[active]) pick(flat[active])
      else if (query.trim()) pick(query.trim())
    } else if (e.key === 'Escape') {
      setOpen(false)
    }
  }

  let index = -1

  return (
    <div className={`combo ${open ? 'open' : ''}`} ref={wrapRef}>
      <input
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={open && flat[active] ? `${listId}-${active}` : undefined}
        value={open ? query : value}
        placeholder={open ? value || 'Search chipsets' : 'Select a chipset'}
        onFocus={openList}
        onClick={() => !open && openList()}
        onChange={(e) => {
          setQuery(e.target.value)
          setActive(0)
          if (!open) setOpen(true)
        }}
        onBlur={() => {
          // Typed a chipset that isn't in the list: keep it.
          if (query.trim() && !flat.length) onChange(query.trim())
        }}
        onKeyDown={onKeyDown}
        required={!value}
      />
      <span className="combo-caret" aria-hidden="true" />

      {open && (
        <div className="combo-list" id={listId} role="listbox" ref={listRef}>
          {groups.map((g) => (
            <div key={g.label} role="group" aria-label={g.label}>
              <div className="combo-group">{g.label}</div>
              {g.items.map((chip) => {
                index += 1
                const i = index
                return (
                  <div
                    key={chip}
                    id={`${listId}-${i}`}
                    data-index={i}
                    role="option"
                    aria-selected={chip === value}
                    className={`combo-option ${i === active ? 'active' : ''} ${chip === value ? 'selected' : ''}`}
                    onPointerDown={(e) => e.preventDefault()}
                    onClick={() => pick(chip)}
                    onPointerEnter={() => setActive(i)}
                  >
                    {chip}
                    {chip === value && <span className="combo-check" aria-hidden="true">✓</span>}
                  </div>
                )
              })}
            </div>
          ))}
          {!flat.length && (
            <div className="combo-empty">
              No match. Press Enter to use “{query.trim()}”.
            </div>
          )}
        </div>
      )}
    </div>
  )
}
