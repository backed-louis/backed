import { getAllCreators, getAllOffers, getCategories } from '@/lib/airtable'
import { getDuos } from '@/lib/duos'
import { SITE_URL } from '@/lib/links'
import { gainCourt, moisAnnee } from '@/lib/seo'
import { parClassement } from '@/lib/classement'

// /llms.txt : un résumé du site en Markdown pour les moteurs de réponse (ChatGPT, Perplexity, Claude…),
// avec les liens vers les pages utiles. Régénéré chaque heure, comme le reste du site.
export const revalidate = 3600

export async function GET() {
  const [offers, creators, categories, duos] = await Promise.all([
    getAllOffers(), getAllCreators(), getCategories(), getDuos(),
  ])
  const mois = moisAnnee()

  // Une ligne par marque : la meilleure offre avec un code (la plus copiée), sinon la première.
  const parMarque = new Map<string, typeof offers>()
  for (const o of [...offers].sort(parClassement)) {
    if (!o.brandSlug) continue
    parMarque.set(o.brandSlug, [...(parMarque.get(o.brandSlug) || []), o])
  }
  const marques = Array.from(parMarque.values())
    .map((list) => {
      const best = list.find((o) => o.code.trim()) || list[0]
      const gain = gainCourt(best.benefit)
      const detail = best.code.trim()
        ? `${gain ? `${gain} avec le code ${best.code}` : `code ${best.code}`} (${best.creator})`
        : `${gain || best.benefit} via le lien de ${best.creator}`
      const n = list.length
      return { name: best.brand, line: `- [Code promo ${best.brand}](${SITE_URL}/marque/${best.brandSlug}): ${detail}${n > 1 ? `, ${n} offres` : ''}` }
    })
    .sort((a, b) => a.name.localeCompare(b.name, 'fr'))

  const actifs = new Set(offers.map((o) => o.creator))
  const createurs = creators
    .filter((c) => c.slug && actifs.has(c.name))
    .map((c) => {
      const n = offers.filter((o) => o.creator === c.name).length
      return `- [Codes promo de ${c.name}](${SITE_URL}/createur/${c.slug}): ${n} ${n > 1 ? 'offres' : 'offre'}`
    })

  const duoLines = duos
    .filter((d) => offers.some((o) => o.brandSlug === d.brandSlug && o.creator === d.creator && o.code.trim()))
    .map((d) => `- [Code promo ${d.brand} de ${d.creator}](${SITE_URL}/code/${d.slug})`)

  const cats = categories
    .filter((c) => c.slug)
    .map((c) => `- [Codes promo ${c.name}](${SITE_URL}/categorie/${c.slug})`)

  const body = [
    '# Backed',
    '',
    `> Backed (backed.fr) référence les codes promo partagés par les créateurs YouTube français dans leurs vidéos. Chaque offre est liée à un créateur : en utilisant son code, on profite de la remise et on soutient son travail. Accès libre, sans compte. ${marques.length} marques et ${offers.length} offres actives en ${mois}.`,
    '',
    "Chaque page marque liste les codes actifs (code, avantage, créateur, date de la dernière vidéo où le code a été vu), les anciens codes et une FAQ. Un code est retiré à sa date de fin, ou 3 mois après la dernière fois que Backed l'a repéré, si le créateur ne l'a pas repartagé entre-temps. Backed n'affiche pas de liens affiliés.",
    '',
    '## Pages principales',
    '',
    `- [Accueil](${SITE_URL}): les codes les plus copiés du moment`,
    `- [Explorer les offres](${SITE_URL}/explorer): toutes les offres actives, filtrables`,
    `- [Toutes les marques](${SITE_URL}/marques)`,
    `- [Tous les créateurs](${SITE_URL}/createurs)`,
    `- [Catégories](${SITE_URL}/categories)`,
    `- [Référencer son code (créateurs)](${SITE_URL}/rejoindre)`,
    '',
    '## Codes promo par marque',
    '',
    ...marques.map((m) => m.line),
    '',
    ...(duoLines.length ? ['## Codes promo par créateur et marque', '', ...duoLines, ''] : []),
    '## Codes promo par créateur',
    '',
    ...createurs,
    '',
    '## Catégories',
    '',
    ...cats,
    '',
  ].join('\n')

  return new Response(body, {
    headers: { 'Content-Type': 'text/plain; charset=utf-8' },
  })
}
