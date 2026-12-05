import type { ReactNode, CSSProperties } from 'react'

// Icônes dessinées pour Backed (aucun emoji, aucun visuel externe).
// Elles font 1em : la taille se règle avec font-size, la couleur avec color.

function Svg({ children, fill = false, style }: { children: ReactNode; fill?: boolean; style?: CSSProperties }) {
  return (
    <svg
      width="1em" height="1em" viewBox="0 0 24 24" aria-hidden="true" focusable="false"
      fill={fill ? 'currentColor' : 'none'}
      stroke={fill ? 'none' : 'currentColor'}
      strokeWidth={1.7} strokeLinecap="round" strokeLinejoin="round"
      style={{ display: 'block', flexShrink: 0, ...style }}
    >
      {children}
    </svg>
  )
}

const CATEGORY_ICONS: Record<string, ReactNode> = {
  // couverts
  food: <><path d="M7 3v7.5M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10" /><path d="M17.5 3c-2.2 1.600-3.200 4-3.200 7 0 1.700 1.100 2.500 3.200 2.500V21" /></>,
  // manette
  'tech-gaming': <><path d="M6.500 8h11a4.500 4.500 0 0 1 4.500 4.500v2.200a3 3 0 0 1-5.300 1.900L15 14.800H9l-1.700 1.800A3 3 0 0 1 2 14.700v-2.200A4.500 4.500 0 0 1 6.500 8Z" /><path d="M7.500 10.800v3M6 12.300h3" /><circle cx="16" cy="11.500" r=".6" fill="currentColor" /><circle cx="18" cy="13.500" r=".6" fill="currentColor" /></>,
  // avion
  voyage: <path d="M21 4.500c-.9-.9-2.600-.6-3.800.6L13.600 8.700 5.300 6.800l-1.200 1.200 6.200 3.200-3 3.300-3-.4-.9.900 3.400 1.600 1.600 3.400.9-.9-.4-3 3.300-3 3.200 6.200 1.200-1.200-1.900-8.300 3.600-3.600c1.200-1.200 1.500-2.900.6-3.800Z" />,
  // patte
  animaux: <><ellipse cx="5.500" cy="11" rx="1.700" ry="2.200" /><ellipse cx="9.300" cy="6.500" rx="1.700" ry="2.200" /><ellipse cx="14.700" cy="6.500" rx="1.700" ry="2.200" /><ellipse cx="18.500" cy="11" rx="1.700" ry="2.200" /><path d="M12 12.500c3 0 5.500 2.700 5.500 5.200 0 1.700-1.500 2.400-3 1.900-.9-.3-1.600-.5-2.500-.5s-1.600.2-2.500.5c-1.500.5-3-.2-3-1.900 0-2.500 2.500-5.200 5.500-5.200Z" /></>,
  // sac
  ecommerce: <><path d="M5 8h14l-1 12.500H6L5 8Z" /><path d="M9 8V7a3 3 0 0 1 6 0v1" /></>,
  // billet
  finance: <><rect x="2.500" y="6" width="19" height="12" rx="2" /><circle cx="12" cy="12" r="2.800" /><path d="M6 12h.01M18 12h.01" /></>,
  // pulsation
  sante: <path d="M3 12.500h4l2.300-6 4.400 11 2.300-5H21" />,
  // livre
  education: <><path d="M4 5.500A1.500 1.500 0 0 1 5.500 4H20v13H5.500A1.500 1.500 0 0 0 4 18.500V5.500Z" /><path d="M4 18.500A1.500 1.500 0 0 0 5.500 20H20v-3" /></>,
  // voiture
  auto: <><path d="M3.500 16.500v-4l1.900-4.400A2 2 0 0 1 7.200 7h9.600a2 2 0 0 1 1.800 1.200l1.900 4.400v4a1 1 0 0 1-1 1h-1.200M3.500 16.500a1 1 0 0 0 1 1h1.200M9.200 17.500h5.600M3.500 12.500h17" /><circle cx="7.500" cy="17.500" r="1.800" /><circle cx="16.500" cy="17.500" r="1.800" /></>,
  // cadre
  decoration: <><rect x="3" y="4" width="18" height="16" rx="1.800" /><path d="M6 17l4-5 3 3.500 2-2.500 3 4" /><circle cx="15.500" cy="8.500" r="1.300" /></>,
  // écran / lecture
  divertissement: <><rect x="3" y="5" width="18" height="14" rx="2.500" /><path d="M10 9.200v5.600l4.800-2.800Z" /></>,
  // t-shirt
  mode: <path d="M8.500 4 3.500 6.500l1.800 4 2.200-.9V20h9V9.600l2.200.9 1.800-4L15.500 4a3.600 3.600 0 0 1-7 0Z" />,
  // haltère
  sport: <path d="M6.500 7v10M17.500 7v10M3.500 9.500v5M20.500 9.500v5M6.500 12h11" />,
  // cœur
  rencontres: <path d="M12 20.500S3.500 15.500 3.500 9.500A4.500 4.500 0 0 1 12 7.500a4.500 4.500 0 0 1 8.500 2c0 6-8.500 11-8.500 11Z" />,
  // étincelles
  beaute: <><path d="M10.500 4l1.700 4.800L17 10.500l-4.800 1.700L10.500 17l-1.700-4.800L4 10.500l4.800-1.700Z" /><path d="M18 3.500v4M16 5.500h4M18.500 15.500v4M16.500 17.500h4" /></>,
  // étiquette (catégorie inconnue)
  autre: <><path d="M3.500 12.800V5a1.500 1.500 0 0 1 1.500-1.500h7.800c.4 0 .8.200 1.100.4l7.100 7.100c.6.600.6 1.500 0 2.100l-7.800 7.800c-.6.600-1.500.6-2.100 0l-7.100-7.100c-.3-.3-.5-.7-.5-1.100Z" /><circle cx="8" cy="8" r="1.200" fill="currentColor" /></>,
}
CATEGORY_ICONS['food-courses'] = CATEGORY_ICONS.food

