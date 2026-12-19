import { Offer } from '@/lib/airtable'

export function getPopularThreshold(offers: Offer[]): number {
  const clicks = offers.map(o => o.clicks || 0).filter(c => c > 0)
  if (clicks.length === 0) return Infinity
  const sorted = [...clicks].sort((a, b) => a - b)
  const idx = Math.floor(sorted.length * 0.9)
  return sorted[idx]
}

export function isPopularOffer(offer: Offer, threshold: number): boolean {
  return threshold < Infinity && (offer.clicks || 0) >= threshold
}

// Badge « Top 3 » : seulement les 3 offres les plus copiées d'une liste (au moins une copie),
// pour qu'il distingue vraiment quelque chose (avant : « Top 10 % » sur presque toutes les cartes).
export function topCopiedIds(offers: Offer[], n = 3): Set<string> {
  return new Set(
    offers
      .filter(o => (o.clicks || 0) > 0)
      .sort((a, b) => (b.clicks || 0) - (a.clicks || 0))
      .slice(0, n)
      .map(o => o.id),
  )
}
