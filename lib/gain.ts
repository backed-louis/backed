// Avantage d'une offre découpé pour l'affichage premium (même logique que les vidéos, scripts/motion/code_du_jour.html).
// Toujours une valeur courte en grand, puis la phrase en dessous :
// « 15% de réduction sur la livraison »          → { value: "−15", unit: "%", rest: "sur la livraison" }
// « -10€ dès 30€ d'achat »                       → { value: "−10", unit: "€", rest: "dès 30€ d'achat" }
// « -10 euros sur votre commande »               → { value: "−10", unit: "€", rest: "sur votre commande" }
// « Jusqu'à 30% sur les soldes »                 → { value: "−30", unit: "%", rest: "Jusqu'à 30% sur les soldes" }
// « 1 mois de training offert »                  → { value: "Offert", unit: "", rest: "1 mois de training offert" }
// « Réductions sur les jeux via lien du créateur » → { value: "Promo", unit: "", rest: "Réductions sur les jeux…" }
export interface GainParts {
  value: string
  unit: string
  rest: string
}

const LEAD = /^([-−]?\s?\d+(?:[.,]\d+)?)\s?(%|€|euros?\b|eur\b)\s*(.*)$/i
const PERCENT_ANYWHERE = /(\d+(?:[.,]\d+)?)\s?%/
const FREE = /\b(offerte?s?|gratuite?s?)\b/i

export function gainParts(benefit: string): GainParts {
  const src = (benefit || '').replace(/\s*\([^)]*\)/g, '').replace(/\s+/g, ' ').trim()
  if (!src) return { value: '', unit: '', rest: '' }

  // 1. La phrase commence par la remise : « 15% … », « -10€ … », « -10 euros … »
  const m = src.match(LEAD)
  if (m) {
    let value = m[1].replace(/\s+/g, '').replace(/^-/, '−')
    const unit = m[2] === '%' ? '%' : '€'
    // « 15% » sans signe est une réduction ; « 20 € offerts » reste tel quel
    if (unit === '%' && !value.startsWith('−')) value = '−' + value
    const rest = m[3].replace(/^(de\s+)?(réduction|remise|réduc)\s*/i, '').replace(/[ .]+$/, '')
    return { value, unit, rest }
  }

  // 2. Un pourcentage plus loin dans la phrase : « Jusqu'à 30% … », « Réduction de 20% … »
  const p = src.match(PERCENT_ANYWHERE)
  if (p) return { value: '−' + p[1], unit: '%', rest: src.replace(/[ .]+$/, '') }

  // 3. Quelque chose d'offert : « 1 mois offert », « livraison gratuite »
  if (FREE.test(src)) return { value: 'Offert', unit: '', rest: src.replace(/[ .]+$/, '') }

  // 4. Sinon, une étiquette courte et la phrase en entier dessous
  return { value: 'Promo', unit: '', rest: src.replace(/[ .]+$/, '') }
}
