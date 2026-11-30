import { FormEvent, useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

type Availability = {
  id: string;
  date: string;
  startTime: string;
  endTime: string;
};

function getTodayDate() {
  const today = new Date();
  const month = String(today.getMonth() + 1).padStart(2, '0');
  const day = String(today.getDate()).padStart(2, '0');
  return `${today.getFullYear()}-${month}-${day}`;
}

export function EmployeeAvailability() {
  const { role } = useAuth();
  const [availabilities, setAvailabilities] = useState<Availability[]>([]);
  const [date, setDate] = useState(getTodayDate);
  const [startTime, setStartTime] = useState('');
  const [endTime, setEndTime] = useState('');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function loadAvailabilities() {
    try {
      const response = await fetch('/api/availabilities', {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      });
      if (!response.ok) {
        throw new Error(`Nie udało się pobrać dyspozycji (HTTP ${response.status}).`);
      }

      const data: unknown = await response.json();
      if (!Array.isArray(data)) {
        throw new Error('Serwer zwrócił dyspozycje w nieprawidłowym formacie.');
      }
      setAvailabilities(data);
      setError(null);
    } catch (loadError) {
      console.error('Błąd pobierania dyspozycji:', loadError);
      setError(loadError instanceof Error ? loadError.message : 'Nieznany błąd pobierania dyspozycji.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadAvailabilities();
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccess(null);

    try {
      const response = await fetch(editingId ? `/api/availabilities/${encodeURIComponent(editingId)}` : '/api/availabilities', {
        method: editingId ? 'PATCH' : 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({ date, startTime, endTime }),
      });
      if (!response.ok) {
        const body: { message?: string | string[] } = await response.json();
        const message = Array.isArray(body.message) ? body.message.join(', ') : body.message;
        throw new Error(message || `Nie udało się zapisać dyspozycji (HTTP ${response.status}).`);
      }

      setStartTime('');
      setEndTime('');
      setEditingId(null);
      setDate(getTodayDate());
      setSuccess(editingId ? 'Zaktualizowano dyspozycję.' : 'Zapisano dyspozycję.');
      await loadAvailabilities();
    } catch (submitError) {
      console.error('Błąd zapisywania dyspozycji:', submitError);
      setError(submitError instanceof Error ? submitError.message : 'Nieznany błąd zapisywania dyspozycji.');
    } finally {
      setSubmitting(false);
    }
  }

  function handleEdit(availability: Availability) {
    setEditingId(availability.id);
    setDate(availability.date.slice(0, 10));
    setStartTime(availability.startTime);
    setEndTime(availability.endTime);
    setError(null);
    setSuccess(null);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function cancelEdit() {
    setEditingId(null);
    setDate(getTodayDate());
    setStartTime('');
    setEndTime('');
    setError(null);
    setSuccess(null);
  }

  async function handleDelete(availability: Availability) {
    const formattedDate = new Date(availability.date).toLocaleDateString('pl-PL');
    if (!window.confirm(`Czy na pewno chcesz usunąć dyspozycję z dnia ${formattedDate}?`)) {
      return;
    }

    setDeletingId(availability.id);
    setError(null);
    setSuccess(null);

    try {
      const response = await fetch(`/api/availabilities/${encodeURIComponent(availability.id)}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      });
      if (!response.ok) {
        const body: { message?: string | string[] } = await response.json();
        const message = Array.isArray(body.message) ? body.message.join(', ') : body.message;
        throw new Error(message || `Nie udało się usunąć dyspozycji (HTTP ${response.status}).`);
      }

      setAvailabilities((current) => current.filter((item) => item.id !== availability.id));
      if (editingId === availability.id) {
        setEditingId(null);
        setDate(getTodayDate());
        setStartTime('');
        setEndTime('');
      }
      setSuccess('Usunięto dyspozycję.');
    } catch (deleteError) {
      console.error('Błąd usuwania dyspozycji:', deleteError);
      setError(deleteError instanceof Error ? deleteError.message : 'Nieznany błąd usuwania dyspozycji.');
    } finally {
      setDeletingId(null);
    }
  }

  if (role !== 'EMPLOYEE') {
    return <Navigate to="/" replace />;
  }

  return (
    <main className="mx-auto max-w-4xl space-y-6 px-4 py-8 md:px-8">
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <h1 className="text-2xl font-bold text-slate-900">Moja dyspozycja</h1>
        <p className="mt-2 text-slate-600">
          Podaj dni i godziny, w których możesz pracować. Kierownik zobaczy te informacje podczas planowania grafiku.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Data
            <input
              required
              type="date"
              min={getTodayDate()}
              value={date}
              onChange={(event) => setDate(event.target.value)}
              className="rounded-xl border border-slate-300 p-3"
            />
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Dostępny/a od
            <input
              required
              type="text"
              inputMode="numeric"
              autoComplete="off"
              maxLength={5}
              pattern="([01][0-9]|2[0-3]):[0-5][0-9]"
              placeholder="HH:MM"
              title="Wpisz godzinę w formacie 24-godzinnym, np. 14:30"
              value={startTime}
              onChange={(event) => setStartTime(event.target.value)}
              className="rounded-xl border border-slate-300 p-3"
            />
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Dostępny/a do
            <input
              required
              type="text"
              inputMode="numeric"
              autoComplete="off"
              maxLength={5}
              pattern="([01][0-9]|2[0-3]):[0-5][0-9]"
              placeholder="HH:MM"
              title="Wpisz godzinę w formacie 24-godzinnym, np. 14:30"
              value={endTime}
              onChange={(event) => setEndTime(event.target.value)}
              className="rounded-xl border border-slate-300 p-3"
            />
          </label>
          <button
            type="submit"
            disabled={submitting || deletingId !== null}
            className="self-end rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Zapisywanie…' : editingId ? 'Zapisz zmiany' : 'Zapisz dyspozycję'}
          </button>
          {editingId && (
            <button
              type="button"
              onClick={cancelEdit}
              disabled={submitting || deletingId !== null}
              className="self-end rounded-xl border border-slate-300 px-4 py-3 font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Anuluj edycję
            </button>
          )}
        </form>

        {error && <p role="alert" className="mt-4 text-sm text-red-700">{error}</p>}
        {success && <p role="status" className="mt-4 text-sm text-green-700">{success}</p>}
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <h2 className="mb-4 text-xl font-bold text-slate-900">Moje zgłoszone terminy</h2>
        {loading ? (
          <p className="text-slate-600">Ładowanie dyspozycji…</p>
        ) : availabilities.length === 0 ? (
          <p className="text-slate-600">Nie masz jeszcze zgłoszonych terminów.</p>
        ) : (
          <div className="space-y-3">
            {availabilities.map((availability) => (
              <article key={availability.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-teal-200 bg-teal-50 p-4">
                <div>
                  <p className="font-semibold text-teal-950">
                    {new Date(availability.date).toLocaleDateString('pl-PL')}
                  </p>
                  <p className="text-sm text-slate-700">{availability.startTime}–{availability.endTime}</p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleEdit(availability)}
                    disabled={submitting || deletingId !== null}
                    className="rounded-xl border border-teal-300 px-3 py-2 text-sm font-semibold text-teal-900 hover:bg-teal-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    Edytuj
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDelete(availability)}
                    disabled={submitting || deletingId !== null}
                    className="rounded-xl border border-red-300 px-3 py-2 text-sm font-semibold text-red-800 hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {deletingId === availability.id ? 'Usuwanie…' : 'Usuń'}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
