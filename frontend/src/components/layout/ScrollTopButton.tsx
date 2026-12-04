import { useEffect, useState } from "react";
import { Icon } from "./icons";

/** Floating "back to top" control; appears once the page has been scrolled past one screen. */
export function ScrollTopButton({ threshold = 600 }: { threshold?: number }) {
  const [shown, setShown] = useState(false);
  useEffect(() => {
    let raf = 0;
    const onScroll = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => setShown(window.scrollY > threshold));
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { cancelAnimationFrame(raf); window.removeEventListener("scroll", onScroll); };
  }, [threshold]);

  const toTop = () => {
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    document.getElementById("main")?.focus({ preventScroll: true });
  };

  return (
    <button
      type="button"
      onClick={toTop}
      aria-hidden={!shown}
      tabIndex={shown ? 0 : -1}
      className={`scroll-top fixed right-5 bottom-5 z-30 flex size-12 items-center justify-center rounded-full bg-leaf-deep text-white shadow-lg ${shown ? "is-shown" : ""}`}
    >
      <Icon name="up" />
      <span className="sr-only">Back to top</span>
    </button>
  );
}
