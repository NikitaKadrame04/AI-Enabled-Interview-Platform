import { useState } from "react";

import { createInterview } from "../api/interviews";
import { describeError } from "../lib/format";
import {
  DIFFICULTY_OPTIONS,
  INTERVIEW_TYPE_OPTIONS,
  LEVEL_OPTIONS,
  SECONDS_OPTIONS,
} from "../lib/interviewOptions";

const SELECT_CLASS = "mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm";

function Field({ id, label, children }) {
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-gray-700">
        {label}
      </label>
      {children}
    </div>
  );
}

export default function InterviewSetupForm({ defaults, resumes, jobs, onCreated }) {
  const [interviewType, setInterviewType] = useState(defaults.interviewType);
  const [difficulty, setDifficulty] = useState("auto");
  const [count, setCount] = useState(5);
  const [seconds, setSeconds] = useState(120);
  const [resumeId, setResumeId] = useState("");
  const [jobId, setJobId] = useState("");
  const [role, setRole] = useState(defaults.role);
  const [level, setLevel] = useState(defaults.level);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!consent || busy) return;
    setBusy(true);
    setMessage(null);
    try {
      const created = await createInterview({
        interview_type: interviewType,
        difficulty,
        num_questions: Number(count),
        seconds_per_answer: Number(seconds),
        resume_id: resumeId ? Number(resumeId) : null,
        job_id: jobId ? Number(jobId) : null,
        target_role: role.trim() || null,
        experience_level: level,
        consent: true,
      });
      setConsent(false);
      setMessage({
        type: "success",
        text: `Your interview is ready: ${created.num_questions} questions (${
          created.question_source === "llm" ? "written by the AI model" : created.question_source === "bank" ? "from the built-in bank" : "AI-written and built-in"
        }).`,
      });
      await onCreated();
    } catch (error) {
      setMessage({ type: "error", text: describeError(error) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Set up a new interview</h2>
      <p className="mt-1 text-sm text-gray-600">
        You will answer each question out loud on video. Adding your resume and a job description makes the
        questions more specific to you.
      </p>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="setup-type" label="Interview type">
            <select id="setup-type" value={interviewType} onChange={(e) => setInterviewType(e.target.value)} className={SELECT_CLASS}>
              {INTERVIEW_TYPE_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </Field>
          <Field id="setup-difficulty" label="Difficulty">
            <select id="setup-difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className={SELECT_CLASS}>
              {DIFFICULTY_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </Field>
          <Field id="setup-count" label="Number of questions">
            <select id="setup-count" value={count} onChange={(e) => setCount(e.target.value)} className={SELECT_CLASS}>
              {[3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </Field>
          <Field id="setup-seconds" label="Time for each answer">
            <select id="setup-seconds" value={seconds} onChange={(e) => setSeconds(e.target.value)} className={SELECT_CLASS}>
              {SECONDS_OPTIONS.map((s) => (
                <option key={s} value={s}>{s >= 120 && s % 60 === 0 ? `${s / 60} minutes` : `${s} seconds`}</option>
              ))}
            </select>
          </Field>
          <Field id="setup-level" label="Your experience level">
            <select id="setup-level" value={level} onChange={(e) => setLevel(e.target.value)} className={SELECT_CLASS}>
              {LEVEL_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </Field>
          <Field id="setup-role" label="Target role (optional)">
            <input
              id="setup-role"
              type="text"
              value={role}
              maxLength={100}
              onChange={(e) => setRole(e.target.value)}
              placeholder="For example: Data Analyst"
              className={SELECT_CLASS}
            />
          </Field>
          <Field id="setup-resume" label="Resume (optional)">
            <select id="setup-resume" value={resumeId} onChange={(e) => setResumeId(e.target.value)} className={SELECT_CLASS}>
              <option value="">No resume</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>{r.original_name}</option>
              ))}
            </select>
          </Field>
          <Field id="setup-job" label="Job description (optional)">
            <select id="setup-job" value={jobId} onChange={(e) => setJobId(e.target.value)} className={SELECT_CLASS}>
              <option value="">No job description</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>{j.title}</option>
              ))}
            </select>
          </Field>
        </div>

        <div className="rounded-md border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <p className="font-semibold">Before you start: recording and data use</p>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>The interview uses your camera and microphone to record your video and audio, only while you answer.</li>
            <li>Your speech is turned into text, and your voice, speech and face (such as eye contact and expressions) are analysed to give you feedback.</li>
            <li>The recordings are deleted after the analysis. Only the transcript, scores and feedback are kept.</li>
            <li>To write your questions, text from your resume and job description is sent to an AI model provider. Email addresses, phone numbers and links are removed first.</li>
            <li>Scores are AI estimates for practice. They are not a hiring decision.</li>
          </ul>
          <label className="mt-3 flex items-start gap-2">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 h-4 w-4"
            />
            <span>I have read this notice and agree to it.</span>
          </label>
        </div>

        <button
          type="submit"
          disabled={!consent || busy}
          className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy ? "Preparing your questions..." : "Prepare my interview"}
        </button>
        {busy && <p className="text-sm text-gray-500">This can take up to a minute while the AI model writes your questions.</p>}
      </form>

      {message && (
        <p
          role={message.type === "error" ? "alert" : "status"}
          className={`mt-4 rounded-md px-3 py-2 text-sm ${
            message.type === "error" ? "bg-red-50 text-red-700" : "bg-green-50 text-green-700"
          }`}
        >
          {message.text}
        </p>
      )}
    </section>
  );
}