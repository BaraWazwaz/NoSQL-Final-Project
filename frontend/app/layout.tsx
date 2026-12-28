import { Suspense , type ReactNode } from "react";
import { Alexandria, IBM_Plex_Sans_Arabic } from "next/font/google";
import Providers from "@/components/providers";
import Shell from "@/components/shell";
import { Splash } from "@/components/states";
import "./globals.css";

const alexandria = Alexandria({ subsets: ["arabic", "latin"], variable: "--font-alexandria" });
const plex = IBM_Plex_Sans_Arabic({
  subsets: ["arabic", "latin"],
  weight: ["400", "500", "600"],
  variable: "--font-plex",
});

export const metadata = {
  description: "Heritage sites, guided tours and guesthouses in Palestine",
};

export default function RootLayout({ children }: { children?: ReactNode }) {
  return (
    // The language and direction are changed in the browser (see providers.js), after the page arrives.
    <html lang="en" dir="ltr" className={`${alexandria.variable} ${plex.variable}`} suppressHydrationWarning>
      <body>
        <Suspense fallback={<Splash />}>
          <Providers>
            <Shell>{children}</Shell>
          </Providers>
        </Suspense>
      </body>
    </html>
  );
}
