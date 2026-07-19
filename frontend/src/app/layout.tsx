// app/layout.tsx
import type { Metadata } from 'next';
import '../styles/globals.css';

export const metadata: Metadata = {
  title: 'Traffic Analytics Dashboard',
  description: 'Hệ thống đếm lưu lượng giao thông và dự báo mật độ đường',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" className="dark">
      <body className="bg-mesh antialiased overflow-hidden">
        {children}
      </body>
    </html>
  );
}
