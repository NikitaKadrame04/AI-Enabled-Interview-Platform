import { useEffect, useState } from "react";

import { listJobs } from "../api/jobs";
import { listResumes } from "../api/resumes";
import JobSection from "../components/JobSection";
import MatchSection from "../components/MatchSection";
import ResumeSection from "../components/ResumeSection";
import { describeError } from "../lib/format";

export default function ResumeJobs() {
  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // First load when the page opens. "ignore" stops a late answer from updating a page that was left.
  useEffect(() => {
    let ignore = false;
    Promise.all([listResumes(), listJobs()])
      .then(([resumeList, jobList]) => {
        if (ignore) return;
        setResumes(resumeList);
        setJobs(jobList);
      })
      .catch((err) => {
        if (!ignore) setError(describeError(err));
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, []);

  // Called by the sections after they add or delete something.
  async function reload() {
    try {
      const [resumeList, jobList] = await Promise.all([listResumes(), listJobs()]);
      setResumes(resumeList);
      setJobs(jobList);
      setError(null);
    } catch (err) {
      setError(describeError(err));
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Resume and job description</h1>
        <p className="mt-1 text-gray-600">
          Your interview questions are built from these, so add the resume and the role you are preparing for.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-gray-500">Loading...</p>
      ) : (
        <>
          <ResumeSection resumes={resumes} onChanged={reload} />
          <JobSection jobs={jobs} onChanged={reload} />
          <MatchSection resumes={resumes} jobs={jobs} />
        </>
      )}
    </div>
  );
}