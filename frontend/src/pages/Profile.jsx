import { useEffect, useState } from 'react'
import { getProfile, updateProfile } from '../api/profile'
import { Alert, Button, Input, Select, Spinner } from '../components/ui'
import useAuth from '../context/useAuth'
import { EXPERIENCE_LEVELS, INTERVIEW_TYPES, ROLE_SUGGESTIONS } from '../lib/constants'
import { getErrorMessage } from '../lib/errors'
import { validateProfile } from '../lib/validation'

export default function Profile() {
  const { updateUser } = useAuth()
  const [status, setStatus] = useState('loading') // loading | ready | failed
  const [email, setEmail] = useState('')
  const [values, setValues] = useState({
    fullName: '',
    targetRole: '',
    experienceLevel: '',
    interviewType: '',
  })
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null) // { type: 'success' | 'error', text }
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let cancelled = false
    getProfile()
      .then((profile) => {
        if (cancelled) return
        setEmail(profile.email)
        setValues({
          fullName: profile.full_name,
          targetRole: profile.target_role ?? '',
          experienceLevel: profile.experience_level ?? '',
          interviewType: profile.preferred_interview_type ?? '',
        })
        setStatus('ready')
      })
      .catch((error) => {
        if (cancelled) return
        setMessage({ type: 'error', text: getErrorMessage(error) })
        setStatus('failed')
      })
    return () => {
      cancelled = true
    }
  }, [])

  function handleChange(event) {
    setValues({ ...values, [event.target.name]: event.target.value })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setMessage(null)
    const found = validateProfile(values)
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setSaving(true)
    try {
      const saved = await updateProfile({
        full_name: values.fullName,
        target_role: values.targetRole || null,
        experience_level: values.experienceLevel || null,
        preferred_interview_type: values.interviewType || null,
      })
      updateUser({ full_name: saved.full_name })
      setValues({ ...values, fullName: saved.full_name, targetRole: saved.target_role ?? '' })
      setMessage({ type: 'success', text: 'Profile saved.' })
    } catch (error) {
      setMessage({ type: 'error', text: getErrorMessage(error) })
    } finally {
      setSaving(false)
    }
  }

  if (status === 'loading') {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    )
  }
  if (status === 'failed') {
    return <Alert>{message?.text}</Alert>
  }

  return (
    <div className="max-w-lg">
      <h1 className="text-2xl font-bold">Your profile</h1>
      <p className="mt-1 text-sm text-slate-600">
        These choices pre-fill your interview setup. You can change them any time.
      </p>
      <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
        {message && <Alert variant={message.type}>{message.text}</Alert>}
        <Input label="Email" value={email} disabled readOnly hint="Your email cannot be changed" />
        <Input label="Full name" name="fullName" value={values.fullName}
          onChange={handleChange} error={errors.fullName} />
        <Input label="Target role" name="targetRole" value={values.targetRole}
          onChange={handleChange} error={errors.targetRole} list="role-suggestions"
          placeholder="For example: Data Analyst" />
        <datalist id="role-suggestions">
          {ROLE_SUGGESTIONS.map((role) => (
            <option key={role} value={role} />
          ))}
        </datalist>
        <Select label="Experience level" name="experienceLevel" options={EXPERIENCE_LEVELS}
          value={values.experienceLevel} onChange={handleChange} />
        <Select label="Preferred interview type" name="interviewType" options={INTERVIEW_TYPES}
          value={values.interviewType} onChange={handleChange} />
        <Button type="submit" loading={saving}>
          Save profile
        </Button>
      </form>
    </div>
  )
}