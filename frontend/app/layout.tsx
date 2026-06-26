import "./styles.css";

export const metadata = {
  title: "Rate Tracker",
  description: "Interest-rate dashboard backed by the Django API"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
