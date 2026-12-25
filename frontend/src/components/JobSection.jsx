import { useState } from "react";

import { createJob, deleteJob, getJob } from "../api/jobs";
import { describeError, formatDate } from "../lib/format";
import SkillChips from "./SkillChips";

const MAX_CHARS = 10000;
const MIN_CHARS = 50;

export default function JobSection({ jobs, onChanged }) {
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);
  const [openId, setOpenId] = useState(null);
  const [detail, setDetail] = useState(null);

  const canSave = title.trim().length >= 2 && text.trim().length >= MIN_CHARS && !saving;

  async function handleSubmit(event) {
    event.preventDefault();
    if (!canSave) return;
    setSaving(true);
    setMessage(null);
    try {
      const saved = await createJob(title.trim(), text);
      setTitle("");
      setText("");
      setMessage({ type: "success", text: `Saved. Found ${saved.skills.length} skills in this job description.` });
      await onChanged();
    } catch (error) {
      setMessage({ type: "error", text: describeError(error) });
    } finally {
      setSaving(false);
    }
  }

  async function toggleDetails(id) {
    if (openId === id) {
      setOpenId(null);
      return;
    }
    setOpenId(id);
    setDetail(null);
    try {
      setDetail(await getJob(id));
    } catch (error) {
      setOpenId(null);
      setMessage({ type: "error", text: describeError(error) });
    }
  }

  async function handleDelete(item) {
    if (!window.confirm(`Delete "${item.title}"?`)) return;
    try {
      await deleteJob(item.id);
      if (openId === item.id) setOpenId(null);
      setMessage(null);
      await onChanged();
    } catch (error) {
      setMessage({ type: "error", text: describeError(error) });
    }
  }

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Job descriptions</h2>
      <p className="mt-1 text-sm text-gray-600">
        Paste the job description of a role you are preparing for (at least {MIN_CHARS} characters).
      </p>

      <form onSubmit={handleSubmit} className="mt-4 space-y-3">
        <div>
          <label htmlFor="job-title" className="block text-sm font-medium text-gray-700">
            Job title
          </label>
          <input
            id="job-title"
            type="text"
            value={title}
            maxLength={150}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="For example: Data Analyst"
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>
        <div>
          <label htmlFor="job-text" className="block text-sm font-medium text-gray-700">
            Job description
          </label>
          <textarea
            id="job-text"
            value={text}
            maxLength={MAX_CHARS}
            onChange={(event) => setText(event.target.value)}
            rows={8}
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
          <p className="mt-1 text-right text-xs text-gray-500">
            {text.length} / {MAX_CHARS}
          </p>
        </div>
        <button
          type="submit"
          disabled={!canSave}
          className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save job description"}
        </button>
      </form>

      {message && (
        <p
          role={message.type === "error" ? "alert" : "status"}
          className={`mt-3 rounded-md px-3 py-2 text-sm ${
            message.type === "error" ? "bg-red-50 text-red-700" : "bg-green-50 text-green-700"
          }`}
        >
          {message.text}
        </p>
      )}

      {jobs.length === 0 ? (
        <p className="mt-6 text-sm text-gray-500">No job descriptions yet.</p>
      ) : (
        <ul className="mt-6 divide-y divide-gray-100">
          {jobs.map((item) => (
            <li key={item.id} className="py-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium text-gray-900">{item.title}</p>
                  <p className="text-sm text-gray-500">
                    {item.skill_count} skills
                    {item.required_experience_years !== null &&
                      ` · ${item.required_experience_years} years of experience asked`}
                    {" · "}
                    {formatDate(item.created_at)}
                  </p>
                </div>
                <div className="flex gap-3 text-sm">
                  <button
                    type="button"
                    onClick={() => toggleDetails(item.id)}
                    className="font-medium text-indigo-600 hover:underline"
                  >
                    {openId === item.id ? "Hide skills" : "View skills"}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(item)}
                    className="font-medium text-red-600 hover:underline"
                  >
                    Delete
                  </button>
                </div>
              </div>
              {openId === item.id && (
                <div className="mt-3">
                  {detail ? (
                    <SkillChips skills={detail.skills} color="blue" emptyText="No known skills were found." />
                  ) : (
                    <p className="text-sm text-gray-500">Loading...</p>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}