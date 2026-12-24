import { Navigate, Outlet, useLocation } from 'react-router-dom'
import useAuth from '../context/useAuth'
import { Spinner } from './ui'

export default function ProtectedRoute() {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner />
      </div>
    )
  }
  if (!user) {
    // Remember where the user wanted to go, so login can send them back there.
    return <Navigate to="/login" replace state={{ from: location }} />
  }
  return <Outlet />
}