import { Link } from 'react-router-dom'
import useAuth from '../context/useAuth'

export default function Dashboard() {
  const { user } = useAuth()
  return (
    <div>
      <h1 className="text-2xl font-bold">Welcome, {user.full_name}</h1>
      <p className="mt-2 text-slate-600">
        Set your target role and experience level so your mock interviews match what you are preparing for.
      </p>
      <Link
        to="/profile"
        className="mt-6 inline-block rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
      >
        Complete your profile
      </Link>
    </div>
  )
}