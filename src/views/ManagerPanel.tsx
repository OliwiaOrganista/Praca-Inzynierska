import { FormEvent, useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';

type ScheduleItem = {
  id: string;
  date: string;
  startTime: string;
  endTime: string;
  status: string;
  restaurant?: {
    name: string;
  } | null;
  user?: {
    firstName: string;
    lastName: string;
    email: string;
  };
};

type Employee = {
  id: string;
  firstName: string;
  lastName: string;
};

type Restaurant = {
  id: string;
  name: string;
};

type SwapRequest = {
  id: string;
  status: string;
  createdAt: string;
  requesterId: string;
  scheduleId: string;
  targetUserId: string;
};

type AvailabilityItem = {
  id: string;
  date: string;
  startTime: string;
  endTime: string;
  user?: {
    id: string;
    firstName: string;
    lastName: string;
    email: string;
  };
};

const weekdays = ['Poniedziałek', 'Wtorek', 'Środa', 'Czwartek', 'Piątek', 'Sobota', 'Niedziela'];

function getTodayDate() {
  const today = new Date();
  const month = String(today.getMonth() + 1).padStart(2, '0');
  const day = String(today.getDate()).padStart(2, '0');
  return `${today.getFullYear()}-${month}-${day}`;
}

export function ManagerPanel() {
  const { role } = useAuth();
  const [schedules, setSchedules] = useState<ScheduleItem[]>([]);
  const [swapRequests, setSwapRequests] = useState<SwapRequest[]>([]);
  const [availabilities, setAvailabilities] = useState<AvailabilityItem[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [employeeId, setEmployeeId] = useState('');
  const [restaurantId, setRestaurantId] = useState('');
  const [restaurantName, setRestaurantName] = useState('');
  const [date, setDate] = useState(getTodayDate);
  const [startTime, setStartTime] = useState('');
  const [endTime, setEndTime] = useState('');
  const [employeeFirstName, setEmployeeFirstName] = useState('');
  const [employeeLastName, setEmployeeLastName] = useState('');
  const [employeeEmail, setEmployeeEmail] = useState('');
  const [employeePassword, setEmployeePassword] = useState('');
  const [loadError, setLoadError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [employeeFormError, setEmployeeFormError] = useState<string | null>(null);
  const [restaurantFormError, setRestaurantFormError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [employeeSuccessMessage, setEmployeeSuccessMessage] = useState<string | null>(null);
  const [restaurantSuccessMessage, setRestaurantSuccessMessage] = useState<string | null>(null);
  const [availabilityPrefillMessage, setAvailabilityPrefillMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [creatingEmployee, setCreatingEmployee] = useState(false);
  const [creatingRestaurant, setCreatingRestaurant] = useState(false);
  const [deletingScheduleId, setDeletingScheduleId] = useState<string | null>(null);
  const [scheduleActionError, setScheduleActionError] = useState<string | null>(null);
  const [scheduleActionSuccess, setScheduleActionSuccess] = useState<string | null>(null);
  const availabilitiesByWeekday = new Map<number, AvailabilityItem[]>();

  for (const availability of availabilities) {
    const weekdayIndex = (new Date(`${availability.date.slice(0, 10)}T12:00:00`).getDay() + 6) % 7;
    const weekdayAvailabilities = availabilitiesByWeekday.get(weekdayIndex) ?? [];
    weekdayAvailabilities.push(availability);
    availabilitiesByWeekday.set(weekdayIndex, weekdayAvailabilities);
  }

  async function loadPanel() {
    const token = localStorage.getItem('token');

    try {
      const responses = await Promise.all([
        fetch('/api/schedules/all', { headers: { Authorization: `Bearer ${token}` } }),
        fetch('/api/shift-swaps', { headers: { Authorization: `Bearer ${token}` } }),
        fetch('/api/users/employees', { headers: { Authorization: `Bearer ${token}` } }),
        fetch('/api/restaurants', { headers: { Authorization: `Bearer ${token}` } }),
        fetch('/api/availabilities', { headers: { Authorization: `Bearer ${token}` } }),
      ]);
      const failedResponse = responses.find((response) => !response.ok);
      if (failedResponse) {
        throw new Error(`Nie udało się pobrać danych panelu (HTTP ${failedResponse.status}).`);
      }

      const [scheduleData, swapData, employeeData, restaurantData, availabilityData] = await Promise.all(
        responses.map((response) => response.json()),
      );
      if (!Array.isArray(scheduleData) || !Array.isArray(swapData) || !Array.isArray(employeeData) || !Array.isArray(restaurantData) || !Array.isArray(availabilityData)) {
        throw new Error('Serwer zwrócił dane panelu w nieprawidłowym formacie.');
      }
      setSchedules(scheduleData);
      setSwapRequests(swapData);
      setAvailabilities(availabilityData);
      setEmployees(employeeData);
      setRestaurants(restaurantData);
      setEmployeeId((currentId) => currentId || employeeData[0]?.id || '');
      setRestaurantId((currentId) => restaurantData.some((restaurant: Restaurant) => restaurant.id === currentId)
        ? currentId
        : restaurantData[0]?.id || '');
      setLoadError(null);
    } catch (error) {
      console.error('Błąd pobierania danych panelu kierownika:', error);
      setLoadError(error instanceof Error ? error.message : 'Nieznany błąd pobierania danych.');
    }
  }

  useEffect(() => {
    void loadPanel();
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    setSuccessMessage(null);
    setAvailabilityPrefillMessage(null);
    setSubmitting(true);

    try {
      const response = await fetch('/api/schedules', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({ userId: employeeId, restaurantId, date, startTime, endTime }),
      });
      if (!response.ok) {
        const body: { message?: string | string[] } = await response.json();
        const message = Array.isArray(body.message) ? body.message.join(', ') : body.message;
        throw new Error(message || `Nie udało się dodać zmiany (HTTP ${response.status}).`);
      }

      setSuccessMessage('Dodano zmianę do grafiku.');
      setStartTime('');
      setEndTime('');
      await loadPanel();
    } catch (error) {
      console.error('Błąd dodawania zmiany:', error);
      setFormError(error instanceof Error ? error.message : 'Nieznany błąd dodawania zmiany.');
    } finally {
      setSubmitting(false);
    }
  }

  function handleScheduleFromAvailability(availability: AvailabilityItem) {
    if (!availability.user?.id) {
      setFormError('Nie można znaleźć pracownika przypisanego do tej dyspozycji.');
      return;
    }

    setEmployeeId(availability.user.id);
    setDate(availability.date.slice(0, 10));
    setStartTime(availability.startTime);
    setEndTime(availability.endTime);
    setFormError(null);
    setSuccessMessage(null);
    setAvailabilityPrefillMessage('Uzupełniono dane z dyspozycji. Sprawdź restaurację i dodaj zmianę.');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  async function handlePublish(scheduleId: string) {
    try {
      const response = await fetch(`/api/schedules/${scheduleId}/publish`, {
        method: 'PATCH',
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      });
      if (!response.ok) {
        throw new Error(`Nie udało się opublikować zmiany (HTTP ${response.status}).`);
      }
      await loadPanel();
    } catch (error) {
      console.error('Błąd publikowania zmiany:', error);
      setLoadError(error instanceof Error ? error.message : 'Nieznany błąd publikowania zmiany.');
    }
  }

  async function handleDeleteSchedule(schedule: ScheduleItem) {
    const employeeName = schedule.user
      ? `${schedule.user.firstName} ${schedule.user.lastName}`
      : 'pracownika';
    const scheduleDate = new Date(schedule.date).toLocaleDateString('pl-PL');
    const scheduleType = schedule.status === 'PUBLISHED' ? 'opublikowaną' : 'roboczą';
    if (!window.confirm(`Czy na pewno chcesz usunąć ${scheduleType} zmianę ${employeeName} z dnia ${scheduleDate}?`)) {
      return;
    }

    setDeletingScheduleId(schedule.id);
    setScheduleActionError(null);
    setScheduleActionSuccess(null);
    try {
      const response = await fetch(`/api/schedules/${encodeURIComponent(schedule.id)}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      });
      if (!response.ok) {
        const body: { message?: string | string[] } = await response.json();
        const message = Array.isArray(body.message) ? body.message.join(', ') : body.message;
        throw new Error(message || `Nie udało się usunąć zmiany (HTTP ${response.status}).`);
      }

      setSchedules((current) => current.filter((item) => item.id !== schedule.id));
      setScheduleActionSuccess(schedule.status === 'PUBLISHED'
        ? 'Usunięto opublikowaną zmianę.'
        : 'Usunięto wersję roboczą zmiany.');
    } catch (error) {
      console.error('Błąd usuwania zmiany:', error);
      setScheduleActionError(error instanceof Error ? error.message : 'Nieznany błąd usuwania zmiany.');
    } finally {
      setDeletingScheduleId(null);
    }
  }

  async function handleCreateEmployee(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setEmployeeFormError(null);
    setEmployeeSuccessMessage(null);
    setCreatingEmployee(true);

    try {
      const response = await fetch('/api/users', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({
          firstName: employeeFirstName,
          lastName: employeeLastName,
          email: employeeEmail,
          password: employeePassword,
        }),
      });
      if (!response.ok) {
        const body: { message?: string | string[] } = await response.json();
        const message = Array.isArray(body.message) ? body.message.join(', ') : body.message;
        throw new Error(message || `Nie udało się dodać pracownika (HTTP ${response.status}).`);
      }

      setEmployeeFirstName('');
      setEmployeeLastName('');
      setEmployeeEmail('');
      setEmployeePassword('');
      setEmployeeSuccessMessage('Dodano pracownika. Podaj mu adres e-mail i ustawione hasło, aby mógł się zalogować.');
      await loadPanel();
    } catch (error) {
      console.error('Błąd dodawania pracownika:', error);
      setEmployeeFormError(error instanceof Error ? error.message : 'Nieznany błąd dodawania pracownika.');
    } finally {
      setCreatingEmployee(false);
    }
  }

  async function handleCreateRestaurant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRestaurantFormError(null);
    setRestaurantSuccessMessage(null);
    setCreatingRestaurant(true);

    try {
      const response = await fetch('/api/restaurants', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({ name: restaurantName }),
      });
      if (!response.ok) {
        const body: { message?: string | string[] } = await response.json();
        const message = Array.isArray(body.message) ? body.message.join(', ') : body.message;
        throw new Error(message || `Nie udało się dodać restauracji (HTTP ${response.status}).`);
      }

      const createdRestaurant: Restaurant = await response.json();
      setRestaurantName('');
      setRestaurantId(createdRestaurant.id);
      setRestaurantSuccessMessage(`Dodano restaurację: ${createdRestaurant.name}.`);
      await loadPanel();
    } catch (error) {
      console.error('Błąd dodawania restauracji:', error);
      setRestaurantFormError(error instanceof Error ? error.message : 'Nieznany błąd dodawania restauracji.');
    } finally {
      setCreatingRestaurant(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 md:px-8">
      <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <h2 className="text-2xl font-bold text-slate-900">Panel kierownika</h2>
        <p className="mt-2 text-slate-600">Zarządzaj grafikami i pracownikami we wszystkich restauracjach.</p>
      </div>

      {role === 'ADMIN' && (
        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
          <h3 className="mb-4 text-xl font-bold text-slate-900">Dodaj restaurację</h3>
          <form onSubmit={handleCreateRestaurant} className="flex flex-col gap-3 sm:flex-row">
            <label className="grid flex-1 gap-1 text-sm font-medium text-slate-700">
              Nazwa restauracji
              <input
                required
                maxLength={100}
                value={restaurantName}
                onChange={(event) => setRestaurantName(event.target.value)}
                className="rounded-xl border border-slate-300 p-3"
              />
            </label>
            <button
              type="submit"
              disabled={creatingRestaurant}
              className="self-end rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
            >
              {creatingRestaurant ? 'Dodawanie…' : 'Dodaj restaurację'}
            </button>
          </form>
          {restaurantFormError && <p role="alert" className="mt-3 text-sm text-red-700">{restaurantFormError}</p>}
          {restaurantSuccessMessage && <p role="status" className="mt-3 text-sm text-green-700">{restaurantSuccessMessage}</p>}
        </section>
      )}

      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <h3 className="mb-4 text-xl font-bold text-slate-900">Dodaj pracownika</h3>
        <form onSubmit={handleCreateEmployee} className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Imię
            <input required value={employeeFirstName} onChange={(event) => setEmployeeFirstName(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Nazwisko
            <input required value={employeeLastName} onChange={(event) => setEmployeeLastName(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            E-mail
            <input required type="email" value={employeeEmail} onChange={(event) => setEmployeeEmail(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Hasło (min. 8 znaków)
            <input required type="password" minLength={8} value={employeePassword} onChange={(event) => setEmployeePassword(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
          </label>
          <button
            type="submit"
            disabled={creatingEmployee}
            className="self-end rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            {creatingEmployee ? 'Dodawanie…' : 'Dodaj pracownika'}
          </button>
        </form>
        {employeeFormError && <p role="alert" className="mt-3 text-sm text-red-700">{employeeFormError}</p>}
        {employeeSuccessMessage && <p role="status" className="mt-3 text-sm text-green-700">{employeeSuccessMessage}</p>}
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <h3 className="mb-4 text-xl font-bold text-slate-900">Dodaj zmianę do grafiku</h3>
        <form onSubmit={handleSubmit} className="grid gap-4 md:grid-cols-2 lg:grid-cols-6">
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Pracownik
            <select
              required
              value={employeeId}
              onChange={(event) => setEmployeeId(event.target.value)}
              className="rounded-xl border border-slate-300 p-3"
            >
              <option value="" disabled>Wybierz pracownika</option>
              {employees.map((employee) => (
                <option key={employee.id} value={employee.id}>
                  {employee.firstName} {employee.lastName}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Restauracja
            <select
              required
              value={restaurantId}
              onChange={(event) => setRestaurantId(event.target.value)}
              className="rounded-xl border border-slate-300 p-3"
            >
              <option value="" disabled>Wybierz restaurację</option>
              {restaurants.map((restaurant) => (
                <option key={restaurant.id} value={restaurant.id}>{restaurant.name}</option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Data
            <input required type="date" value={date} onChange={(event) => setDate(event.target.value)} className="rounded-xl border border-slate-300 p-3" />
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Od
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
            Do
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
            disabled={submitting || employees.length === 0 || restaurants.length === 0}
            className="self-end rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Dodawanie…' : 'Dodaj zmianę'}
          </button>
        </form>
        {formError && <p role="alert" className="mt-3 text-sm text-red-700">{formError}</p>}
        {successMessage && <p role="status" className="mt-3 text-sm text-green-700">{successMessage}</p>}
        {availabilityPrefillMessage && <p role="status" className="mt-3 text-sm text-teal-800">{availabilityPrefillMessage}</p>}
        {(employees.length === 0 || restaurants.length === 0) && !loadError && (
          <p className="mt-3 text-sm text-slate-600">
            {employees.length === 0 ? 'Dodaj pracownika, zanim utworzysz grafik.' : 'Dodaj restaurację, zanim utworzysz grafik.'}
          </p>
        )}
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
          <h3 className="mb-4 text-xl font-bold text-slate-900">Grafiki zespołu</h3>
          {loadError && <p role="alert" className="mb-3 text-sm text-red-700">{loadError}</p>}
          {scheduleActionError && <p role="alert" className="mb-3 text-sm text-red-700">{scheduleActionError}</p>}
          {scheduleActionSuccess && <p role="status" className="mb-3 text-sm text-green-700">{scheduleActionSuccess}</p>}
          <div className="space-y-3">
            {schedules.map((item) => (
              <article key={item.id} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <p className="font-semibold text-slate-900">{item.user ? `${item.user.firstName} ${item.user.lastName}` : 'Brak danych pracownika'}</p>
                    <p className="text-sm text-slate-500">{new Date(item.date).toLocaleDateString()} · {item.startTime} - {item.endTime}</p>
                    <p className="text-sm font-medium text-teal-800">{item.restaurant?.name || 'Nieprzypisana restauracja'}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    {item.status === 'PUBLISHED' && (
                      <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-slate-700">{item.status}</span>
                    )}
                    {item.status === 'DRAFT' && (
                      <button
                        type="button"
                        onClick={() => void handlePublish(item.id)}
                        disabled={deletingScheduleId !== null}
                        className="rounded-full bg-teal-700 px-3 py-1 text-xs font-semibold text-white"
                      >
                        Opublikuj
                      </button>
                    )}
                    {(item.status === 'PUBLISHED' || item.status === 'DRAFT') && (
                      <button
                        type="button"
                        onClick={() => void handleDeleteSchedule(item)}
                        disabled={deletingScheduleId !== null}
                        className="rounded-full border border-red-300 px-3 py-1 text-xs font-semibold text-red-800 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {deletingScheduleId === item.id ? 'Usuwanie…' : 'Usuń'}
                      </button>
                    )}
                  </div>
                </div>
              </article>
            ))}
            {!loadError && schedules.length === 0 && <p className="text-sm text-slate-600">Nie ma jeszcze zmian w grafiku.</p>}
          </div>
        </section>

        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
          <h3 className="mb-4 text-xl font-bold text-slate-900">Wnioski o zamianę zmian</h3>
          <div className="space-y-3">
            {swapRequests.map((request) => (
              <article key={request.id} className="rounded-2xl border border-slate-200 p-4">
                <p className="font-semibold text-slate-900">Wniosek {request.id.slice(0, 8)}</p>
                <p className="text-sm text-slate-500">Status: {request.status}</p>
              </article>
            ))}
          </div>
        </section>
      </div>

      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <h3 className="mb-4 text-xl font-bold text-slate-900">Dyspozycje pracowników</h3>
        {availabilities.length === 0 ? (
          <p className="text-sm text-slate-600">Nie ma jeszcze zgłoszonych dyspozycji.</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {weekdays.map((weekday, weekdayIndex) => {
              const weekdayAvailabilities = availabilitiesByWeekday.get(weekdayIndex) ?? [];
              return (
                <div key={weekday} className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <h4 className="mb-3 font-bold text-slate-900">
                    {weekday}
                    <span className="ml-2 text-sm font-medium text-slate-500">({weekdayAvailabilities.length})</span>
                  </h4>
                  {weekdayAvailabilities.length === 0 ? (
                    <p className="text-sm text-slate-500">Brak zgłoszeń.</p>
                  ) : (
                    <div className="space-y-2">
                      {weekdayAvailabilities.map((availability) => (
                        <article key={availability.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-red-200 bg-red-50 p-3">
                          <div>
                            <p className="font-semibold text-slate-900">
                              {availability.user
                                ? `${availability.user.firstName} ${availability.user.lastName}`
                                : 'Nieznany pracownik'}
                            </p>
                            <p className="text-sm text-slate-600">
                              {new Date(availability.date).toLocaleDateString('pl-PL')} · {availability.startTime}–{availability.endTime}
                            </p>
                          </div>
                          <button
                            type="button"
                            onClick={() => handleScheduleFromAvailability(availability)}
                            disabled={!availability.user?.id || submitting}
                            className="rounded-xl border border-teal-300 px-3 py-2 text-sm font-semibold text-teal-900 hover:bg-teal-50 disabled:cursor-not-allowed disabled:opacity-50"
                          >
                            Zaplanuj zmianę
                          </button>
                        </article>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
