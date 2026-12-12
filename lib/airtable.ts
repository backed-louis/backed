import { unstable_cache } from 'next/cache'
import { AVANTAGE } from './seo'
import { clickStats, parClassement, parisDate, type ClickRecord, type ClickStats, type Snapshot } from './classement'

const BASE_ID = process.env.AIRTABLE_BASE_ID
const API_KEY = process.env.AIRTABLE_API_KEY
const API_URL = `https://api.airtable.com/v0/${BASE_ID}`

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

// Airtable accepte 5 requêtes par seconde et par base. Au-delà, il répond 429 et
// bloque la base pendant 30 secondes : toutes les pages rendues à ce moment-là
// tombaient en erreur (« This page couldn't load »). On espace donc les requêtes
// d'au moins 250 ms (4 par seconde), et en cas de 429 on attend la fin du blocage.
let nextSlot = 0
async function waitTurn() {
  const now = Date.now()
  const at = Math.max(now, nextSlot)
  nextSlot = at + 250
  if (at > now) await sleep(at - now)
}

const RETRY_429 = [5000, 10000, 20000] // 35 s au total : couvre le blocage de 30 s
const RETRY_5XX = [1000, 2000, 4000]

async function fetchTable(table: string, params: Record<string, string | string[]> = {}) {
  const allRecords: any[] = []
  let offset: string | undefined

  do {
    const url = new URL(`${API_URL}/${encodeURIComponent(table)}`)
    Object.entries(params).forEach(([k, v]) => ([] as string[]).concat(v).forEach((one) => url.searchParams.append(k, one)))
    if (offset) url.searchParams.set('offset', offset)

    let res: Response | undefined
    for (let attempt = 0; ; attempt++) {
      await waitTurn()
      let failure: unknown = null
      try {
        // Pas de cache par requête ici : c'est le jeu de données entier qui est mis
        // en cache (voir loadData), une seule fois pour tout le site.
        // Le signal neuf à chaque essai empêche Next de « mémoriser » la requête :
        // sans lui, chaque nouvel essai renvoyait la même réponse 429 sans rappeler Airtable.
        res = await fetch(url.toString(), {
          headers: { Authorization: `Bearer ${API_KEY}` },
          cache: 'no-store',
          signal: AbortSignal.timeout(15000),
        })
      } catch (err) {
        failure = err // réseau coupé ou Airtable trop lent : on réessaie comme une erreur serveur
      }
      const status = failure ? 0 : res!.status
      const delays = status === 429 ? RETRY_429 : status === 0 || status >= 500 ? RETRY_5XX : []
      if (attempt >= delays.length) {
        if (failure) throw failure
        break
      }
      await sleep(delays[attempt])
    }

    if (!res || !res.ok) {
      const err = res ? await res.text() : ''
      throw new Error(`Airtable [${table}] ${res?.status}: ${err}`)
    }

    const data = await res.json()
    allRecords.push(...(data.records || []))
    offset = data.offset
  } while (offset)

  return { records: allRecords }
}

export interface Offer {
  id: string
  brand: string
  brandSlug: string
  brandDescription: string
  brandLogo: string | null
  brandWebsite: string | null
  creator: string
  category: string
  code: string
  benefit: string
  type: string
  homepagePosition: number | null
  sourceUrl: string
  slug: string
  clicks: number // clics au total (regroupés par marque + créateur, voir lib/classement.ts)
  weekClicks: number // clics des 7 derniers jours
  endDate: string | null
  blackFriday: boolean
  seen: string | null // dernière vidéo où le créateur a partagé l'offre (« Vu le »), sinon sa date d'ajout
}

// Ancien code (offre inactive ou expirée) : affiché sur les pages marques et créateurs, sans bouton copier.
export interface PastOffer {
  code: string
  benefit: string
  brand: string
  brandSlug: string
  creator: string
  seen: string | null
}

export interface Category {
  id: string
  name: string
  slug: string
  priority: number
  offerCount: number
}

export interface Creator {
  id: string
  name: string
  slug: string
  platforms: string[]
  channelId: string
  avatar: string | null
}

export interface Brand {
  id: string
  name: string
  slug: string
}

// ─── Données Airtable, mises en cache une fois pour tout le site ─────────────

