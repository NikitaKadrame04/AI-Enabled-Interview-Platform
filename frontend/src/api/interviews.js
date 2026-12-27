import client from "./client";

// The saved profile gives the setup form its starting values.
export async function getProfileDefaults() {
  const response = await client.get("/profile/me");
  return response.data;
}

export async function createInterview(settings) {
  // Preparing questions can take a while when the AI model is slow, so allow up to two minutes.
  const response = await client.post("/interviews", settings, { timeout: 120000 });
  return response.data;
}

export async function listInterviews() {
  const response = await client.get("/interviews");
  return response.data;
}

export async function getInterview(id) {
  const response = await client.get(`/interviews/${id}`);
  return response.data;
}