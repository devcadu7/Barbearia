/** Ícone M1 (mesma geometria de public/m1-icone.svg), inline para herdar currentColor. */
export default function Icone({ titulo }) {
  return (
    <svg viewBox="0 0 64 64" aria-hidden={titulo ? undefined : true} role={titulo ? 'img' : undefined} aria-label={titulo}>
      <polygon points="32.00,3.00 57.11,17.50 57.11,46.50 32.00,61.00 6.89,46.50 6.89,17.50" fill="none" stroke="currentColor" strokeWidth="3" strokeLinejoin="round" />
      <g fill="currentColor" transform="translate(32 32) scale(0.78) translate(-32.9 -32)">
        <rect x="14" y="20" width="2.6" height="24" />
        <polygon points="14,20 19.5,20 30,44 27.2,44" />
        <polygon points="27.2,44 28.8,44 38.6,20 37,20" />
        <rect x="35.4" y="20" width="5" height="24" />
        <rect x="10.8" y="20" width="9" height="1.8" />
        <rect x="10.4" y="42.2" width="9.6" height="1.8" />
        <rect x="33.4" y="20" width="9.2" height="1.8" />
        <rect x="32.6" y="42.2" width="10.8" height="1.8" />
        <rect x="47" y="20" width="5" height="24" />
        <polygon points="47,20 52,20 52,22 43.6,26.4 43.6,24.6" />
        <rect x="44" y="42.2" width="11" height="1.8" />
      </g>
    </svg>
  )
}
