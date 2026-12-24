import { Link } from 'react-router-dom'
import BackendStatus from '../components/BackendStatus'
import useAuth from '../context/useAuth'

export default function Home() {
  const { user } = useAuth()
  const buttonStyle = 'rounded-lg px-4 py-2 text-sm font-medium'

  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <h1 className="text-4xl font-bold text-indigo-600">AI Interview Platform</h1>
      <p className="mt-4 text-lg text-slate-600">
        Practice interviews with an AI interviewer. Answer on video and get explainable
        feedback on your content, speech and confidence.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        {user ? (
          <Link to="/dashboard" className={`${buttonStyle} bg-indigo-600 text-white hover:bg-indigo-700`}>
            Go to dashboard
          </Link>
        ) : (
          <>
            <Link to="/register" className={`${buttonStyle} bg-indigo-600 text-white hover:bg-indigo-700`}>
              Create account
            </Link>
            <Link to="/login" className={`${buttonStyle} border border-slate-300 bg-white text-slate-700 hover:bg-slate-50`}>
              Log in
            </Link>
          </>
        )}
      </div>
      <div className="mt-8">
        <BackendStatus />
      </div>
    </main>
  )
}