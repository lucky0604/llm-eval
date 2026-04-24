import { useState } from 'react'
import { auth } from '../api/client'

export default function LoginPage({ onLogin }: { onLogin: (u: any) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const res = await auth.login(email, password)
      localStorage.setItem('token', res.access_token)
      const user = await auth.me()
      onLogin(user)
    } catch (err: any) {
      setError(err.message || 'Login failed')
    }
  }

  return (
    <div className="flex h-screen items-center justify-center">
      <form onSubmit={handleSubmit} className="w-80 space-y-4">
        <h1 className="text-2xl font-bold text-center">IPSA-Eval</h1>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <input type="email" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)}
          className="w-full px-3 py-2 border rounded-md" required />
        <input type="password" placeholder="Password" value={password} onChange={e => setPassword(e.target.value)}
          className="w-full px-3 py-2 border rounded-md" required />
        <button type="submit" className="w-full py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90">Login</button>
      </form>
    </div>
  )
}
