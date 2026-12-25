import { useRef, useState } from "react";

import { deleteResume, getResume, uploadResume } from "../api/resumes";
import { describeError, formatDate } from "../lib/format";
import SkillChips from "./SkillChips";

const MAX_MB = 5;

export default function ResumeSection({ resumes, onChanged }) {
  const fileInput = useRef(null);
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null); // { type: "error" | "success", text }
  const [openId, setOpenId] = useState(null);
  const [detail, setDetail] = useState(null);

  function chooseFile(event) {
    const chosen = event.target.files[0] || null;
    setMessage(null);
    if (chosen && !/\.(pdf|docx)$/i.test(chosen.name)) {
      setFile(null);
      event.target.value = "";
      setMessage({ type: "error", text: "Please choose a PDF or DOCX file." });
      return;
    }
    if (chosen && chosen.size > MAX_MB * 1024 * 1024) {
      setFile(null);
      event.target.value = "";
      setMessage({ type: "error", text: `The file is larger than ${MAX_MB} MB.` });
      return;
    }
    setFile(chosen);
  }

  async function handleUpload(event) {
    event.preventDefault();
    if (!file) return;
    setUploading(true);
    setMessage(null);
    try {
      const saved = await uploadResume(file);
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      setMessage({ type: "success", text: `Uploaded. Found ${saved.skills.length} skills.` });
      await onChanged();
    } catch (error) {
      setMessage({ type: "error", text: describeError(error) });
    } finally {
      setUploading(false);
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
      setDetail(await getResume(id));
    } catch (error) {
      setOpenId(null);
      setMessage({ type: "error", text: describeError(error) });
    }
  }

  async function handleDelete(item) {
    if (!window.confirm(`Delete "${item.original_name}"?`)) return;
    try {
      await deleteResume(item.id);
      if (openId === item.id) setOpenId(null);
      setMessage(null);
      await onChanged();
    } catch (error) {
      setMessage({ type: "error", text: describeError(error) });
    }
  }

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Your resumes</h2>
      <p className="mt-1 text-sm text-gray-600">
        Upload a PDF or DOCX (up to {MAX_MB} MB). Scanned images of a resume cannot be read.
      </p>

      <form onSubmit={handleUpload} className="mt-4 flex flex-wrap items-center gap-3">
        <input
          ref={fileInput}
          type="file"
          accept=".pdf,.docx"
          onChange={chooseFile}
          aria-label="Resume file"
          className="text-sm text-gray-700 file:mr-3 file:rounded-md file:border-0 file:bg-gray-100 file:px-3 file:py-2 file:text-sm file:font-medium hover:file:bg-gray-200"
        />
        <button
          type="submit"
          disabled={!file || uploading}
          className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {uploading ? "Uploading..." : "Upload"}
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

      {resumes.length === 0 ? (
        <p className="mt-6 text-sm text-gray-500">No resumes yet.</p>
      ) : (
        <ul className="mt-6 divide-y divide-gray-100">
          {resumes.map((item) => (
            <li key={item.id} className="py-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium text-gray-900">{item.original_name}</p>
                  <p className="text-sm text-gray-500">
                    {item.skill_count} skills
                    {item.experience_years !== null && ` · ${item.experience_years} years of experience`}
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
                <div className="mt-3 space-y-2">
                  {detail ? (
                    <>
                      <SkillChips skills={detail.skills} color="blue" emptyText="No known skills were found." />
                      <p className="text-sm text-gray-500">
                        Sections found: {detail.sections.length > 0 ? detail.sections.join(", ") : "none"}
                      </p>
                    </>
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