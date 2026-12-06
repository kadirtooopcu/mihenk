import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Mihenk", template: "%s · Mihenk" },
  description: "Kendi yapay zekâ ajanlarınızı dolaylı prompt injection'a karşı test edin.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="tr" className="h-full antialiased">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
