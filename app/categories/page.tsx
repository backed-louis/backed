import type { Metadata } from 'next'
import { SITE_URL, OG_IMAGES } from '@/lib/links'
import { getAllOffers, getCategories } from '@/lib/airtable'
import Navbar from '@/components/Navbar'
import Link from 'next/link'
import { CategoryIcon } from '@/components/Icons'

export const metadata: Metadata = {
  title: "Codes promo par catégorie | Backed",
  description: "Les codes promo des créateurs YouTube classés par catégorie : tech et gaming, food, voyage, finance, beauté…",
  alternates: { canonical: `${SITE_URL}/categories` },
  openGraph: { title: "Codes promo par catégorie | Backed", description: "Les codes promo des créateurs YouTube classés par catégorie : tech et gaming, food, voyage, finance, beauté…", url: `${SITE_URL}/categories`, images: OG_IMAGES },
}


export const revalidate = 3600

export default async function CategoriesPage() {
  const [categories, allOffers] = await Promise.all([
    getCategories(),
    getAllOffers(),
  ])

  const offerCounts: Record<string, number> = {}
  allOffers.forEach(offer => {
    if (offer.category) {
      offerCounts[offer.category] = (offerCounts[offer.category] || 0) + 1
    }
  })

  const totalOffers = allOffers.length

  return (
    <>
      <Navbar />
      <main style={{ paddingTop: 96, minHeight: '100vh' }}>
        <div className="container">
          <div style={{ paddingTop: 32, marginBottom: 56 }}>
            <div className="section-label">Parcourir</div>
            <h1 style={{
              fontFamily: 'var(--font-syne)',
              fontSize: 'clamp(32px, 5vw, 56px)',
              fontWeight: 800,
              letterSpacing: '-0.03em',
              marginBottom: 8,
            }}>
              Toutes les catégories
            </h1>
            <p style={{ color: 'var(--text-2)', fontSize: 16 }}>
              {categories.length} univers · {totalOffers} offres au total
            </p>
          </div>

          <div className="cat-grid" style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
            gap: 12,
            paddingBottom: 96,
          }}>
            {categories.map(cat => {
              const count = offerCounts[cat.name] || 0
              return (
                <Link key={cat.id} href={`/categorie/${cat.slug}`} className="category-card">
                  <span className="cat-icon" style={{ fontSize: 32, lineHeight: 1 }}><CategoryIcon slug={cat.slug} /></span>
                  <span className="cat-name" style={{
                    fontFamily: 'var(--font-syne)',
                    fontSize: 16, fontWeight: 700,
                    letterSpacing: '-0.01em',
                    marginTop: 8,
                  }}>
                    {cat.name}
                  </span>
                  <span className="cat-count" style={{ fontSize: 13, color: count > 0 ? 'var(--text-3)' : 'var(--text-4)' }}>
                    {count} offre{count !== 1 ? 's' : ''}
                  </span>
                </Link>
              )
            })}
          </div>
        </div>
      </main>
    </>
  )
}
