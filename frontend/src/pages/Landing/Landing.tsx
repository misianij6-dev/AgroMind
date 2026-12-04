import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { Wordmark } from "../../components/layout/AppLayout";
import { ScrollTopButton } from "../../components/layout/ScrollTopButton";
import { useAuth } from "../../context/AuthContext";

/* Public landing page. Photographs are licensed from Wikimedia Commons (credits in the footer and in
   public/images/CREDITS.md); they are stand-ins until AgroMind has photographs of its own farmers. */

const img = (name: string, widths: number[]) => ({
  src: `/images/${name}-${widths[0]}.webp`,
  srcSet: widths.map((w) => `/images/${name}-${w}.webp ${w}w`).join(", "),
});

const QUESTIONS: { q: string; module: string; how: string }[] = [
  { q: "Which month should I plant?", module: "Planting advisor",
    how: "scores every month against ten years of rain and temperature at your farm, then checks the Kenyan crop calendar." },
  { q: "Do my soil and climate suit this crop?", module: "Soil & weather",
    how: "rates pH, texture, nutrients, rain and temperature from your soil test or ISRIC SoilGrids, on the FAO scale from S1 to N." },
  { q: "How much water does the crop need this week?", module: "Irrigation advisor",
    how: "works out crop water use from the 7-day forecast with the FAO-56 method, minus the rain that will reach the roots." },
  { q: "What harvest can I expect?", module: "Yield predictor",
    how: "estimates tonnes per hectare and shows where that sits between a typical and an attainable harvest." },
  { q: "What is wrong with this leaf?", module: "Crop disease",
    how: "reads a photo of a maize, tomato or potato leaf and names the likely disease with the next steps to take." },
];

// Example Intelligence Centre result: maize, weighted exactly as the live IASDS (iasds-v1) does it.
const EXAMPLE = [
  { key: "S", label: "Soil suitability", weight: 25, score: 68, color: "#8a5a00", text: "#fff" },
  { key: "W", label: "Weather suitability", weight: 20, score: 85, color: "#6f9bb3", text: "#17301f" },
  { key: "P", label: "Planting window", weight: 20, score: 90, color: "#e2a817", text: "#17301f" },
  { key: "Y", label: "Yield potential", weight: 20, score: 72, color: "#2e6b3f", text: "#fff" },
  { key: "R", label: "Water resources", weight: 15, score: 88, color: "#2c6e91", text: "#fff" },
];
const EXAMPLE_TOTAL = EXAMPLE.reduce((s, c) => s + (c.score * c.weight) / 100, 0).toFixed(1);

const SOURCES: { name: string; gives: string }[] = [
  { name: "NASA POWER", gives: "Daily and monthly rain, temperature, sunshine and humidity since 1981, for any point on the map." },
  { name: "Open-Meteo", gives: "The 7-day forecast, including reference evapotranspiration." },
  { name: "ISRIC SoilGrids", gives: "Soil pH, texture and organic carbon estimates when you have no soil test." },
  { name: "FAO-56", gives: "Crop coefficients and the water-balance method used by irrigation engineers." },
  { name: "FAO GIEWS", gives: "Kenyan crop calendars, used to check every planting window." },
  { name: "PlantVillage", gives: "Labelled leaf images used to train the disease model." },
];

const CREDITS: { by: string; file: string; licence: string; licenceUrl: string }[] = [
  { by: "CIAT", file: "2DU_Kenya37_(5366730311).jpg", licence: "CC BY-SA 2.0", licenceUrl: "https://creativecommons.org/licenses/by-sa/2.0/" },
  { by: "Cut angles", file: "Maize_and_beans_farm.jpg", licence: "CC BY-SA 4.0", licenceUrl: "https://creativecommons.org/licenses/by-sa/4.0/" },
  { by: "Dr Parthasarathy Seethapathy", file: "Septoria_lycopersici_malagutii_leaf_spot_on_tomato_leaf.jpg", licence: "CC BY 3.0 US", licenceUrl: "https://creativecommons.org/licenses/by/3.0/us/" },
  { by: "Steve Mwongera", file: "Potatoes_farm_in_Meru_County_Kenya.jpg", licence: "CC BY-SA 4.0", licenceUrl: "https://creativecommons.org/licenses/by-sa/4.0/" },
  { by: "Samuel Kiongo", file: "Harvested_Tomatoes.jpg", licence: "CC BY-SA 4.0", licenceUrl: "https://creativecommons.org/licenses/by-sa/4.0/" },
  { by: "Anitah Pezz", file: "Maize_plantation_farm.jpg", licence: "CC BY-SA 4.0", licenceUrl: "https://creativecommons.org/licenses/by-sa/4.0/" },
  { by: "CIAT", file: "Maize_on_a_Mount_Kenya_farm.jpg", licence: "CC BY-SA 2.0", licenceUrl: "https://creativecommons.org/licenses/by-sa/2.0/" },
];

