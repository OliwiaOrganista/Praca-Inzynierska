import { FormEvent, useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';

type SupportIssue = {
  id: string;
  subject: string;
  description: string;
  status: string;
  createdAt: string;
  user: {
    email: string;
    firstName: string;
    lastName: string;
  };
};

type ApiError = {
  message?: string | string[];
};

async function ensureResponseOk(response: Response, fallback: string) {
  if (response.ok) {
    return;
  }

  const body: ApiError = await response.json();
  const message = Array.isArray(body.message) ? body.message.join(', ') : body.message;
  throw new Error(message || `${fallback} (HTTP ${response.status}).`);
}

function getHeaders() {
  return {
    'Content-Type': 'application/json',
    Authorization: `Bearer ${localStorage.getItem('token')}`,
  };
}

export function SettingsPage() {
  const { role, darkMode, setDarkMode } = useAuth();
  const [notificationsMuted, setNotificationsMuted] = useState(false);
  const [issues, setIssues] = useState<SupportIssue[]>([]);
  const [loading, setLoading] = useState(true);
  const [savingNotifications, setSavingNotifications] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [sendingIssue, setSendingIssue] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [subject, setSubject] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    async function loadSettings() {
      try {
        const response = await fetch('/api/users/me/preferences', {
          headers: getHeaders(),
        });
        await ensureResponseOk(response, 'Nie udało się pobrać ustawień');
        const preferences: { notificationsMuted: boolean } = await response.json();
        setNotificationsMuted(preferences.notificationsMuted);

        if (role === 'ADMIN') {
          const issuesResponse = await fetch('/api/users/support-issues', {
            headers: getHeaders(),
          });
          await ensureResponseOk(issuesResponse, 'Nie udało się pobrać zgłoszeń');
          setIssues(await issuesResponse.json());
        }
      } catch (loadError) {
        console.error('Błąd pobierania ustawień konta:', loadError);
        setError(loadError instanceof Error ? loadError.message : 'Nie udało się pobrać ustawień konta.');
      } finally {
        setLoading(false);
      }
    }

    void loadSettings();
  }, [role]);

  async function handleNotificationsChange(enabled: boolean) {
    setSavingNotifications(true);
    setError(null);
    setMessage(null);

    try {
      const response = await fetch('/api/users/me/preferences', {
        method: 'PATCH',
        headers: getHeaders(),
        body: JSON.stringify({ notificationsMuted: enabled }),
      });
      await ensureResponseOk(response, 'Nie udało się zapisać ustawienia powiadomień');
      setNotificationsMuted(enabled);
      setMessage(enabled ? 'Powiadomienia zostały wyciszone.' : 'Powiadomienia zostały włączone.');
    } catch (saveError) {
      console.error('Błąd zapisywania ustawień powiadomień:', saveError);
      setError(saveError instanceof Error ? saveError.message : 'Nie udało się zapisać ustawienia.');
    } finally {
      setSavingNotifications(false);
    }
  }

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    if (newPassword !== confirmPassword) {
      setError('Nowe hasła nie są takie same.');
      return;
    }

    setSavingPassword(true);
    try {
      const response = await fetch('/api/users/me/password', {
        method: 'PATCH',
        headers: getHeaders(),
        body: JSON.stringify({ currentPassword, newPassword }),
      });
      await ensureResponseOk(response, 'Nie udało się zmienić hasła');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setMessage('Hasło zostało zmienione.');
    } catch (passwordError) {
      console.error('Błąd zmiany hasła:', passwordError);
      setError(passwordError instanceof Error ? passwordError.message : 'Nie udało się zmienić hasła.');
    } finally {
      setSavingPassword(false);
    }
  }

  async function handleIssueSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSendingIssue(true);
    setError(null);
    setMessage(null);

    try {
      const response = await fetch('/api/users/me/support-issues', {
        method: 'POST',
        headers: getHeaders(),
        body: JSON.stringify({ subject, description }),
      });
      await ensureResponseOk(response, 'Nie udało się wysłać zgłoszenia');
      setSubject('');
      setDescription('');
      setMessage('Zgłoszenie zostało zapisane. Administrator może je teraz sprawdzić.');
    } catch (issueError) {
      console.error('Błąd wysyłania zgłoszenia problemu:', issueError);
      setError(issueError instanceof Error ? issueError.message : 'Nie udało się wysłać zgłoszenia.');
    } finally {
      setSendingIssue(false);
    }
  }

  return (
    <main className="mx-auto grid max-w-5xl gap-6 px-4 py-8 md:px-8">
      <header className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <h1 className="text-2xl font-bold text-slate-900">Ustawienia i pomoc</h1>
        <p className="mt-2 text-slate-600">Ustawienia konta {role}.</p>
      </header>

      {error && <p role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-red-800">{error}</p>}
      {message && <p role="status" className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-emerald-800">{message}</p>}
      {loading && <p className="text-slate-600">Ładowanie ustawień…</p>}

      {!loading && (
        <>
          <section className="grid gap-4 rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
            <h2 className="text-xl font-bold text-slate-900">Preferencje</h2>
            <label className="flex items-center justify-between gap-4 text-sm font-medium text-slate-700">
              <span>
                <span className="block font-semibold">Tryb ciemny</span>
                <span className="font-normal text-slate-500">Zapisany osobno dla tego konta na tym urządzeniu.</span>
              </span>
              <input
                type="checkbox"
                checked={darkMode}
                onChange={(event) => setDarkMode(event.target.checked)}
                aria-label="Włącz tryb ciemny"
              />
            </label>
            <label className="flex items-center justify-between gap-4 text-sm font-medium text-slate-700">
              <span>
                <span className="block font-semibold">Wycisz powiadomienia</span>
                <span className="font-normal text-slate-500">Wyciszenie zapisuje się na koncie i pomija wysyłanie powiadomień.</span>
              </span>
              <input
                type="checkbox"
                checked={notificationsMuted}
                disabled={savingNotifications}
                onChange={(event) => void handleNotificationsChange(event.target.checked)}
                aria-label="Wycisz powiadomienia"
              />
            </label>
          </section>

          <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
            <h2 className="mb-4 text-xl font-bold text-slate-900">Zmień hasło</h2>
            <form onSubmit={handlePasswordSubmit} className="grid gap-4 sm:grid-cols-2">
              <label className="grid gap-1 text-sm font-medium text-slate-700 sm:col-span-2">
                Aktualne hasło
                <input required type="password" autoComplete="current-password" minLength={8} value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
              </label>
              <label className="grid gap-1 text-sm font-medium text-slate-700">
                Nowe hasło
                <input required type="password" autoComplete="new-password" minLength={8} value={newPassword} onChange={(event) => setNewPassword(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
              </label>
              <label className="grid gap-1 text-sm font-medium text-slate-700">
                Powtórz nowe hasło
                <input required type="password" autoComplete="new-password" minLength={8} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
              </label>
              <button disabled={savingPassword} className="rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white disabled:opacity-50 sm:col-span-2">
                {savingPassword ? 'Zapisywanie…' : 'Zmień hasło'}
              </button>
            </form>
          </section>

          <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
            <h2 className="mb-4 text-xl font-bold text-slate-900">Zgłoś problem</h2>
            <form onSubmit={handleIssueSubmit} className="grid gap-4">
              <label className="grid gap-1 text-sm font-medium text-slate-700">
                Temat
                <input required minLength={3} maxLength={120} value={subject} onChange={(event) => setSubject(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
              </label>
              <label className="grid gap-1 text-sm font-medium text-slate-700">
                Opis problemu
                <textarea required minLength={10} maxLength={3000} rows={5} value={description} onChange={(event) => setDescription(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
              </label>
              <button disabled={sendingIssue} className="rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white disabled:opacity-50">
                {sendingIssue ? 'Wysyłanie…' : 'Wyślij zgłoszenie'}
              </button>
            </form>
          </section>

          <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
            <h2 className="mb-4 text-xl font-bold text-slate-900">Pomoc</h2>
            <div className="grid gap-3 text-slate-700">
              <details className="rounded-xl border border-slate-200 p-4">
                <summary className="cursor-pointer font-semibold">Gdzie znajdę swój grafik?</summary>
                <p className="mt-2 text-sm text-slate-600">Otwórz zakładkę „Kalendarz” w górnym menu. Zobaczysz tam opublikowane zmiany.</p>
              </details>
              <details className="rounded-xl border border-slate-200 p-4">
                <summary className="cursor-pointer font-semibold">Jak zgłosić dostępność do pracy?</summary>
                <p className="mt-2 text-sm text-slate-600">Wybierz „Dyspozycja” w menu, podaj dzień oraz godziny i zapisz termin.</p>
              </details>
              <details className="rounded-xl border border-slate-200 p-4">
                <summary className="cursor-pointer font-semibold">Jak skontaktować się w sprawie problemu?</summary>
                <p className="mt-2 text-sm text-slate-600">Użyj formularza „Zgłoś problem” powyżej. Zgłoszenie zostanie przekazane administratorowi.</p>
              </details>
            </div>
          </section>

          {role === 'ADMIN' && (
            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
              <h2 className="mb-4 text-xl font-bold text-slate-900">Zgłoszenia użytkowników</h2>
              {issues.length === 0 ? (
                <p className="text-slate-600">Brak zgłoszeń.</p>
              ) : (
                <div className="grid gap-3">
                  {issues.map((issue) => (
                    <article key={issue.id} className="rounded-2xl border border-slate-200 p-4">
                      <div className="flex flex-wrap justify-between gap-2">
                        <h3 className="font-semibold text-slate-900">{issue.subject}</h3>
                        <span className="text-sm text-slate-500">{new Date(issue.createdAt).toLocaleString()}</span>
                      </div>
                      <p className="mt-1 text-sm text-slate-500">
                        {issue.user.firstName} {issue.user.lastName} · {issue.user.email} · {issue.status}
                      </p>
                      <p className="mt-3 whitespace-pre-wrap text-slate-700">{issue.description}</p>
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}
        </>
      )}
    </main>
  );
}
