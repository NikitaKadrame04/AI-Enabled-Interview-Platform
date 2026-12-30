import { useState } from "react";
import { Link } from "react-router-dom";

import { getInterview } from "../api/interviews";
import { describeError, formatDate } from "../lib/format";
import { INTERVIEW_TYPE_OPTIONS, SOURCE_LABELS, labelFor } from "../lib/interviewOptions";

export default function InterviewList({ interviews }) {
  const [openId, setOpenId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState(null);

  async function toggle(id) {
    if (openId === id) {
      setOpenId(null);
      return;
    }
    setOpenId(id);
    setDetail(null);
    setError(null);
    try {
      setDetail(await getInterview(id));
    } catch (err) {
      setOpenId(null);
      setError(describeError(err));
    }
  }

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Your prepared interviews</h2>
      <p className="mt-1 text-sm text-gray-600">
        Each interview keeps its own questions. Showing the questions now will spoil the surprise, so
        use it only to check that they make sense.
      </p>

      {error && (
        <p role="alert" className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {interviews.length === 0 ? (
        <p className="mt-4 text-sm text-gray-500">No interviews prepared yet.</p>
      ) : (
        <ul className="mt-4 divide-y divide-gray-100">
          {interviews.map((item) => (
            <li key={item.id} className="py-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium text-gray-900">
                    {labelFor(INTERVIEW_TYPE_OPTIONS, item.interview_type)} interview
                    {item.target_role ? ` for ${item.target_role}` : ""}
                  </p>
                  <p className="text-sm text-gray-500">
                    {item.num_questions} questions · {item.difficulty} · {item.seconds_per_answer} s per answer ·{" "}
                    {SOURCE_LABELS[item.question_source]} · {formatDate(item.created_at)}
                  </p>
                </div>
                <div className="flex gap-4 text-sm">
                  <Link to={`/interview/${item.id}`} className="font-medium text-green-700 hover:underline">
                    Start interview
                  </Link>
                  <button
                    type="button"
                    onClick={() => toggle(item.id)}
                    className="font-medium text-indigo-600 hover:underline"
                  >
                    {openId === item.id ? "Hide questions" : "Show questions"}
                  </button>
                </div>
              </div>
              {openId === item.id && (
                <div className="mt-3">
                  {detail ? (
                    <ol className="space-y-3">
                      {detail.questions.map((question) => (
                        <li key={question.position} className="text-sm text-gray-800">
                          <span className="mr-2 font-semibold">{question.position}.</span>
                          {question.text}
                          <span className="ml-2 rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-600">
                            {question.question_type} · {question.difficulty}
                            {question.skill ? ` · ${question.skill}` : ""}
                          </span>
                        </li>
                      ))}
                    </ol>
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