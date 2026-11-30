import { useEffect, useState } from 'react';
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
  restaurantId?: string | null;
  user?: {
    firstName: string;
    lastName: string;
  };
};

type AvailabilityItem = {
  id: string;
  date: string;
  startTime: string;
  endTime: string;
  user?: {
    firstName: string;
    lastName: string;
  };
};

type Restaurant = {
  id: string;
  name: string;
};

const weekDays = ['Pon', 'Wt', 'Śr', 'Czw', 'Pt', 'Sob', 'Niedz'];

function getDateKey(date: Date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function getEasterSunday(year: number) {
  const a = year % 19;
  const b = Math.floor(year / 100);
  const c = year % 100;
  const d = Math.floor(b / 4);
  const e = b % 4;
  const f = Math.floor((b + 8) / 25);
  const g = Math.floor((b - f + 1) / 3);
  const h = (19 * a + b - d - g + 15) % 30;
  const i = Math.floor(c / 4);
  const k = c % 4;
  const l = (32 + 2 * e + 2 * i - h - k) % 7;
  const m = Math.floor((a + 11 * h + 22 * l) / 451);
  const month = Math.floor((h + l - 7 * m + 114) / 31);
  const day = ((h + l - 7 * m + 114) % 31) + 1;
  return new Date(year, month - 1, day);
}

function getPolishPublicHolidays(year: number) {
  const holidays = new Map<string, string>();
  const addHoliday = (date: Date, name: string) => holidays.set(getDateKey(date), name);
  const easterSunday = getEasterSunday(year);
  const addDaysToEaster = (days: number) => (
    new Date(year, easterSunday.getMonth(), easterSunday.getDate() + days)
  );

  const holidayDates: Array<[Date, string]> = [
    [new Date(year, 0, 1), 'Nowy Rok'],
    [new Date(year, 0, 6), 'Święto Trzech Króli'],
    [easterSunday, 'Wielkanoc'],
    [addDaysToEaster(1), 'Poniedziałek Wielkanocny'],
    [new Date(year, 4, 1), 'Święto Pracy'],
    [new Date(year, 4, 3), 'Święto Konstytucji 3 Maja'],
    [addDaysToEaster(49), 'Zielone Świątki'],
    [addDaysToEaster(60), 'Boże Ciało'],
    [new Date(year, 7, 15), 'Wniebowzięcie NMP'],
    [new Date(year, 10, 1), 'Wszystkich Świętych'],
    [new Date(year, 10, 11), 'Narodowe Święto Niepodległości'],
    [new Date(year, 11, 24), 'Wigilia Bożego Narodzenia'],
    [new Date(year, 11, 25), 'Boże Narodzenie'],
    [new Date(year, 11, 26), 'Drugi dzień Bożego Narodzenia'],
  ];
  holidayDates.forEach(([date, name]) => addHoliday(date, name));

  return holidays;
}

export function ScheduleCalendar() {
  const { role } = useAuth();
  const [schedules, setSchedules] = useState<ScheduleItem[]>([]);
  const [availabilities, setAvailabilities] = useState<AvailabilityItem[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [selectedRestaurantId, setSelectedRestaurantId] = useState('all');
  const [month, setMonth] = useState(() => {
    const today = new Date();
    return new Date(today.getFullYear(), today.getMonth(), 1);
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadSchedules() {
      setLoading(true);
      setError(null);
      try {
        const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` };
        const isEmployee = role === 'EMPLOYEE';
        const scheduleResponse = await fetch(isEmployee ? '/api/schedules' : '/api/schedules/all', { headers });
        if (!scheduleResponse.ok) {
          throw new Error(`Nie udało się pobrać grafiku (HTTP ${scheduleResponse.status}).`);
        }

        const scheduleData: unknown = await scheduleResponse.json();
        if (!Array.isArray(scheduleData)) {
          throw new Error('Serwer zwrócił dane kalendarza w nieprawidłowym formacie.');
        }
        setSchedules(scheduleData);

        const availabilityResponse = await fetch('/api/availabilities', { headers });
        if (!availabilityResponse.ok) {
          throw new Error(`Nie udało się pobrać dyspozycji (HTTP ${availabilityResponse.status}).`);
        }
        const availabilityData: unknown = await availabilityResponse.json();
        if (!Array.isArray(availabilityData)) {
          throw new Error('Serwer zwrócił dyspozycje w nieprawidłowym formacie.');
        }
        setAvailabilities(availabilityData);

        if (isEmployee) {
          setRestaurants([]);
          return;
        }

        const restaurantResponse = await fetch('/api/restaurants', { headers });
        if (!restaurantResponse.ok) {
          throw new Error(`Nie udało się pobrać listy restauracji (HTTP ${restaurantResponse.status}).`);
        }
        const restaurantData: unknown = await restaurantResponse.json();
        if (!Array.isArray(restaurantData)) {
          throw new Error('Serwer zwrócił listę restauracji w nieprawidłowym formacie.');
        }
        setRestaurants(restaurantData);
      } catch (loadError) {
        console.error('Błąd pobierania grafiku do kalendarza:', loadError);
        setError(loadError instanceof Error ? loadError.message : 'Nieznany błąd pobierania grafiku.');
      } finally {
        setLoading(false);
      }
    }

    void loadSchedules();
  }, [role]);

  const daysInMonth = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const leadingDays = (new Date(month.getFullYear(), month.getMonth(), 1).getDay() + 6) % 7;
  const cellCount = Math.ceil((leadingDays + daysInMonth) / 7) * 7;
  const calendarDays = Array.from({ length: cellCount }, (_, index) => {
    const day = index - leadingDays + 1;
    return day > 0 && day <= daysInMonth
      ? new Date(month.getFullYear(), month.getMonth(), day)
      : null;
  });
  const filteredSchedules = role === 'EMPLOYEE' || selectedRestaurantId === 'all'
    ? schedules
    : schedules.filter((schedule) => schedule.restaurantId === selectedRestaurantId);
  const schedulesByDate = new Map<string, ScheduleItem[]>();
  for (const schedule of filteredSchedules) {
    const dateKey = schedule.date.slice(0, 10);
    const daySchedules = schedulesByDate.get(dateKey) ?? [];
    daySchedules.push(schedule);
    schedulesByDate.set(dateKey, daySchedules);
  }
  const availabilitiesByDate = new Map<string, AvailabilityItem[]>();
  for (const availability of availabilities) {
    const dateKey = availability.date.slice(0, 10);
    const dayAvailabilities = availabilitiesByDate.get(dateKey) ?? [];
    dayAvailabilities.push(availability);
    availabilitiesByDate.set(dateKey, dayAvailabilities);
  }
  const todayKey = getDateKey(new Date());
  const polishPublicHolidays = getPolishPublicHolidays(month.getFullYear());
  const monthTitle = new Intl.DateTimeFormat('pl-PL', { month: 'long', year: 'numeric' }).format(month);

  function changeMonth(offset: number) {
    setMonth((currentMonth) => new Date(currentMonth.getFullYear(), currentMonth.getMonth() + offset, 1));
  }

  function showCurrentMonth() {
    const today = new Date();
    setMonth(new Date(today.getFullYear(), today.getMonth(), 1));
  }

  return (
    <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 md:px-8">
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              {role === 'EMPLOYEE' ? 'Mój kalendarz pracy' : 'Kalendarz zespołu'}
            </h1>
            <p className="mt-1 text-slate-600">
              {role === 'EMPLOYEE'
                ? 'Sprawdź swoje zmiany i zgłoszone dyspozycje.'
                : 'Sprawdź zmiany i dyspozycje pracowników każdego dnia.'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {role !== 'EMPLOYEE' && (
              <>
                <label className="sr-only" htmlFor="restaurant-filter">Filtruj restaurację</label>
                <select
                  id="restaurant-filter"
                  value={selectedRestaurantId}
                  onChange={(event) => setSelectedRestaurantId(event.target.value)}
                  className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700"
                >
                  <option value="all">Wszystkie restauracje</option>
                  {restaurants.map((restaurant) => (
                    <option key={restaurant.id} value={restaurant.id}>{restaurant.name}</option>
                  ))}
                </select>
              </>
            )}
            <button
              type="button"
              onClick={() => changeMonth(-1)}
              aria-label="Poprzedni miesiąc"
              className="rounded-xl border border-slate-300 px-3 py-2 font-semibold text-slate-700"
            >
              ←
            </button>
            <h2 className="min-w-40 text-center text-lg font-bold capitalize text-slate-900">{monthTitle}</h2>
            <button
              type="button"
              onClick={() => changeMonth(1)}
              aria-label="Następny miesiąc"
              className="rounded-xl border border-slate-300 px-3 py-2 font-semibold text-slate-700"
            >
              →
            </button>
            <button
              type="button"
              onClick={showCurrentMonth}
              className="rounded-xl bg-slate-900 px-3 py-2 text-sm font-semibold text-white"
            >
              Dzisiaj
            </button>
          </div>
        </div>

        {error && <p role="alert" className="mt-4 text-sm text-red-700">{error}</p>}
        {loading ? (
          <p className="mt-6 text-slate-600">Ładowanie grafiku…</p>
        ) : !error ? (
          <div className="mt-6 overflow-x-auto">
            <div className="min-w-[850px]">
              <div className="grid grid-cols-7 border-b border-slate-200 text-center text-sm font-semibold text-slate-600">
                {weekDays.map((day) => <div key={day} className="px-2 py-3">{day}</div>)}
              </div>
              <div className="grid grid-cols-7 border-l border-slate-200">
                {calendarDays.map((day, index) => {
                  if (!day) {
                    return <div key={`empty-${index}`} className="min-h-32 border-b border-r border-slate-200 bg-slate-50/60" />;
                  }

                  const dateKey = getDateKey(day);
                  const daySchedules = schedulesByDate.get(dateKey) ?? [];
                  const dayAvailabilities = availabilitiesByDate.get(dateKey) ?? [];
                  const holidayName = polishPublicHolidays.get(dateKey);
                  const isWeekend = day.getDay() === 0 || day.getDay() === 6;
                  return (
                    <div
                      key={dateKey}
                      title={holidayName || (isWeekend ? 'Weekend' : undefined)}
                      className={`min-h-32 border-b border-r border-slate-200 p-2 ${
                        holidayName
                          ? 'bg-white ring-2 ring-inset ring-red-500'
                          : isWeekend
                            ? 'bg-slate-50 ring-1 ring-inset ring-slate-400'
                            : 'bg-white'
                      } ${dateKey === todayKey ? 'bg-teal-50/70' : ''}`}
                    >
                      <p className={`mb-2 text-sm font-bold ${dateKey === todayKey ? 'text-teal-800' : 'text-slate-700'}`}>
                        {day.getDate()}
                        {dateKey === todayKey && <span className="ml-1 text-xs font-medium">Dziś</span>}
                        {holidayName && <span className="ml-1 text-[10px] font-semibold text-red-700">Święto</span>}
                      </p>
                      <div className="space-y-1.5">
                        {daySchedules.map((schedule) => (
                          <article key={schedule.id} className="rounded-lg border border-teal-200 bg-teal-50 p-1.5 text-xs">
                            <p className="font-semibold text-teal-950">
                              {role === 'EMPLOYEE'
                                ? 'Moja zmiana'
                                : schedule.user
                                  ? `${schedule.user.firstName} ${schedule.user.lastName}`
                                  : 'Nieznany pracownik'}
                            </p>
                            <p className="text-teal-800">{schedule.restaurant?.name || 'Nieprzypisana restauracja'}</p>
                            <p className="text-slate-700">{schedule.startTime}–{schedule.endTime}</p>
                            {schedule.status === 'DRAFT' && <p className="font-medium text-amber-700">Wersja robocza</p>}
                          </article>
                        ))}
                        {dayAvailabilities.map((availability) => (
                          <article key={availability.id} className="rounded-lg border border-red-300 bg-red-50 p-1.5 text-xs">
                            <p className="font-semibold text-red-950">
                              {role === 'EMPLOYEE'
                                ? 'Moja dyspozycja'
                                : availability.user
                                  ? `${availability.user.firstName} ${availability.user.lastName}`
                                  : 'Dyspozycja'}
                            </p>
                            {role !== 'EMPLOYEE' && <p className="text-red-800">Dyspozycja</p>}
                            <p className="text-red-800">{availability.startTime}–{availability.endTime}</p>
                          </article>
                        ))}
                        {daySchedules.length === 0 && dayAvailabilities.length === 0 && (
                          <span className="text-xs text-slate-400">—</span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        ) : null}
      </section>
    </main>
  );
}
