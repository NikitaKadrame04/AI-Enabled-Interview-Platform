
import { useEffect, useState } from 'react'
import { getHealth } from '../api/health'

const LABELS = {
  checking: {
    text: 'Checking backend...',
    style: 'bg-slate-100 text-slate-600',
  },
  online: {
    text: 'Backend online',
    style: 'bg-green-100 text-green-700',
  },
  offline: {
    text: 'Backend offline',
    style: 'bg-red-100 text-red-700',
  },
}

export default function BackendStatus() {
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    let cancelled = false

    getHealth()
      .then((data) => {
        if (!cancelled) {
          setStatus(data.status === 'ok' ? 'online' : 'offline')
        }
      })
      .catch(() => {
        if (!cancelled) {
          setStatus('offline')
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  const { text, style } = LABELS[status]

  return (
    <span
      className={`inline-block rounded-full px-3 py-1 text-sm font-medium ${style}`}
    >
      {text}
    </span>
  )
}
