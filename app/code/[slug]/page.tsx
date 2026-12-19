import { getAllOffers, getPastOffers } from '@/lib/airtable'
import { notFound } from 'next/navigation'
import type { Metadata } from 'next'
import Link from 'next/link'
import OfferCard from '@/components/OfferCard'
import Navbar from '@/components/Navbar'
import { SITE_URL, OG_IMAGES } from '@/lib/links'
import { getDuos } from '@/lib/duos'
import { aujourdhui, couper, dateLongue, gainCourt, meilleurGain, moisAnnee } from '@/lib/seo'
import {
  Faq, JsonLd, LinkChips, PastCodesTable, SeoTitle,
  breadcrumbSchema, faqSchema, type FaqItem,
} from '@/components/SeoBlocks'

export const revalidate = 3600

export async function generateStaticParams() {
  return (await getDuos()).map(d => ({ slug: d.slug }))
}

async function getDuoData(slug: string) {
  const duos = await getDuos()
  const duo = duos.find(d => d.slug === slug)
  if (!duo) return null
  const allOffers = await getAllOffers()
  const offers = allOffers
    .filter(o => o.brandSlug === duo.brandSlug && o.creator === duo.creator)
    .sort((a, b) => Number(Boolean(b.code.trim())) - Number(Boolean(a.code.trim())))
  return { duo, duos, offers, allOffers }
}

function titre(brand: string, creator: string, gain: string, mois: string) {
  const essais = [
    gain && `Code promo ${brand} ${creator} : ${gain} (${mois}) | Backed`,
    gain && `Code promo ${brand} ${creator} : ${gain} (${mois})`,
    gain && `Code promo ${brand} ${creator} : ${gain}`,
    `Code promo ${brand} ${creator} (${mois})`,
    `Code promo ${brand} ${creator}`,
  ].filter(Boolean) as string[]
  return essais.find(t => t.length <= 60) || essais[essais.length - 1]
}

export async function generateMetadata(
  { params }: { params: Promise<{ slug: string }> }
): Promise<Metadata> {
  const { slug } = await params
  const data = await getDuoData(slug)
  if (!data) return { title: 'Page introuvable | Backed' }

  const { duo, offers } = data
  const mois = moisAnnee()
  const best = offers[0]
  const title = titre(duo.brand, duo.creator, meilleurGain(offers.map(o => o.benefit)), mois)
  const description = couper(
    !best
      ? `Le code ${duo.brand} de ${duo.creator} n'est plus actif. Retrouve les autres codes ${duo.brand} disponibles.`
      : best.code
        ? `Le code ${duo.brand} de ${duo.creator} est ${best.code} : ${best.benefit}. Copie-le en un clic, sans compte.`
        : `L'offre ${duo.brand} de ${duo.creator} : ${best.benefit}. Accès par son lien, sans compte.`,
    155)
  const url = `${SITE_URL}/code/${duo.slug}`

  return {
    title,
    description,
    alternates: { canonical: url },
    // Sans code actif, la page reste consultable mais n'a plus à être proposée par Google.
    ...(best ? {} : { robots: { index: false, follow: true } }),
    openGraph: { title, description, url, type: 'website', images: OG_IMAGES },
  }
}