type RawData = { offers: any[]; brands: any[]; creators: any[]; categories: any[]; clickRecords: ClickRecord[]; snapshots: Snapshot[]; past: any[] }

type MapsResult = {
  brandsMap: Record<string, { name: string; slug: string; description: string; logo: string | null; website: string | null; category: string }>
  creatorsMap: Record<string, string>
  stats: ClickStats
  categoriesMap: Record<string, string>
  categoriesList: Category[]
}

// Filtre Airtable : offre active ET non expirée (End Date vide ou >= aujourd'hui)
const ACTIVE_NOT_EXPIRED =
  'AND({Status}="Active", OR({End Date}="", IS_AFTER({End Date}, DATEADD(TODAY(), -1, \'days\'))))'

async function fetchAll(): Promise<RawData> {
  // Requêtes l'une après l'autre (et espacées par waitTurn) pour rester sous la limite.
  const offers = (await fetchTable('Offers', { filterByFormula: ACTIVE_NOT_EXPIRED })).records
  const brands = (await fetchTable('Brands')).records
  const creators = (await fetchTable('Creators')).records
  const categories = (await fetchTable('Categories')).records
  const { clickRecords, snapshots } = await fetchClicks()
  const past = await fetchPast()
  return { offers, brands, creators, categories, clickRecords, snapshots, past }
}

// Anciens codes des 12 derniers mois (offres inactives ou expirées, avec un code). En cas
// d'échec, les pages s'affichent simplement sans la section « Anciens codes ».
const PAST_OFFERS =
  'AND({Code}!="", IS_AFTER(CREATED_TIME(), DATEADD(TODAY(), -365, \'days\')), ' +
  'OR({Status}!="Active", AND({End Date}!="", IS_BEFORE({End Date}, TODAY()))))'

async function fetchPast(): Promise<any[]> {
  try {
    return (await fetchTable('Offers', {
      filterByFormula: PAST_OFFERS,
      'fields[]': ['Code', 'Benefit', 'Brand', 'Creator', 'Vu le', 'End Date'],
    })).records
  } catch (err) {
    console.error('Anciens codes indisponibles :', err)
    return []
  }
}

// Clics de toutes les offres (actives ou non, pour retrouver les clics mal attribués) et
// relevés des 15 derniers jours. En cas d'échec, le classement se rabat sur le champ Clicks.
async function fetchClicks(): Promise<Pick<RawData, 'clickRecords' | 'snapshots'>> {
  try {
    const clicked = (await fetchTable('Offers', { filterByFormula: '{Clicks}>0', 'fields[]': ['Slug', 'Clicks'] })).records
    const suivi = (await fetchTable('Suivi quotidien', {
      filterByFormula: "IS_AFTER({Date}, DATEADD(TODAY(), -15, 'days'))",
      'fields[]': ['Date', 'Clics par offre'],
    })).records
    return {
      clickRecords: clicked.map((r: any) => ({ id: r.id, slug: r.fields['Slug'] || '', clicks: r.fields['Clicks'] || 0 })),
      snapshots: suivi.flatMap((r: any) => {
        try {
          return [{ date: r.fields['Date'] || '', clicks: JSON.parse(r.fields['Clics par offre'] || '{}') }]
        } catch {
          return []
        }
      }),
    }
  } catch (err) {
    console.error('Clics de la semaine indisponibles, classement sur le champ Clicks :', err)
    return { clickRecords: [], snapshots: [] }
  }
}

// Une seule entrée de cache partagée par toutes les pages et toutes les fonctions
// Vercel, renouvelée au plus une fois par heure (comme l'ISR du site). Tant que le
// renouvellement échoue, Next continue de servir la dernière version réussie.
const cachedFetchAll = unstable_cache(fetchAll, ['airtable-data-v4'], { revalidate: 3600, tags: ['airtable'] })

// En plus, dans chaque instance : une seule lecture en cours à la fois, et la
// dernière lecture réussie en secours si Airtable ne répond pas.
let inflight: Promise<RawData> | null = null
let lastGood: RawData | null = null
let lastFailure: { at: number; err: unknown } | null = null

