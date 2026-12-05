import { SITE_URL, OG_IMAGES } from '@/lib/links'
import { getAllOffers, getCategories } from '@/lib/airtable'
import { notFound } from 'next/navigation'
import OfferCard from '@/components/OfferCard'
import Navbar from '@/components/Navbar'
import { CategoryIcon } from '@/components/Icons'
import { getPopularThreshold, isPopularOffer } from '@/lib/popularUtils'
import type { Metadata } from 'next'

export const revalidate = 3600

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params
  const categories = await getCategories()
  const category = categories.find(c => c.slug === slug)
  if (!category) return {}
  return {
    title: `Codes promo ${category.name} — Backed`,
    description: `Les codes promo ${category.name} partagés par vos créateurs YouTube préférés, au même endroit. Gratuit, sans compte.`,
    alternates: { canonical: `${SITE_URL}/categorie/${category.slug}` },
    openGraph: {
      title: `Codes promo ${category.name} — Backed`,
      description: `Découvrez les meilleurs codes promo ${category.name} partagés par vos créateurs préférés.`,
      url: `${SITE_URL}/categorie/${category.slug}`,
      images: OG_IMAGES,
    },
  }
}

export default async function CategoryPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params
  const [allOffers, categories] = await Promise.all([
    getAllOffers(),
    getCategories(),
  ])
  const category = categories.find(c => c.slug === slug)
  if (!category) notFound()

  const offers = allOffers
    .filter(o => o.category === category.name)
    .sort((a, b) => {
      const brandCompare = a.brand.localeCompare(b.brand, 'fr')
      if (brandCompare !== 0) return brandCompare
      return a.creator.localeCompare(b.creator, 'fr')
    })

  const popularThreshold = getPopularThreshold(allOffers)

  return (
    <>
      <Navbar />
      <main style={{ paddingTop: 96, minHeight: '100vh' }}>
        <div className="container">
          <div style={{ paddingTop: 32, marginBottom: 56 }}>
            <div style={{ fontSize: 52, marginBottom: 16, lineHeight: 1, color: 'var(--accent-text)' }}>
              <CategoryIcon slug={category.slug} />
            </div>
            <div className="section-label">{offers.length} offre{offers.length !== 1 ? 's' : ''} active{offers.length !== 1 ? 's' : ''}</div>
            <h1 style={{
              fontFamily: 'var(--font-syne)',
              fontSize: 'clamp(32px, 5vw, 56px)',
              fontWeight: 800,
              letterSpacing: '-0.03em',
            }}>
              {category.name}
            </h1>
          </div>
          {offers.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '80px 0', color: 'var(--text-3)' }}>
              <p style={{ fontFamily: 'var(--font-syne)', fontSize: 18, fontWeight: 700 }}>
                Aucune offre dans cette catégorie pour le moment.
              </p>
            </div>
          ) : (
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))',
              gap: 16,
              paddingBottom: 96,
            }}>
              {offers.map(offer => (
                <OfferCard
                  key={offer.id}
                  offer={offer}
                  isPopular={isPopularOffer(offer, popularThreshold)}
                />
              ))}
            </div>
          )}
        </div>
      </main>
    </>
  )
}