function PrimaryLink({ to, children, onDark }: { to: string; children: ReactNode; onDark?: boolean }) {
  return (
    <Link to={to} className={`lp-btn inline-flex min-h-12 items-center justify-center rounded-ctl px-6 font-bold ${onDark ? "bg-maize text-ink hover:bg-[#edb92e]" : "bg-leaf text-white hover:bg-leaf-deep"}`}>
      {children}
    </Link>
  );
}

function SecondaryLink({ to, children, onDark }: { to: string; children: ReactNode; onDark?: boolean }) {
  return (
    <Link to={to} className={`lp-btn inline-flex min-h-12 items-center justify-center rounded-ctl border-2 px-6 font-bold ${onDark ? "border-white/70 text-white hover:bg-white/10" : "border-leaf text-leaf-deep hover:bg-leaf-pale"}`}>
      {children}
    </Link>
  );
}

function Photo({ name, widths, alt, sizes, className = "", position, eager }: {
  name: string; widths: number[]; alt: string; sizes: string; className?: string; position?: string; eager?: boolean;
}) {
  const { src, srcSet } = img(name, widths);
  return (
    <img src={src} srcSet={srcSet} sizes={sizes} alt={alt} loading={eager ? "eager" : "lazy"} decoding="async"
      fetchPriority={eager ? "high" : undefined}
      className={`h-full w-full object-cover ${className}`} style={position ? { objectPosition: position } : undefined} />
  );
}

/** Adds `is-in` once the element scrolls into view (the one scroll reveal on the page). */
function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (typeof IntersectionObserver === "undefined") { setInView(true); return; }
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setInView(true); io.disconnect(); } }, { threshold: 0.35 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return { ref, inView };
}

