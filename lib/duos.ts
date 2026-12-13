import { getAllBrands, getAllCreators } from '@/lib/airtable'

// Pages « code promo <marque> <créateur> » (/code/<createur>-<marque>). Liste volontairement courte :
// des pages presque identiques pour tous les duos possibles seraient vues comme répétitives par Google.
// On mesure d'abord ces 20 pages avant d'en ajouter. Noms tels qu'ils sont écrits dans Airtable.
const DUOS: [creator: string, brand: string][] = [
  ['Squeezie', 'Saily'],
  ['Amixem', 'Saily'],
  ['Mcfly et Carlito', 'Saily'],
  ['Amixem', 'Holy'],
  ['Dr Nozman', 'Holy'],
  ['Amixem', 'Emma'],
  ['Mcfly et Carlito', 'Emma'],
  ['Micode', 'Incogni'],
  ['Dr Nozman', 'Incogni'],
  ['Squeezie', 'NordVPN'],
  ['Mcfly et Carlito', 'Emma Sleep'],
  ['Amixem', 'Ultra Premium Direct'],
  ['Amixem', 'CarVertical'],
  ['Pierre Croce', 'CarVertical'],
  ['Sylvain Lyve', 'Rhinoshield'],
  ['Inoxtag', 'Air Up'],
  ['Inoxtag', 'Back Market'],
  ['Pierre Croce', 'PrepMyMeal'],
  ['Baptiste Pitois', 'Ovoko'],
  ['Michou', 'Epic Games'],
]

export interface Duo {
  slug: string
  creator: string
  creatorSlug: string
  brand: string
  brandSlug: string
}

export async function getDuos(): Promise<Duo[]> {
  const [creators, brands] = await Promise.all([getAllCreators(), getAllBrands()])
  return DUOS.flatMap(([creator, brand]) => {
    const c = creators.find(x => x.name === creator)
    const b = brands.find(x => x.name === brand)
    return c?.slug && b?.slug
      ? [{ slug: `${c.slug}-${b.slug}`, creator, creatorSlug: c.slug, brand, brandSlug: b.slug }]
      : []
  })
}
