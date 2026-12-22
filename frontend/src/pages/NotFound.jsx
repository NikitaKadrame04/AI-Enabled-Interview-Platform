import { Link } from 'react-router-dom'
export default function NotFound() {
return (
<main className="mx-auto max-w-3xl px-6 py-16">
<h1 className="text-3xl font-bold">Page not found</h1>
<Link to="/" className="mt-6 inline-block text-indigo-600 underline">
        Go back home
</Link>
</main>
  )
}