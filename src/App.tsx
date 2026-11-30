import { Link, Navigate, Route, Routes } from 'react-router-dom';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Dashboard } from './views/Dashboard';
import { EmployeeAvailability } from './views/EmployeeAvailability';
import { ScheduleCalendar } from './views/ScheduleCalendar';
import { Login } from './views/Login';
import { ManagerPanel } from './views/ManagerPanel';
import { SettingsPage } from './views/SettingsPage';

function Shell() {
  const { token, logout, role } = useAuth();

  return (
    <div>
      <header className="flex items-center justify-between border-b border-slate-200 bg-white/80 px-4 py-4 backdrop-blur md:px-8">
        <Link to="/" className="text-lg font-black tracking-tight text-slate-900">Grafik Pracy</Link>
        <div className="flex items-center gap-3">
          {role && <span className="rounded-full bg-slate-900 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-white">{role}</span>}
          {(role === 'ADMIN' || role === 'MANAGER') && <Link to="/manager" className="text-sm font-semibold text-slate-700">Panel zespołu</Link>}
          {token && <Link to="/calendar" className="text-sm font-semibold text-slate-700">Kalendarz</Link>}
          {role === 'EMPLOYEE' && <Link to="/availability" className="text-sm font-semibold text-slate-700">Dyspozycja</Link>}
          {token && <Link to="/settings" className="text-sm font-semibold text-slate-700">Ustawienia / Pomoc</Link>}
          {token ? <button onClick={logout} className="rounded-full border border-slate-300 px-4 py-2 text-sm font-semibold">Wyloguj</button> : <Link to="/login" className="rounded-full bg-slate-900 px-4 py-2 text-sm font-semibold text-white">Zaloguj</Link>}
        </div>
      </header>

      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={<ProtectedRoute><Dashboard /></ProtectedRoute>}
        />
        <Route
          path="/manager"
          element={
            <ProtectedRoute allowedRoles={['ADMIN', 'MANAGER']}>
              <ManagerPanel />
            </ProtectedRoute>
          }
        />
        <Route
          path="/calendar"
          element={
            <ProtectedRoute>
              <ScheduleCalendar />
            </ProtectedRoute>
          }
        />
        <Route
          path="/availability"
          element={
            <ProtectedRoute>
              <EmployeeAvailability />
            </ProtectedRoute>
          }
        />
        <Route
          path="/settings"
          element={
            <ProtectedRoute>
              <SettingsPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}
