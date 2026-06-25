import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Speed-to-Lead Voice Agent",
  description: "A LiveKit voice-agent console for instant lead response, routing, qualification, and CRM logging."
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
