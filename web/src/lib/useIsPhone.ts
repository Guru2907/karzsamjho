import { useEffect, useState } from 'react'

// How a phone is told from a laptop (D63): the main way of pointing. A finger is "coarse" (phone,
// tablet), a mouse or trackpad is "fine" (laptop, desktop). The website's "Get the app" button uses
// the same rule in CSS (web/src/site/AppQr.tsx). Making a laptop window narrow changes nothing.

const FINGER = '(pointer: coarse)'

/** True on a phone or tablet. A browser that cannot answer counts as a phone, so no real user is shut out. */
export function useIsPhone(): boolean {
  const ask = () => (typeof window.matchMedia === 'function' ? window.matchMedia(FINGER).matches : true)
  const [phone, setPhone] = useState(ask)
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const mq = window.matchMedia(FINGER)
    const onChange = () => setPhone(mq.matches)
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [])
  return phone
}
