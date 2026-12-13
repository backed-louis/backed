import { MetadataRoute } from 'next'
import { getDuos } from '@/lib/duos'
import { getAllCreators, getCategories, getAllOffers, getDormantBrands } from '@/lib/airtable'

import { SITE_URL as BASE_URL } from '@/lib/links'

export const revalidate = 3600

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const [creators, categories, offers] = await Promise.all([
    getAllCreators(),
    getCategories(),
    getAllOffers(),
  ])
  // Les marques avec un code affiché, plus celles qui en ont eu (leur page reste en ligne).
  const dormant = (await getDormantBrands()).map(b => b.slug)
  const brandSlugs = Array.from(new Set([...offers.map(o => o.brandSlug).filter(Boolean), ...dormant]))

  const staticRoutes: MetadataRoute.Sitemap = [
    { url: BASE_URL, lastModified: new Date(), changeFrequency: 'daily', priority: 1 },
    { url: `${BASE_URL}/explorer`, lastModified: new Date(), changeFrequency: 'daily', priority: 0.9 },
    { url: `${BASE_URL}/createurs`, lastModified: new Date(), changeFrequency: 'weekly', priority: 0.8 },
    { url: `${BASE_URL}/marques`, lastModified: new Date(), changeFrequency: 'weekly', priority: 0.8 },
    { url: `${BASE_URL}/categories`, lastModified: new Date(), changeFrequency: 'weekly', priority: 0.8 },
    { url: `${BASE_URL}/black-friday`, lastModified: new Date(), changeFrequency: 'daily', priority: 0.9 },
    { url: `${BASE_URL}/rejoindre`, lastModified: new Date(), changeFrequency: 'yearly', priority: 0.3 },
    { url: `${BASE_URL}/cgu`, lastModified: new Date(), changeFrequency: 'yearly', priority: 0.2 },
    { url: `${BASE_URL}/confidentialite`, lastModified: new Date(), changeFrequency: 'yearly', priority: 0.2 },
  ]

  // Seuls les créateurs qui ont au moins un code affiché ont une page utile.
  const activeCreators = new Set(offers.map(o => o.creator))
  const creatorRoutes: MetadataRoute.Sitemap = creators
    .filter(c => c.slug && activeCreators.has(c.name))
    .map(creator => ({
      url: `${BASE_URL}/createur/${creator.slug}`,
      lastModified: new Date(),
      changeFrequency: 'weekly' as const,
      priority: 0.7,
    }))

  const categoryRoutes: MetadataRoute.Sitemap = categories
    .filter(c => c.slug)
    .map(category => ({
      url: `${BASE_URL}/categorie/${category.slug}`,
      lastModified: new Date(),
      changeFrequency: 'weekly' as const,
      priority: 0.7,
    }))

  const brandRoutes: MetadataRoute.Sitemap = brandSlugs
    .map(slug => ({
      url: `${BASE_URL}/marque/${slug}`,
      lastModified: new Date(),
      changeFrequency: 'weekly' as const,
      priority: 0.6,
    }))

  // Pages « code <marque> <créateur> » : seulement celles qui ont une offre affichée.
  const duoRoutes: MetadataRoute.Sitemap = (await getDuos())
    .filter(d => offers.some(o => o.brandSlug === d.brandSlug && o.creator === d.creator))
    .map(d => ({
      url: `${BASE_URL}/code/${d.slug}`,
      lastModified: new Date(),
      changeFrequency: 'weekly' as const,
      priority: 0.6,
    }))

  return [...staticRoutes, ...duoRoutes, ...creatorRoutes, ...categoryRoutes, ...brandRoutes]
}
