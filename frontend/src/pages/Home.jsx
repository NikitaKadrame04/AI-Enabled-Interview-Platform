import BackendStatus from '../components/BackendStatus'
export default function Home() {
return (
<main className="mx-auto max-w-3xl px-6 py-16">
<h1 className="text-4xl font-bold text-indigo-600">AI Interview Platform</h1>
<p className="mt-4 text-lg text-slate-600">
        Practice interviews with an AI interviewer. Answer on video and get explainable
feedback on your content, speech and confidence.
</p>
<div className="mt-8">
<BackendStatus />
</div>
</main>
  )
}