async function loadData(): Promise<RawData> {
  if (!inflight) {
    // Échec il y a moins de 30 s et rien en secours : inutile de refaire 35 s d'essais
    // dans la même page (métadonnées puis contenu), on affiche tout de suite l'erreur.
    if (!lastGood && lastFailure && Date.now() - lastFailure.at < 30_000) throw lastFailure.err
    inflight = cachedFetchAll()
      .then((d) => {
        lastFailure = null
        return (lastGood = d)
      })
      .catch((err) => {
        if (lastGood) {
          console.error('Airtable indisponible, dernière version utilisée :', err)
          return lastGood
        }
        lastFailure = { at: Date.now(), err }
        throw err
      })
      .finally(() => {
        inflight = null
      })
  }
  return inflight
}

function buildMapsFrom(data: RawData): MapsResult {
  const categoriesMap: Record<string, string> = {}
  const categoriesList: Category[] = []

  data.categories.forEach((r: any) => {
    categoriesMap[r.id] = r.fields['Name'] || ''
    categoriesList.push({
      id: r.id,
      name: r.fields['Name'] || '',
      slug: r.fields['Slug'] || '',
      priority: r.fields['Priority'] || 0,
      offerCount: 0,
    })
  })

  const brandsMap: MapsResult['brandsMap'] = {}
  data.brands.forEach((r: any) => {
    const categoryId = r.fields['Category']?.[0]
    const website = r.fields['Website'] || ''

    let logo: string | null = null
    if (website) {
      try {
        const domain = new URL(website).hostname
        logo = `https://www.google.com/s2/favicons?domain=${domain}&sz=128`
      } catch {}
    }

    brandsMap[r.id] = {
      name: r.fields['Name'] || '',
      slug: r.fields['slug'] || '',
      description: r.fields['Description'] || '',
      logo,
      website: website || null,
      category: categoriesMap[categoryId] || '',
    }
  })

  const creatorsMap: Record<string, string> = {}
  data.creators.forEach((r: any) => {
    creatorsMap[r.id] = r.fields['Name'] || ''
  })

  const stats = clickStats(data.clickRecords || [], data.snapshots || [], parisDate())

  return { brandsMap, creatorsMap, stats, categoriesMap, categoriesList }
}

