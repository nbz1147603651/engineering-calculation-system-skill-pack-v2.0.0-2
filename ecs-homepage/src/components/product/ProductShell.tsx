import { useEffect, useRef, useState } from "react";
import Icon from "./Icon";
import { platformDetails } from "./platformCatalog";
import type { ProductCopy, ProductLanguage } from "./content";
import siteLinks from "@/data/siteLinks.json";

/** Ordered platform strip under the hero: the six most common entry points. */
const railPlatforms = [
  "codex",
  "opencode",
  "qoder",
  "dsh",
  "zcode",
  "minimax-code",
].map(platformDetails);
const brandSite = siteLinks.find((site) => site.id === "brand");

export function ProductHeader({
  copy,
  language,
  onLanguageChange,
}: {
  copy: ProductCopy;
  language: ProductLanguage;
  onLanguageChange: (value: ProductLanguage) => void;
}) {
  const [open, setOpen] = useState(false);
  const header = useRef<HTMLElement>(null);
  const menuButton = useRef<HTMLButtonElement>(null);
  const nav = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!open) return;
    const desktop = window.matchMedia("(min-width: 681px)");
    const close = () => setOpen(false);
    const closeOnOutsidePress = (event: PointerEvent) => {
      if (event.target instanceof Node && !header.current?.contains(event.target)) close();
    };
    nav.current?.querySelector("a")?.focus();
    desktop.addEventListener("change", close);
    document.addEventListener("pointerdown", closeOnOutsidePress);
    return () => {
      desktop.removeEventListener("change", close);
      document.removeEventListener("pointerdown", closeOnOutsidePress);
    };
  }, [open]);

  return (
    <header
      className="product-header"
      ref={header}
      onKeyDown={(event) => {
        if (!open || event.key !== "Escape") return;
        setOpen(false);
        menuButton.current?.focus();
      }}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false);
      }}
    >
      <div className="container header-inner">
        <a href="#top" className="brand" aria-label="NIMO Engineering">
          <img
            src="./nimo-mascot.png"
            alt=""
            width="40"
            height="54"
            decoding="async"
            fetchPriority="high"
          />
          <span>NIMO<span className="brand-product"> Engineering</span></span>
        </a>
        <nav
          id="site-nav"
          ref={nav}
          className={open ? "header-nav is-open" : "header-nav"}
          aria-label={language === "zh" ? "主导航" : "Main navigation"}
        >
          {brandSite && <a className="brand-home-link" href={brandSite.url}>NIMO Software <Icon name="arrow" size={14} /></a>}
          {["#overview", "#workflow", "#platforms"].map((href, index) => (
            <a key={href} href={href} onClick={() => setOpen(false)}>
              {copy.nav[index]}
            </a>
          ))}
        </nav>
        <div className="header-actions">
          <button
            className="language-button"
            onClick={() => onLanguageChange(language === "zh" ? "en" : "zh")}
            aria-label={language === "zh" ? "Switch to English" : "切换到中文"}
          >
            {language === "zh" ? "EN" : "中文"}
          </button>
          <a className="button button-primary header-download" href="#install">
            {copy.installLink}
          </a>
          <button
            className="mobile-menu"
            type="button"
            ref={menuButton}
            aria-label={copy.menu}
            aria-expanded={open}
            aria-controls="site-nav"
            onClick={() => setOpen((previous) => !previous)}
          >
            <Icon name="menu" />
          </button>
        </div>
      </div>
    </header>
  );
}

