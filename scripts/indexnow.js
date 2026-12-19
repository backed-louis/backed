/**
 * Backed – Envoi des pages du plan du site à IndexNow (Bing, Yandex, Seznam, Naver…).
 * Bing alimente la recherche de ChatGPT et de Copilot : une page connue de Bing peut y être citée.
 * La clé est publique par conception : elle est servie à https://www.backed.fr/<clé>.txt.
 * Usage : node scripts/indexnow.js
 */

const HOST = 'www.backed.fr'
const KEY = 'a2b18e872a48e2c63b19f9575c8c4f89'
const SITEMAP = `https://${HOST}/sitemap.xml`

async function main() {
  const res = await fetch(SITEMAP)
  if (!res.ok) throw new Error(`Plan du site illisible : ${res.status}`)
  const xml = await res.text()
  const urlList = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1].trim())
  console.log(`${urlList.length} pages trouvées dans le plan du site`)
  if (!urlList.length) return

  // IndexNow accepte jusqu'à 10 000 adresses par envoi.
  for (let i = 0; i < urlList.length; i += 10000) {
    const batch = urlList.slice(i, i + 10000)
    const r = await fetch('https://api.indexnow.org/indexnow', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList: batch }),
    })
    // 200 : reçu ; 202 : reçu, clé en cours de vérification. Le reste est une erreur.
    console.log(`IndexNow : ${r.status} pour ${batch.length} pages`)
    if (r.status !== 200 && r.status !== 202) {
      console.error(await r.text())
      process.exit(1)
    }
  }
}

main().catch((err) => {
  console.error(err)
  process.exit(1)
})