export default async function DuoPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params
  const data = await getDuoData(slug)
  if (!data) notFound()

  const { duo, duos, offers, allOffers } = data
  const allPast = await getPastOffers()
  const past = allPast.filter(p => p.brandSlug === duo.brandSlug && p.creator === duo.creator).slice(0, 5)
  const best = offers[0]
  const mois = moisAnnee()
  const url = `${SITE_URL}/code/${duo.slug}`
  const vu = offers.map(o => o.seen || '').sort().pop() || null
  const repere = vu ? ` La dernière vidéo où ${duo.creator} l'a partagé date du ${dateLongue(vu)}.` : ''

  const howTo = !best ? '' : best.code
    ? `Copie le code ${best.code}, va sur le site ${duo.brand}, choisis ton produit ou ton abonnement, puis colle le code dans le champ « code promo » avant de payer.`
    : `Clique sur « Profiter de l'offre » : tu arrives sur le site ${duo.brand} par le lien de ${duo.creator}, sans code à saisir.`

  const faq: FaqItem[] = !best ? [] : [
    {
      q: `Quel est le code promo ${duo.brand} de ${duo.creator} ?`,
      a: best.code
        ? `En ${mois}, le code ${duo.brand} de ${duo.creator} est ${best.code} : ${best.benefit}.`
        : `${duo.creator} ne donne pas de code : l'offre ${duo.brand} (${best.benefit}) passe par son lien.`,
    },
    { q: `Comment l'utiliser ?`, a: howTo },
    {
      q: `Est-il encore actif ?`,
      a: `Il est affiché comme actif sur Backed.${repere} Un code est retiré à sa date de fin, ou 3 mois après la dernière fois que Backed l'a repéré, si le créateur ne l'a pas repartagé entre-temps.`,
    },
    {
      q: `Pourquoi passer par le code de ${duo.creator} ?`,
      a: `En l'utilisant, tu profites de l'avantage et tu soutiens directement son travail.`,
    },
  ]

  // Autres créateurs de la même marque (un seul lien chacun) et autres codes du même créateur.
  const vus = new Set([duo.creator])
  const autresCreateurs = allOffers
    .filter(o => o.brandSlug === duo.brandSlug && o.code.trim() && !vus.has(o.creator) && vus.add(o.creator))
    .slice(0, 8)
  const marques = new Set([duo.brandSlug])
  const autresMarques = allOffers
    .filter(o => o.creator === duo.creator && o.code.trim() && !marques.has(o.brandSlug) && marques.add(o.brandSlug))
    .slice(0, 8)
  const lienCreateur = (creator: string) => {
    const d = duos.find(x => x.brandSlug === duo.brandSlug && x.creator === creator)
    return d ? `/code/${d.slug}` : `/marque/${duo.brandSlug}`
  }

  return (
    <>
      <Navbar />
      {faq.length > 0 && <JsonLd data={faqSchema(faq)} />}
      <JsonLd data={breadcrumbSchema([
        { name: 'Backed', url: SITE_URL },
        { name: `Code promo ${duo.brand}`, url: `${SITE_URL}/marque/${duo.brandSlug}` },
        { name: duo.creator, url },
      ])} />
      <main style={{ paddingTop: 96, minHeight: '100vh' }}>
        <div className="container">
          <div className="brand-hero">
            <div className="brand-hero-copy">
              <span className="kicker">Code promo</span>
              <h1 className="brand-hero-title">
                code promo <span className="hl">{duo.brand}</span> {duo.creator}
              </h1>
              <p className="brand-hero-maj">Mis à jour le {aujourdhui()}</p>
              <p className="brand-hero-desc">
                {best
                  ? `${best.code
                    ? `En ${mois}, le code promo ${duo.brand} de ${duo.creator} est ${best.code} : ${best.benefit}.`
                    : `En ${mois}, ${duo.creator} ne donne pas de code ${duo.brand} : l'offre (${best.benefit}) passe par son lien.`}${repere}`
                  : `Le code ${duo.brand} de ${duo.creator} n'est plus actif.`}
              </p>
            </div>
          </div>

          {offers.length > 0 && (
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))',
              gap: 16, paddingBottom: 32,
            }}>
              {offers.map(offer => <OfferCard key={offer.id} offer={offer} />)}
            </div>
          )}

          <section className="seo-section">
            {best && (
              <>
                <SeoTitle first>Comment utiliser le code {duo.brand} de {duo.creator} ?</SeoTitle>
                <p className="seo-p">{howTo}</p>
              </>
            )}

            {past.length > 0 && (
              <>
                <SeoTitle>Anciens codes {duo.brand} de {duo.creator}</SeoTitle>
                <PastCodesTable
                  past={past} col="creator" creatorSlugs={{ [duo.creator]: duo.creatorSlug }}
                  activeBrands={new Set([duo.brandSlug])}
                />
              </>
            )}

            {faq.length > 0 && (
              <>
                <SeoTitle>Questions fréquentes</SeoTitle>
                <Faq items={faq} />
              </>
            )}

            {autresCreateurs.length > 0 && (
              <>
                <SeoTitle>Autres codes promo {duo.brand}</SeoTitle>
                <LinkChips links={autresCreateurs.map(o => ({
                  href: lienCreateur(o.creator), label: o.creator, sub: gainCourt(o.benefit),
                }))} />
              </>
            )}

            {autresMarques.length > 0 && (
              <>
                <SeoTitle>Les autres codes de {duo.creator}</SeoTitle>
                <LinkChips links={autresMarques.map(o => ({
                  href: `/marque/${o.brandSlug}`, label: o.brand, sub: gainCourt(o.benefit),
                }))} />
              </>
            )}

            <p className="seo-p" style={{ marginTop: 16 }}>
              <Link href={`/marque/${duo.brandSlug}`} className="seo-link">Tous les codes {duo.brand} →</Link>
              {' · '}
              <Link href={`/createur/${duo.creatorSlug}`} className="seo-link">Tous les codes de {duo.creator} →</Link>
            </p>
          </section>
        </div>
      </main>
    </>
  )
}