export function CategoryIcon({ slug, style }: { slug?: string; style?: CSSProperties }) {
  return <Svg style={style}>{(slug && CATEGORY_ICONS[slug]) || CATEGORY_ICONS.autre}</Svg>
}

export function ArrowUpRightIcon({ style }: { style?: CSSProperties }) {
  return <Svg style={{ display: 'inline-block', verticalAlign: '-0.12em', ...style }}><path d="M7 17 17 7M8.500 7H17v8.500" /></Svg>
}

export function SearchIcon({ style }: { style?: CSSProperties }) {
  return <Svg style={style}><circle cx="10.500" cy="10.500" r="6.500" /><path d="m15.500 15.500 5 5" /></Svg>
}

export function FlameIcon({ style }: { style?: CSSProperties }) {
  return <Svg style={style}><path d="M12 21c-3.900 0-6.500-2.600-6.500-6.200 0-2.800 1.700-4.600 3.200-6.200C10 7.200 10.800 5.800 10.800 3c3.400 1.700 5.100 4.400 5.600 6.900.6-.4 1-1.100 1.200-2 1.200 1.700 1.900 3.700 1.900 5.900C19.500 18.400 16.400 21 12 21Z" /></Svg>
}

export function HeartIcon({ style }: { style?: CSSProperties }) {
  return <Svg fill style={style}><path d="M12 20.800S3 15.700 3 9.300A4.800 4.800 0 0 1 12 7a4.800 4.800 0 0 1 9 2.300c0 6.400-9 11.500-9 11.500Z" /></Svg>
}

export function SnowflakeIcon({ style }: { style?: CSSProperties }) {
  return (
    <Svg style={style}>
      <path d="M12 2.500v19M3.800 7.250l16.400 9.500M3.800 16.750l16.400-9.500" />
      <path d="m9.500 4.500 2.500 2 2.500-2M9.500 19.500l2.500-2 2.500 2" />
    </Svg>
  )
}