function ScorePanel() {
  const { ref, inView } = useReveal<HTMLDivElement>();
  return (
    <div ref={ref} className={`lp-panel rounded-panel bg-panel p-5 text-ink shadow-[0_24px_60px_-30px_rgba(0,0,0,.55)] sm:p-7 ${inView ? "is-in" : ""}`}
      role="group" aria-label="Example Intelligence Centre result for maize">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-line pb-5">
        <div>
          <p className="font-bold">Maize, planted in November</p>
          <p className="text-sm text-ink-soft">Example result</p>
        </div>
        <div className="text-right">
          <p className="num text-4xl leading-none font-extrabold">{EXAMPLE_TOTAL}<span className="text-lg font-bold text-ink-soft"> / 100</span></p>
          <p className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-leaf-pale px-3 py-1 text-sm font-bold text-leaf-deep">
            <svg aria-hidden viewBox="0 0 16 16" className="size-4"><path d="M3 8.5 6.5 12 13 4.5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /></svg>
            Favourable
          </p>
        </div>
      </div>
      <ul className="mt-5 space-y-2.5">
        {EXAMPLE.map((c, i) => (
          <li key={c.key} className="grid grid-cols-[minmax(0,1fr)] gap-1 sm:grid-cols-[10.5rem_minmax(0,1fr)] sm:items-center sm:gap-3">
            <p className="text-sm leading-tight"><span className="font-bold">{c.label}</span> <span className="text-ink-soft">{c.weight}%</span></p>
            <div className="h-9 overflow-hidden rounded-md bg-ground" role="img" aria-label={`${c.label}: ${c.score} out of 100`}>
              <div className="lp-bar flex h-full items-center justify-end rounded-md px-3"
                style={{ width: `${c.score}%`, background: c.color, color: c.text, transitionDelay: `${i * 90}ms` }}>
                <span className="num font-bold">{c.score}</span>
              </div>
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-5 rounded-ctl bg-caution-pale px-4 py-3 text-sm">
        <span className="font-bold">Weakest factor: soil.</span> A pH of 5.3 is below maize's preferred 5.5 to 7.0; liming
        before planting would lift this score.
      </p>
    </div>
  );
}

export default function Landing() {
  const { user } = useAuth();
  const year = new Date().getFullYear();
  return (
    <div className="lp bg-ground text-ink">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-ctl focus:bg-panel focus:px-4 focus:py-3 focus:font-bold">
        Skip to content
      </a>

      <header className="lp-wrap flex h-18 items-center justify-between gap-4">
        <Link to="/welcome" aria-label="AgroMind home" className="inline-flex min-h-11 items-center rounded-ctl"><Wordmark /></Link>
        <nav aria-label="Main" className="flex items-center gap-1 sm:gap-2">
          <a href="#questions" className="lp-link hidden min-h-11 items-center px-3 font-bold md:inline-flex">What it answers</a>
          <a href="#data" className="lp-link hidden min-h-11 items-center px-3 font-bold md:inline-flex">Data sources</a>
          {user ? (
            <PrimaryLink to="/">Open my dashboard</PrimaryLink>
          ) : (
            <>
              <Link to="/login" className="lp-link inline-flex min-h-11 items-center px-3 font-bold">Sign in</Link>
              <span className="hidden sm:inline-flex"><PrimaryLink to="/register">Create an account</PrimaryLink></span>
            </>
          )}
        </nav>
      </header>

      <main id="main" tabIndex={-1} className="outline-none">
        {/* Hero: text on the ground colour, the farmer's photograph bleeding to the right edge */}
        <section className="lp-hero grid lg:min-h-[calc(100dvh-4.5rem)] lg:grid-cols-[minmax(0,1fr)_minmax(0,1.08fr)]" data-enter>
          <div className="lp-hero-copy order-2 flex flex-col justify-center py-9 lg:order-1 lg:py-10">
            <h1 className="lp-h1 max-w-[16ch]">Crop advice for Kenyan farms, worked out from each field's own rain and soil</h1>
            <p className="lp-rise mt-5 max-w-[54ch] text-lg text-ink-soft" style={{ animationDelay: "120ms" }}>
              AgroMind helps farmers growing maize, beans, tomatoes and potatoes choose a planting month, plan
              irrigation and estimate the harvest. Every answer shows the data behind it and says what is missing.
            </p>
            <div className="lp-rise mt-7 flex flex-col gap-3 sm:flex-row" style={{ animationDelay: "220ms" }}>
              {user ? <PrimaryLink to="/">Open my dashboard</PrimaryLink> : <PrimaryLink to="/register">Create a free account</PrimaryLink>}
              <SecondaryLink to="/login">Sign in</SecondaryLink>
            </div>
            <dl className="lp-rise mt-8 grid max-w-xl grid-cols-3 gap-4 border-t border-line pt-6" style={{ animationDelay: "320ms" }}>
              {[["10 years", "of rain and temperature at your location"], ["7 days", "of forecast behind each irrigation plan"], ["4 crops", "maize, beans, tomatoes and potatoes"]].map(([n, t]) => (
                <div key={n}>
                  <dt className="num text-2xl font-extrabold sm:text-3xl">{n}</dt>
                  <dd className="mt-1 text-sm leading-snug text-ink-soft">{t}</dd>
                </div>
              ))}
            </dl>
            <div aria-hidden className="mt-7 hidden max-w-xl space-y-1.5 lg:block">
              {[92, 78, 64, 85, 70].map((w, i) => (
                <div key={i} className="lp-horizon h-2.5 rounded-full"
                  style={{ width: `${w}%`, background: ["#e2a817", "#8fb996", "#c9a66b", "#6f9bb3", "#a7c4a0"][i], animationDelay: `${380 + i * 70}ms` }} />
              ))}
            </div>
          </div>
          <div className="lp-hero-photo relative order-1 h-[34vh] min-h-56 overflow-hidden sm:h-[44vh] lg:order-2 lg:h-auto">
            <Photo name="hero" widths={[1200, 800, 2000]} eager sizes="(min-width: 1024px) 52vw, 100vw" position="42% 35%"
              alt="A Kenyan farmer in a field holds up a maize tassel to inspect it" />
          </div>
        </section>

        {/* The five questions */}
        <section id="questions" className="lp-section">
          <div className="lp-wrap grid items-center gap-10 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:gap-16">
            <div className="lp-frame aspect-[4/3] overflow-hidden rounded-panel lg:aspect-[4/5]">
              <Photo name="intercrop" widths={[800, 1400]} sizes="(min-width: 1024px) 40vw, 100vw" position="60% 50%"
                alt="Maize growing among bean plants on a small farm" />
            </div>
            <div>
              <h2 className="lp-h2">Five questions AgroMind answers for every farm</h2>
              <ul className="mt-8 divide-y divide-line border-y border-line">
                {QUESTIONS.map((x) => (
                  <li key={x.q} className="py-5">
                    <h3 className="lp-h3">{x.q}</h3>
                    <p className="mt-1.5 text-ink-soft"><span className="font-bold text-ink">{x.module}</span> {x.how}</p>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        {/* Intelligence Centre: the one scroll reveal (the bars fill in) */}
        <section className="lp-section bg-leaf-deep text-white">
          <div className="lp-wrap grid items-center gap-10 lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)] lg:gap-16">
            <div>
              <h2 className="lp-h2 text-white">One score for a crop on your farm, with its reasons beside it</h2>
              <p className="mt-6 max-w-[52ch] text-lg text-white/85">
                The Intelligence Centre combines the five answers into a single score out of 100. Soil carries a quarter
                of the weight, weather, planting window and yield a fifth each, and water the remaining 15%.
              </p>
              <ul className="mt-8 max-w-[52ch] space-y-4 text-white/85">
                <li className="flex gap-3"><Dot />A missing part is left out and the rest are reweighted. With less than 60% of the weight available, no score is given.</li>
                <li className="flex gap-3"><Dot />Conflicts, such as good rain on poor soil, are listed next to the score instead of averaged away.</li>
                <li className="flex gap-3"><Dot />A severe soil or climate limit caps the result, however good the other parts look.</li>
              </ul>
            </div>
            <ScorePanel />
          </div>
        </section>

        {/* Photo row: answers in field units */}
        <section className="lp-section">
          <div className="lp-wrap">
            <h2 className="lp-h2 max-w-[22ch]">Advice in the units you already work with</h2>
            <div className="mt-10 grid gap-8 md:grid-cols-3 md:gap-6">
              {[
                { name: "leaf", widths: [700, 1200], position: "35% 50%", alt: "A tomato leaf with brown spots and yellowing edges, held in a hand",
                  title: "Leaf problems, named", body: "Photograph a maize, tomato or potato leaf to get the likely disease, how sure the model is and what to do next. When the model is offline, the page says so instead of guessing." },
                { name: "sprinkler", widths: [700, 1200], position: "50% 60%", alt: "A potato field in leaf, watered by a sprinkler in the distance",
                  title: "Water in litres", body: "Irrigation comes as millimetres and litres per hectare for the next 7 days, after taking away the rain the forecast expects to reach the roots." },
                { name: "harvest", widths: [700, 1200], position: "50% 50%", alt: "A pile of freshly picked tomatoes on a sack at the edge of a field",
                  title: "Harvest in tonnes", body: "Yield is estimated in tonnes per hectare and placed between a typical and an attainable harvest for your crop." },
              ].map((c) => (
                <article key={c.name}>
                  <div className="lp-frame aspect-[4/3] overflow-hidden rounded-panel">
                    <Photo name={c.name} widths={c.widths} sizes="(min-width: 768px) 30vw, 100vw" position={c.position} alt={c.alt} />
                  </div>
                  <h3 className="lp-h3 mt-5">{c.title}</h3>
                  <p className="mt-2 text-ink-soft">{c.body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* Open data and honesty */}
        <section id="data" className="lp-section border-t border-line bg-panel">
          <div className="lp-wrap grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:gap-16">
            <div>
              <h2 className="lp-h2 max-w-[18ch]">Built on open data you can check</h2>
              <p className="mt-6 max-w-[50ch] text-lg text-ink-soft">
                Every result lists its sources and the date the data was fetched. Estimates are marked as estimates, old
                soil tests are flagged, and missing information is never counted as good news.
              </p>
              <div className="mt-8 flex items-baseline gap-4 border-l-4 border-maize pl-5">
                <p className="num text-5xl font-extrabold">87.5%</p>
                <p className="max-w-[30ch] text-ink-soft">of test locations got a best planting month within one month of the Kenyan crop calendar.</p>
              </div>
              <div className="lp-frame mt-10 hidden aspect-[16/9] overflow-hidden rounded-panel lg:block">
                <Photo name="maize-stand" widths={[800, 1400]} sizes="40vw" position="50% 45%" alt="Tall maize plants with fresh silks in a dense stand" />
              </div>
            </div>
            <dl className="divide-y divide-line border-y border-line">
              {SOURCES.map((s) => (
                <div key={s.name} className="grid gap-1 py-5 sm:grid-cols-[10rem_minmax(0,1fr)] sm:gap-6">
                  <dt className="font-display text-lg font-bold" style={{ fontStretch: "88%" }}>{s.name}</dt>
                  <dd className="text-ink-soft">{s.gives}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        {/* Close */}
        <section className="lp-close relative overflow-hidden text-white">
          <div className="absolute inset-0">
            <Photo name="tassel" widths={[1200, 2000]} sizes="100vw" position="30% 40%" alt="A maize tassel in flower above green leaves on a farm" />
            <div className="absolute inset-0 bg-[linear-gradient(90deg,rgba(23,48,31,0.05)_0%,rgba(23,48,31,0.55)_45%,rgba(23,48,31,0.88)_70%)] max-lg:bg-[linear-gradient(180deg,rgba(23,48,31,0.15)_0%,rgba(23,48,31,0.9)_60%)]" />
          </div>
          <div className="lp-wrap relative flex min-h-[78vh] items-end py-16 lg:items-center lg:justify-end">
            <div className="max-w-lg">
              <h2 className="lp-h2 text-white">Add your farm and get its first planting advice today</h2>
              <p className="mt-5 text-lg text-white/85">
                AgroMind is free to use. All it needs is your farm's location on the map; a soil test sharpens the advice
                but isn't required.
              </p>
              <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                {user ? <PrimaryLink to="/farms/new" onDark>Add a farm</PrimaryLink> : <PrimaryLink to="/register" onDark>Create a free account</PrimaryLink>}
                <SecondaryLink to="/login" onDark>Sign in</SecondaryLink>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-line bg-ground py-10">
        <div className="lp-wrap">
          <div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-center">
            <Wordmark />
            <nav aria-label="Footer" className="flex flex-wrap gap-x-2 gap-y-1">
              <Link to="/login" className="lp-link inline-flex min-h-11 items-center px-2">Sign in</Link>
              <Link to="/register" className="lp-link inline-flex min-h-11 items-center px-2">Create an account</Link>
              <a href="https://github.com/misianij6-dev/AgroMind" className="lp-link inline-flex min-h-11 items-center px-2">Source code</a>
            </nav>
          </div>
          <p className="mt-6 text-sm text-ink-soft">
            AgroMind gives decision support, not guarantees. © {year} AgroMind.
          </p>
          <p className="mt-2 text-xs leading-relaxed text-ink-soft">
            Photographs from Wikimedia Commons, resized and cropped:{" "}
            {CREDITS.map((c, i) => (
              <span key={c.file}>
                <a className="underline underline-offset-2" href={`https://commons.wikimedia.org/wiki/File:${c.file}`}>{c.by}</a>{" "}
                (<a className="underline underline-offset-2" href={c.licenceUrl}>{c.licence}</a>){i < CREDITS.length - 1 ? ", " : "."}
              </span>
            ))}
          </p>
        </div>
      </footer>
      <ScrollTopButton threshold={900} />
    </div>
  );
}

function Dot() {
  return <span aria-hidden className="mt-2.5 size-2 shrink-0 rounded-full bg-maize" />;
}
