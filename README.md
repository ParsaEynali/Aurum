<div align="center">

<img src="preview/preview.svg" alt="Aurum — luxury bakery front-end experience" width="100%" />

# ✨ Aurum

**A luxury bakery front-end experience — four pages of golden animations, built with nothing but HTML, CSS and JavaScript.**

No frameworks. No build step. No backend. Open it and it shines.

[![Live Demo](https://img.shields.io/badge/🥐_Live_Demo-GitHub_Pages-d4af37?style=for-the-badge)](https://parsaeynali.github.io/Aurum/)
[![License](https://img.shields.io/badge/License-MIT-d4af37?style=for-the-badge)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/ParsaEynali/Aurum?style=for-the-badge&color=f1d97b)](https://github.com/ParsaEynali/Aurum/stargazers)
[![No Dependencies](https://img.shields.io/badge/Dependencies-0-22c55e?style=for-the-badge)](#-features)

</div>

---

## 🗺 Pages

| Route | Page |
|---|---|
| `/` | Home — shimmering gold hero, floating particles, magnetic CTAs |
| `/about/` | The story — scroll-reveal text, tilt gallery, house values |
| `/menu/` | The menu — pastry cards with pointer-tracked glow borders |
| `/bakers/` | The team — portrait cards with color-reveal hover |

## ✨ Features

- 🥇 **Gold-on-black design** — serif typography, shimmering gradient headlines, hand-tuned easing curves
- 🖱 **Click effects** — golden ripple bursts radiate from every press
- 🧲 **Magnetic buttons** — CTAs lean toward your cursor and snap back
- 🃏 **3D tilt cards** — cards rotate in perspective with a glow that follows the pointer
- 🌊 **Scroll reveals** — staggered entrances via `IntersectionObserver`
- 🌌 **Ambient particles** — slow-floating golden dust in every hero
- 💡 **Cursor glow** — a soft golden light trails the mouse (auto-disabled on touch)
- 📱 **Fully responsive** — animated slide-in navigation on mobile
- ♿ **Accessible** — ARIA labels, keyboard-friendly, full `prefers-reduced-motion` support
- 📷 **Imagery** — photos from [Unsplash](https://unsplash.com) (free to use under the Unsplash License)

## 🚀 Quick Start

```bash
git clone https://github.com/ParsaEynali/Aurum.git
cd Aurum
```

Then open `index.html` in your browser — or serve it statically:

```bash
python3 -m http.server 8000
```

Deploy it anywhere static files live: GitHub Pages, Netlify, Vercel — zero configuration needed.

## 🎨 Make It Yours

Every color lives in the `:root` block at the top of `style.css`:

```css
:root {
  --gold: #d4af37;
  --bg: #0b0a08;
}
```

Swap the gold for emerald or ruby and the whole site — buttons, glows, particles, cards — follows. All copy is Lorem Ipsum placeholder text, ready to be replaced with yours.

## 🤝 Contributing

Issues and PRs are welcome — new pages, new effects, performance tweaks. Open an issue first for bigger ideas.

## 📄 License

MIT — see [LICENSE](LICENSE).

👤 Created by **[@ParsaEynali](https://github.com/ParsaEynali)**

<div align="center">

**If Aurum made you hover around for a minute, leave a star** ⭐

</div>
