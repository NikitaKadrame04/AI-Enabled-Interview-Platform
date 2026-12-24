import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Alert, Button, Input } from '../components/ui'
import useAuth from '../context/useAuth'
import { getErrorMessage } from '../lib/errors'
import { validateRegister } from '../lib/validation'

export default function Register() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [values, setValues] = useState({ fullName: '', email: '', password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/dashboard" replace />

  function handleChange(event) {
    setValues({ ...values, [event.target.name]: event.target.value })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setServerError('')
    const found = validateRegister(values)
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setSubmitting(true)
    try {
      await register({
        fullName: values.fullName.trim(),
        email: values.email.trim(),
        password: values.password,
      })
      navigate('/dashboard', { replace: true })
    } catch (error) {
      setServerError(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="mx-auto max-w-md px-6 py-12">
      <h1 className="text-2xl font-bold">Create your account</h1>
      <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
        {serverError && <Alert>{serverError}</Alert>}
        <Input label="Full name" name="fullName" value={values.fullName}
          onChange={handleChange} error={errors.fullName} autoComplete="name" />
        <Input label="Email" name="email" type="email" value={values.email}
          onChange={handleChange} error={errors.email} autoComplete="email" />
        <Input label="Password" name="password" type="password" value={values.password}
          onChange={handleChange} error={errors.password} autoComplete="new-password"
          hint="At least 8 characters, with a letter and a digit" />
        <Input label="Confirm password" name="confirm" type="password" value={values.confirm}
          onChange={handleChange} error={errors.confirm} autoComplete="new-password" />
        <Button type="submit" loading={submitting} className="w-full">
          Create account
        </Button>
      </form>
      <p className="mt-4 text-sm text-slate-600">
        Already have an account?{' '}
        <Link to="/login" className="text-indigo-600 underline">Log in</Link>
      </p>
    </main>
  )
}