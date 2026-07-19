// app/page.tsx
'use client';

import { AppProvider, useAppStore } from '@/lib/store';
import Sidebar from '@/components/layout/Sidebar';
import Header from '@/components/layout/Header';
import UploaderScreen from '@/components/uploader/UploaderScreen';
import DashboardScreen from '@/components/dashboard/DashboardScreen';

function AppShell() {
  const { state } = useAppStore();

  return (
    <div className="flex h-screen w-screen overflow-hidden">
      {/* Sidebar */}
      <Sidebar />

      {/* Main content area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header />

        {/* Content */}
        <main className="flex-1 overflow-hidden">
          {state.activeTab === 'uploader' ? (
            <UploaderScreen />
          ) : (
            <DashboardScreen />
          )}
        </main>
      </div>
    </div>
  );
}

export default function HomePage() {
  return (
    <AppProvider>
      <AppShell />
    </AppProvider>
  );
}