function ClientPreview({ copy }: { copy: ProductCopy }) {
  const [rise, setRise] = useState(4);
  const length = 200;
  const top = 111 - rise * 8;
  const result = ((rise / length) * 100).toFixed(2) + "%";
  return (
    <figure className="client-preview calculation-sheet">
      <figcaption>
        <svg width="37" height="24" viewBox="0 0 37 24" fill="none" stroke="currentColor" strokeWidth="1.3" aria-hidden="true">
          <path d="M2 21 35 3v18H2ZM29 21v-6h6M2 12h7v3" />
        </svg>
        {copy.preview}
      </figcaption>
      <div className="slope-drawing">
        <svg viewBox="0 0 480 164" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.2">
          <path d="M45 39V145M420 20V145M45 112H454" strokeDasharray="4 4" />
          <path d="M45 137H420m-375-5 6 10m369-10 6 10" />
          <path d={"M45 111H420V" + top + "Z"} fill="var(--orange)" fillOpacity=".08" />
          <line x1="45" y1="111" x2="420" y2={top} className="slope-line" stroke="var(--orange)" strokeWidth="2.2" />
          <path d={"M437 111V" + top + "m-4 0h8m-8 " + (111-top) + "h8"} />
          <path d="M45 111H420" />
          <circle cx="45" cy="111" r="4" fill="white" stroke="var(--orange)" />
          <circle cx="420" cy={top} r="4" fill="white" stroke="var(--orange)" />
          <g stroke="none" fill="currentColor" fontSize="15" fontFamily="inherit">
            <text x="232" y="156" textAnchor="middle">L = {length} m</text>
            <text x="416" y={top - 12} textAnchor="end">Δh = {rise.toFixed(1)} m</text>
          </g>
        </svg>
      </div>
      <label className="slope-control">
        <span>{copy.rise} Δh</span>
        <input type="range" min="1" max="10" step="0.5" value={rise}
          aria-valuetext={rise.toFixed(1) + " m"} onChange={event => setRise(Number(event.target.value))} />
        <strong>{rise.toFixed(1)} m</strong>
      </label>
      <div className="slope-result">
        <span className="slope-equation">
          <span>{copy.slope} <i>i</i> = Δh / L</span>
          <span>= {rise.toFixed(1)} / {length}</span>
        </span>
        <output aria-label={copy.slope}>{result}</output>
      </div>
      <p>{copy.run} {length} m · {copy.adjust}</p>
    </figure>
  );
}

export function ProductHero({ copy }: { copy: ProductCopy }) {
  return (
    <>
      <section className="container product-hero" id="top">
        <div className="hero-copy">
          <h1>
            {copy.heading[0]}
            <br />
            <span>{copy.heading[1]}</span>
          </h1>
          <p className="hero-intro">{copy.intro}</p>
          <div className="hero-actions">
            <a href="#install" className="button button-primary">
              <Icon name="download" />
              {copy.installLink}
            </a>
            <a href="#workflow" className="text-link">
              {copy.explore}
              <Icon name="arrow" />
            </a>
          </div>
          <p className="runtime-note">{copy.runtime}</p>
        </div>
        <ClientPreview copy={copy} />
      </section>
      <div className="container">
        <div className="platform-rail">
          <strong>{copy.rail}</strong>
          <div className="rail-items">
            {railPlatforms.map((platform) => (
              <span className="rail-item" key={platform.id}>
                <img
                  src={platform.logo}
                  alt=""
                  width="19"
                  height="19"
                  loading="lazy"
                />
                {platform.name}
              </span>
            ))}
          </div>
        </div>
      </div>
      <section className="container overview-section" id="overview">
        <h2>{copy.overview}</h2>
        <div className="pillars">
          {copy.pillars.map(([title, text], index) => (
            <article key={title}>
              <Icon className="pillar-icon" name={index === 0 ? "log" : index === 1 ? "flow" : "check"} size={40} />
              <h3>
                <span>0{index + 1}</span>
                {title}
              </h3>
              <p>{text}</p>
            </article>
          ))}
        </div>
      </section>
    </>
  );
}

export function ProductFooter({
  copy,
  language,
  version,
}: {
  copy: ProductCopy;
  language: ProductLanguage;
  version: string;
}) {
  return (
    <footer className="container product-footer">
      <a className="footer-wordmark" href="#top">
        NIMO<span>Engineering</span>
      </a>
      <p>{copy.footer}</p>
      <span>
        © {new Date().getFullYear()} {copy.rights} · v{version}
      </span>
      <nav className="related-sites" aria-label={language === "zh" ? "NIMO 家族" : "NIMO family"}>
        <span className="related-sites-label" aria-hidden="true">{language === "zh" ? "NIMO 家族" : "NIMO family"}</span>
        {siteLinks.map((site) => {
          const label = language === "zh" ? site.name : site.nameEn;
          return site.id === "nimo-engineering"
            ? <a href={site.url} key={site.id} aria-current="page">{label}</a>
            : (
              <a href={site.url} key={site.id}>
                {label}
                {site.id === "zjic-homepage" ? <span className="external-mark" aria-hidden="true"> ↗</span> : null}
              </a>
            );
        })}
      </nav>
    </footer>
  );
}
