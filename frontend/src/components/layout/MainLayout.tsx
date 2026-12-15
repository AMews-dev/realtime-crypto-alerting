import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';

export function MainLayout() {
  return (
    <div className="min-h-screen w-full bg-slate-950 text-slate-100 flex flex-col">
      <Navbar />

      <main className="flex-1 w-full flex flex-col">
        <Outlet />
      </main>
    </div>
  );
}