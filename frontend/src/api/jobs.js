import client from "./client";

export async function createJob(title, text) {
  const response = await client.post("/jobs", { title, text });
  return response.data;
}

export async function listJobs() {
  const response = await client.get("/jobs");
  return response.data;
}

export async function getJob(id) {
  const response = await client.get(`/jobs/${id}`);
  return response.data;
}

export async function deleteJob(id) {
  await client.delete(`/jobs/${id}`);
}

export async function matchResumeToJob(jobId, resumeId) {
  const response = await client.get(`/jobs/${jobId}/match`, { params: { resume_id: resumeId } });
  return response.data;
}