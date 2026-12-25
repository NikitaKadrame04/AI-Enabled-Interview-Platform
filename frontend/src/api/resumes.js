import client from "./client";

export async function uploadResume(file) {
  const formData = new FormData();
  formData.append("file", file);
  // No Content-Type header here: the browser adds the correct multipart one, with its boundary.
  const response = await client.post("/resume/upload", formData);
  return response.data;
}

export async function listResumes() {
  const response = await client.get("/resume");
  return response.data;
}

export async function getResume(id) {
  const response = await client.get(`/resume/${id}`);
  return response.data;
}

export async function deleteResume(id) {
  await client.delete(`/resume/${id}`);
}