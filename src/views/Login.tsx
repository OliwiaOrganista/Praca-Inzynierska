import { FormEvent, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    const data = await response.json();
    login(data.accessToken, data.user.role, data.user.id);
    navigate('/');
  }

  return (
    <form onSubmit={handleSubmit} className="mx-auto mt-20 max-w-md rounded-3xl bg-white p-8 shadow-xl">
      <h1 className="mb-6 text-3xl font-bold text-slate-900">Logowanie</h1>
      <input className="mb-3 w-full rounded-xl border p-3" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
      <input className="mb-4 w-full rounded-xl border p-3" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Hasło" />
      <button className="w-full rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white">Wejdź do systemu</button>
    </form>
  );
}
