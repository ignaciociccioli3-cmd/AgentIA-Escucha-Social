import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agentia Merlo",
  description: "Regional social listening dashboard",
  icons: {
    icon: "/icon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
