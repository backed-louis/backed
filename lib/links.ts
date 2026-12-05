// Liens externes de Backed, au même endroit.
export const YOUTUBE_URL = 'https://www.youtube.com/@backed-fr'
export const INSTAGRAM_URL = 'https://instagram.com/backedfr'
export const TIKTOK_URL = 'https://tiktok.com/@backedfr'
// Tous les comptes de Backed (balise sameAs des données structurées : Google relie ces comptes au site).
export const SOCIAL_URLS = [YOUTUBE_URL, INSTAGRAM_URL, TIKTOK_URL]

// Domaine principal du site (celui du sitemap, des balises canoniques et d'Open Graph).
export const SITE_URL = 'https://www.backed.fr'

// Image de partage par défaut (aperçu des liens sur Instagram, WhatsApp, X…). Les pages qui définissent leur propre
// openGraph doivent la remettre : Next.js remplace l'objet de la page, il ne le fusionne pas avec celui du layout.
export const OG_IMAGES = [{ url: `${SITE_URL}/og-image.png`, width: 1200, height: 630, alt: 'Backed — Les codes promo de tes créateurs YouTube' }]
