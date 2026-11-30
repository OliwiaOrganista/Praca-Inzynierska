import { ScheduleGrid } from '../components/ScheduleGrid';

export function Dashboard() {
  return (
    <main className="min-h-full px-4 py-8 md:px-8">
      <section className="mx-auto max-w-7xl space-y-6">
        <div className="rounded-[2rem] bg-slate-950 px-8 py-10 text-white shadow-2xl">
          <p className="mb-2 text-sm uppercase tracking-[0.3em] text-teal-300">Cloud Shift Manager</p>
          <h1 className="max-w-2xl text-4xl font-black leading-tight md:text-6xl">Centralne zarządzanie grafikiem pracy i zmianami.</h1>
          <p className="mt-4 max-w-2xl text-slate-300">Panel oparty o architekturę chmurową, JWT, RBAC, NestJS i React zgodnie z wymaganiami pracy.</p>
        </div>
        <ScheduleGrid />
      </section>
    </main>
  );
}
