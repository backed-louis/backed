'use client'
import { useEffect, useRef } from 'react'
import { usePathname } from 'next/navigation'

// Fondu léger (opacité seule, 180 ms) quand on change de page. Rien au premier chargement,
// donc aucun effet sur l'affichage depuis Google ; rien non plus si l'appareil demande moins d'animations.
export default function PageTransition({ children }: { children: React.ReactNode }) {
  const pathname = usePathname()
  const ref = useRef<HTMLDivElement>(null)
  const first = useRef(true)

  useEffect(() => {
    if (first.current) { first.current = false; return }
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return
    const el = ref.current
    if (!el) return
    el.classList.remove('page-in')
    void el.offsetWidth // relance l'animation
    el.classList.add('page-in')
  }, [pathname])

  return <div ref={ref}>{children}</div>
}
