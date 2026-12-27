import { useEffect, useState } from "react";

import { getProfileDefaults, listInterviews } from "../api/interviews";
import { listJobs } from "../api/jobs";
import { listResumes } from "../api/resumes";
import InterviewList from "../components/InterviewList";
import InterviewSetupForm from "../components/InterviewSetupForm";
import { describeError } from "../lib/format";

export default function InterviewSetup() {
  const [data, setData] = useState(null); // { defaults, resumes, jobs }
  const [interviews, setInterviews] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    let ignore = false;
    Promise.all([getProfileDefaults(), listResumes(), listJobs(), listInterviews()])
      .then(([profile, resumes, jobs, prepared]) => {
        if (ignore) return;
        setData({
          defaults: {
            interviewType: profile.preferred_interview_type || "mixed",
            role: profile.target_role || "",
            level: profile.experience_level || "fresher",
          },
          resumes,
          jobs,
        });
        setInterviews(prepared);
      })
      .catch((err) => {
        if (!ignore) setError(describeError(err));
      });
    return () => {
      ignore = true;
    };
  }, []);

  async function reloadInterviews() {
    try {
      setInterviews(await listInterviews());
    } catch (err) {
      setError(describeError(err));
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">New interview</h1>
        <p className="mt-1 text-gray-600">Choose how you want to practise. Your profile fills in the starting values.</p>
      </div>

      {error && (
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {!data && !error && <p className="text-gray-500">Loading...</p>}

      {data && (
        <>
          <InterviewSetupForm
            defaults={data.defaults}
            resumes={data.resumes}
            jobs={data.jobs}
            onCreated={reloadInterviews}
          />
          <InterviewList interviews={interviews} />
        </>
      )}
    </div>
  );
}