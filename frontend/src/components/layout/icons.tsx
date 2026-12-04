import type { SVGProps } from "react";

/** Small stroke icon set for navigation (24px grid, drawn for AgroMind; no icon dependency). */
const paths: Record<string, string> = {
  dashboard: "M4 13h6V4H4v9Zm0 7h6v-4H4v4Zm10 0h6v-9h-6v9Zm0-16v4h6V4h-6Z",
  farms: "M3 20h18M5 20V10l7-5 7 5v10M9 20v-5h6v5",
  intelligence: "M12 3v3m0 12v3M3 12h3m12 0h3M6.3 6.3l2.1 2.1m7.2 7.2 2.1 2.1m0-11.4-2.1 2.1m-7.2 7.2-2.1 2.1M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z",
  planting: "M12 21v-9m0 0c0-4 3-7 8-7 0 4-3 7-8 7Zm0 3c0-3.5-2.5-6-7-6 0 3.5 2.5 6 7 6Z",
  soil: "M3 9h18M3 14h18M3 19h18M8 4c1 1 3 1 4 0s3-1 4 0",
  irrigation: "M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11Z",
  yield: "M4 20V10m6 10V4m6 16v-7m4 7H2",
  disease: "M5 19C5 10 11 5 20 4c-1 9-6 15-15 15Zm0 0 7-7",
  reports: "M7 3h7l5 5v13H7V3Zm7 0v5h5M10 13h6m-6 4h6",
  settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm7.4-3a7.4 7.4 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a7.5 7.5 0 0 0-2-1.2L14.5 3h-4l-.4 2.6a7.5 7.5 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6a7.4 7.4 0 0 0 0 2.4l-2 1.6 2 3.4 2.4-1a7.5 7.5 0 0 0 2 1.2l.4 2.6h4l.4-2.6a7.5 7.5 0 0 0 2-1.2l2.4 1 2-3.4-2-1.6c.1-.4.1-.8.1-1.2Z",
  admin: "M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6l-8-3Zm-3 9 2 2 4-4",
  logout: "M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10",
  menu: "M4 7h16M4 12h16M4 17h16",
  close: "M6 6l12 12M18 6 6 18",
  collapse: "M15 6l-6 6 6 6",
  expand: "M9 6l6 6-6 6",
  up: "M12 19V5m-6 6 6-6 6 6",
};

export type IconName = keyof typeof paths;

export function Icon({ name, className = "size-5", ...rest }: { name: IconName } & SVGProps<SVGSVGElement>) {
  return (
    <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round"
      strokeLinejoin="round" className={className} {...rest}>
      <path d={paths[name]} />
    </svg>
  );
}
