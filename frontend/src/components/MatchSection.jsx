import { useState } from "react";

import { matchResumeToJob } from "../api/jobs";
import { describeError } from "../lib/format";
import SkillChips from "./SkillChips";

const SCORE_COLORS = {
  "Strong match": "bg-green-500",
  "Good match": "bg-lime-500",
  "Partial match": "bg-amber-500",
  "Low match": "bg-red-500",
};

export default function MatchSection({ resumes, jobs }) {
  const [chosenResume, setChosenResume] = useState("");
  const [chosenJob, setChosenJob] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // If nothing is chosen yet, or the chosen item was deleted, fall back to the newest one.
  const resumeId = resumes.some((r) => String(r.id) === chosenResume)
    ? chosenResume
    : resumes[0]
      ? String(resumes[0].id)
      : "";
  const jobId = jobs.some((j) => String(j.id) === chosenJob)
    ? chosenJob
    : jobs[0]
      ? String(jobs[0].id)
      : "";

  // Only show a result that belongs to the current selection.
  const visible =
    result && String(result.resume_id) === resumeId && String(result.job_id) === jobId ? result : null;

  async function handleCompare(event) {
    event.preventDefault();
    if (!resumeId || !jobId) return;
    setLoading(true);
    setError(null);
    try {
      setResult(await matchResumeToJob(jobId, resumeId));
    } catch (err) {
      setError(describeError(err));
    } finally {
      setLoading(false);
    }
  }

  const ready = resumes.length > 0 && jobs.length > 0;

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Resume and job match</h2>
      <p className="mt-1 text-sm text-gray-600">
        See how well a resume fits a job description, and which topics to prepare for the interview.
      </p>

      {!ready ? (
        <p className="mt-4 text-sm text-gray-500">Add at least one resume and one job description to compare them.</p>
      ) : (
        <form onSubmit={handleCompare} className="mt-4 flex flex-wrap items-end gap-3">
          <div>
            <label htmlFor="match-resume" className="block text-sm font-medium text-gray-700">
              Resume
            </label>
            <select
              id="match-resume"
              value={resumeId}
              onChange={(event) => setChosenResume(event.target.value)}
              className="mt-1 rounded-md border border-gray-300 px-3 py-2 text-sm"
            >
              {resumes.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.original_name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="match-job" className="block text-sm font-medium text-gray-700">
              Job description
            </label>
            <select
              id="match-job"
              value={jobId}
              onChange={(event) => setChosenJob(event.target.value)}
              className="mt-1 rounded-md border border-gray-300 px-3 py-2 text-sm"
            >
              {jobs.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Comparing..." : "Compare"}
          </button>
        </form>
      )}

      {error && (
        <p role="alert" className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {ready && visible && (
        <div className="mt-6 space-y-5">
          <div>
            <div className="flex items-baseline gap-3">
              <span className="text-4xl font-bold text-gray-900">{visible.match_score}%</span>
              <span className="text-lg font-medium text-gray-700">{visible.label}</span>
            </div>
            <div className="mt-2 h-3 w-full overflow-hidden rounded-full bg-gray-100">
              <div
                className={`h-full ${SCORE_COLORS[visible.label] || "bg-indigo-500"}`}
                style={{ width: `${visible.match_score}%` }}
              />
            </div>
            <p className="mt-2 text-sm text-gray-600">
              Score = 60% skills
              {visible.skill_coverage !== null && ` (${Math.round(visible.skill_coverage * 100)}% of the job's skills found)`}
              {" + "}40% text similarity ({Math.round(visible.semantic_similarity * 100)}%, method:{" "}
              {visible.similarity_method === "embeddings" ? "meaning-based" : "keyword-based"}).
            </p>
          </div>

          {visible.notes.length > 0 && (
            <ul className="space-y-1 rounded-md bg-amber-50 px-4 py-3 text-sm text-amber-800">
              {visible.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          )}

          <div>
            <h3 className="mb-2 text-sm font-semibold text-gray-900">Skills you have that the job asks for</h3>
            <SkillChips skills={visible.matched_skills} color="green" emptyText="No matching skills found." />
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-gray-900">Skills the job asks for that are not on your resume</h3>
            <SkillChips skills={visible.missing_skills} color="red" emptyText="Nothing missing. Your resume covers every skill listed." />
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-gray-900">Other skills on your resume</h3>
            <SkillChips skills={visible.extra_skills} color="gray" emptyText="None" />
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-gray-900">Topics to prepare</h3>
            <SkillChips skills={visible.suggested_topics} color="blue" emptyText="No gaps found. Prepare to talk about your own projects." />
          </div>
        </div>
      )}
    </section>
  );
}