async function buildMaps(): Promise<MapsResult> {
  return buildMapsFrom(await loadData())
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function mapOffer(r: any, brandsMap: any, creatorsMap: any, stats?: ClickStats): Offer {
  const brandId = r.fields['Brand']?.[0]
  const creatorId = r.fields['Creator']?.[0]
  const brand = brandsMap[brandId] ?? { name: '', slug: '', description: '', logo: null, website: null, category: '' }
  const key = r.fields['Slug'] || r.id
  const ownClicks = r.fields['Clicks'] || 0

  return {
    id: r.id,
    brand: brand.name,
    brandSlug: brand.slug,
    brandDescription: brand.description,
    brandLogo: brand.logo,
    brandWebsite: brand.website,
    creator: creatorsMap[creatorId] || '',
    category: brand.category,
    code: r.fields['Code'] || '',
    benefit: cleanBenefit(r.fields['Benefit'] || ''),
    type: r.fields['Type'] || '',
    homepagePosition: r.fields['Homepage Position'] ?? null,
    sourceUrl: r.fields['Source URL'] || '',
    slug: r.fields['Slug'] || '',
    clicks: Math.max(ownClicks, stats?.total[key] ?? 0),
    weekClicks: stats?.week[key] ?? 0,
    endDate: r.fields['End Date'] || null,
    blackFriday: Boolean(r.fields['Black Friday']),
    seen: r.fields['Vu le'] || (r.createdTime ? String(r.createdTime).slice(0, 10) : null),
  }
}

// Les textes d'offres viennent des descriptions de vidéos. Backed ne parle pas de « liens affiliés » :
// le lien est celui du créateur (la majuscule du début est conservée).
export function cleanBenefit(text: string): string {
  return (text || '')
    .replace(/\b(lien|code)s?\s+affili[ée]s?(?![A-Za-zÀ-ÿ])/gi, (m) => {
      const mot = /^lien/i.test(m) ? 'lien' : 'code'
      const nom = `${mot}${/s\s+affili/i.test(m) ? 's' : ''} du créateur`
      return m[0] === m[0].toUpperCase() ? nom[0].toUpperCase() + nom.slice(1) : nom
    })
    .replace(/\baffili[ée]s?(?![A-Za-zÀ-ÿ])/gi, 'du créateur')
}

// Avantage concret et chiffré : « 20 € offerts », « -15 % », « 4 mois offerts », « 7 jours gratuits »…
const ADVANTAGE = /\d+([.,]\d+)?\s?(%|€|euros?\b|mois\b|jours?\b|ans?\b|go\b)|offert|gratuit|essai/i
const PRICE_ONLY = /\d+([.,]\d+)?\s?(€|euros?)\s?(TTC\s?)?(\/|par)\s?mois/i
const DISCOUNT_WORDS = /réduc|offert|gratuit|essai|remise|moins|économi|-\s?\d|%|bonus|cashback|seulement/i
// « 100 % AMD », « 100 % français » : une caractéristique, pas une remise. « 100 % » ne compte que
// suivi d'un mot qui en fait un avantage (remboursé, offert, gratuit…).
const NOT_A_DISCOUNT = /(?<![\d.,-])100\s?%(?!\s*(rembours|offert|gratuit|de (réduc|remise)|cashback))/gi

// Offre « lien » : pas de code, mais un lien personnel du créateur (ex. get.revolut.com/…/SQueezie)
// avec un avantage chiffré. Les liens sans avantage, ou qui renvoient juste à la vidéo, restent masqués.
export function isLinkOffer(offer: Pick<Offer, 'code' | 'sourceUrl' | 'benefit'>): boolean {
  if (offer.code.trim()) return false
  let host = ''
  try {
    host = new URL(offer.sourceUrl).hostname.replace(/^www\./, '').toLowerCase()
  } catch {
    return false
  }
  if (/(^|\.)(youtube\.com|youtu\.be)$/.test(host)) return false
  const b = (offer.benefit || '').replace(NOT_A_DISCOUNT, '')
  if (!ADVANTAGE.test(b) || /newsletter/i.test(b)) return false
  // Un simple prix (« 12 € TTC/mois ») n'est pas un avantage, sauf s'il est présenté comme une remise.
  return !(PRICE_ONLY.test(b) && !DISCOUNT_WORDS.test(b))
}

// Garde-fou : une offre n'est affichée que si
// - elle a un code promo, ou un lien personnel du créateur avec un avantage chiffré ;
// - sa marque a une fiche complète (nom, slug, description, catégorie), pour que
//   chaque page marque soit propre (fiches complétées par scripts/complete-brands.js).
// Les offres dont la date de fin est passée sont déjà exclues par ACTIVE_NOT_EXPIRED.
function hasValidBrand(offer: Offer): boolean {
  return Boolean(
    (offer.code.trim() || isLinkOffer(offer)) &&
    offer.brand && offer.brandSlug &&
    offer.brandDescription?.trim() && offer.category
  )
}

// Garde-fou anti-doublons : une seule offre par (créateur, marque, code ou lien).
// On garde la plus récente (createdTime), et on conserve l'ordre d'origine des offres.
function dedupeRecords(records: any[]): any[] {
  const keyOf = (r: any) => {
    const creator = r.fields['Creator']?.[0] || ''
    const brand = r.fields['Brand']?.[0] || ''
    const code = String(r.fields['Code'] || '').trim().toLowerCase()
    const url = String(r.fields['Source URL'] || '').split('?')[0].toLowerCase().replace(/\/$/, '')
    return `${creator}|${brand}|${code || url || r.id}`
  }

  const newest = new Map<string, any>()
  for (const r of records) {
    const k = keyOf(r)
    const current = newest.get(k)
    if (!current || String(r.createdTime) > String(current.createdTime)) newest.set(k, r)
  }

  const keptIds = new Set(Array.from(newest.values()).map((r) => r.id))
  return records.filter((r) => keptIds.has(r.id))
}

// ─── Exports ──────────────────────────────────────────────────────────────────

// Section « Les codes les plus copiés » de la page d'accueil : le vrai classement des offres
// actives avec un code (clics de la semaine, puis au total), une seule offre par marque.
// Il y a toujours 6 offres tant que le site en a 6 : à défaut de clics, l'ordre alphabétique départage.
export async function getFeaturedOffers(limit = 6): Promise<Offer[]> {
  return topOffers(await getAllOffers(), limit)
}

export function topOffers(offers: Offer[], limit: number): Offer[] {
  const seen = new Set<string>()
  const picked: Offer[] = []
  for (const o of offers.filter((o) => o.code.trim()).sort(parClassement)) {
    if (picked.length >= limit) break
    if (seen.has(o.brandSlug)) continue
    seen.add(o.brandSlug)
    picked.push(o)
  }
  return picked
}

export async function getCategories(): Promise<Category[]> {
  const { categoriesList } = await buildMaps()
  return categoriesList.sort((a, b) => a.priority - b.priority)
}

export async function getAllOffers(): Promise<Offer[]> {
  const data = await loadData()
  const { brandsMap, creatorsMap, stats } = buildMapsFrom(data)

  return dedupeRecords(data.offers)
    .map((r: any) => mapOffer(r, brandsMap, creatorsMap, stats))
    .filter(hasValidBrand)
}

const byName = (a: { name: string }, b: { name: string }) => a.name.localeCompare(b.name, 'fr')

// Anciens codes, du plus récent au plus ancien, un seul par marque + code, sans les codes
// encore actifs pour la même marque ni ceux sans avantage concret.
export async function getPastOffers(): Promise<PastOffer[]> {
  const data = await loadData()
  const { brandsMap, creatorsMap } = buildMapsFrom(data)
  const active = new Set(
    (await getAllOffers()).map((o) => `${o.brandSlug}|${o.code.trim().toLowerCase()}`)
  )
  const seen = new Set<string>()
  return (data.past || [])
    .map((r: any): PastOffer => {
      const brand = brandsMap[r.fields['Brand']?.[0]]
      return {
        code: String(r.fields['Code'] || '').trim(),
        benefit: cleanBenefit(r.fields['Benefit'] || ''),
        brand: brand?.name || '',
        brandSlug: brand?.slug || '',
        creator: creatorsMap[r.fields['Creator']?.[0]] || '',
        seen: r.fields['Vu le'] || r.fields['End Date'] || (r.createdTime ? String(r.createdTime).slice(0, 10) : null),
      }
    })
    .filter((p: PastOffer) => p.code && p.brandSlug && p.creator && p.code.length <= 24 && !/\s/.test(p.code) && AVANTAGE.test(p.benefit))
    .sort((a: PastOffer, b: PastOffer) => String(b.seen).localeCompare(String(a.seen)))
    .filter((p: PastOffer) => {
      const k = `${p.brandSlug}|${p.code.toLowerCase()}`
      if (active.has(k) || seen.has(k)) return false
      seen.add(k)
      return true
    })
}

export async function getAllCreators(): Promise<Creator[]> {
  const data = await loadData()

  return data.creators
    .map((r: any) => ({
      id: r.id,
      name: r.fields['Name'] || '',
      slug: r.fields['Slug'] || '',
      platforms: r.fields['Platforms'] || [],
      channelId: r.fields['Channel ID'] || '',
      avatar: r.fields['Avatar'] || null,
    }))
    .sort(byName)
}

export async function getAllBrands(): Promise<Brand[]> {
  const data = await loadData()

  return data.brands
    .map((r: any) => ({
      id: r.id,
      name: r.fields['Name'] || '',
      slug: r.fields['slug'] || '',
    }))
    .filter((b: Brand) => b.slug)
    .sort(byName)
}

// Marques qui ont eu des offres mais n'en ont plus aucune affichable. Leur page reste en ligne :
// sans cela, elle répond 404 et Google la retire, alors que c'est souvent une page qui amène du monde.
export async function getDormantBrands() {
  const data = await loadData()
  const { brandsMap } = buildMapsFrom(data)
  const active = new Set((await getAllOffers()).map((o) => o.brandSlug))
  return data.brands
    .filter((r: any) => r.fields['Offers']?.length)
    .map((r: any) => brandsMap[r.id])
    .filter((b) => b.name && b.slug && b.description.trim() && b.category && !active.has(b.slug))
}
