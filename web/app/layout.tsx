import "@fontsource-variable/inter";
import "./style.css";
export const metadata = {
  title: "GovernMind · Steward workspace",
  description:
    "Review synthetic governance cases with policy evidence and decision memory.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
