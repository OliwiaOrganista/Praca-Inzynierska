import React, { useEffect, useState } from 'react';

interface Shift {
  id: string;
  date: string;
  startTime: string;
  endTime: string;
  restaurant?: {
    name: string;
  } | null;
}

export const ScheduleGrid: React.FC = () => {
  const [shifts, setShifts] = useState<Shift[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch('/api/schedules', {
      headers: {
        Authorization: `Bearer ${localStorage.getItem('token')}`,
      },
    })
      .then(async (res) => {
        if (!res.ok) {
          throw new Error(`Nie udało się pobrać grafiku (HTTP ${res.status}).`);
        }
        const data: unknown = await res.json();
        if (!Array.isArray(data)) {
          throw new Error('Odpowiedź serwera ma nieprawidłowy format.');
        }
        setShifts(data);
      })
      .catch((err: Error) => {
        console.error('Błąd pobierania harmonogramu:', err);
        setError(err.message);
      });
  }, []);

  return (
    <div className="rounded-3xl border border-slate-200/80 bg-white/85 p-6 shadow-[0_20px_60px_rgba(15,23,42,0.12)] backdrop-blur">
      <h2 className="mb-4 text-2xl font-bold text-slate-800">Twój aktualny grafik zmianowy</h2>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        {shifts.map((shift) => (
          <div key={shift.id} className="rounded-2xl border border-teal-200 bg-teal-50 p-4">
            <p className="font-semibold text-teal-900">{new Date(shift.date).toLocaleDateString()}</p>
            <p className="text-sm text-slate-600">Godziny: {shift.startTime} - {shift.endTime}</p>
            {shift.restaurant?.name && <p className="text-sm font-medium text-teal-800">{shift.restaurant.name}</p>}
          </div>
        ))}
      </div>
    </div>
  );
};
