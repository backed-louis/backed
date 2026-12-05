import Link from 'next/link'
import OfferCard from './OfferCard'
import { FlameIcon } from './Icons'
import { type Offer } from '@/lib/airtable'
import { isPopularOffer } from '@/lib/popularUtils'

export default function FeaturedOffers({ offers, popularThreshold }: { offers: Offer[]; popularThreshold: number }) {
  return (
    <section className="section" style={{ borderTop: '1px solid var(--border)' }}>
      <div className="container">
        <div className="section-label" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}><FlameIcon style={{ fontSize: 14 }} /> Cette semaine</div>
        <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px 24px', marginBottom: 48 }}>
          <h2 className="section-title" style={{ fontFamily: 'var(--font-syne)', marginBottom: 0 }}>
            Les codes les plus copiés
          </h2>
          <Link href="/explorer" className="link-muted">
            Voir tous les codes →
          </Link>
        </div>
        {offers.length === 0 ? (
          <p style={{ color: 'var(--text-3)', fontSize: 14 }}>
            Aucune offre à la une pour le moment.
          </p>
        ) : (
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))',
            gap: 16,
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
    </section>
  )
}
