const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail ?? "Something went wrong.");
  return body as T;
}

export type Resume = {
  id: string;
  file_name: string;
  file_type: string;
  extracted_text_length: number;
  extraction_status?: "pending" | "complete";
};
export type Job = {
  id: string;
  title: string;
  company: string;
  description: string;
};
export type Skill = {
  name: string;
  status: string;
  importance: string;
  evidence: string;
  score: number;
};
export type Analysis = {
  id: string;
  overall_score: number;
  skills_score: number;
  experience_score: number;
  keyword_score: number;
  education_score: number;
  strong_matches: Skill[];
  partial_matches: Skill[];
  missing_skills: Skill[];
  strengths: string[];
  roadmap: {
    skill: string;
    priority: string;
    estimated_time: string;
    reason: string;
    status: string;
  }[];
};
export type User = { id: string; email: string; name: string };
export type InterviewQuestion = {
  id: string;
  question: string;
  category: string;
  difficulty: "Easy" | "Medium" | "Hard";
  related_skill: string;
  why_this_question: string;
  expected_answer: string;
  key_points: string[];
  common_mistakes: string[];
};
export type InterviewEvaluation = {
  score: number;
  technical_accuracy: number;
  completeness: number;
  clarity: number;
  practical_reasoning: number;
  strengths: string[];
  weaknesses: string[];
  missing_points: string[];
  feedback: string;
  ideal_answer: string;
};
export type RoadmapItem = {
  id: string;
  analysis_id: string;
  skill: string;
  priority: string;
  estimated_time: string;
  reason: string;
  resources: string[];
  status: "Not started" | "In progress" | "Completed";
};
export type AnalysisHistoryItem = {
  id: string;
  resume_file_name: string;
  job_title: string;
  company: string;
  overall_score: number;
  created_at: string;
};

export const register = (payload: {
  email: string;
  name: string;
  password: string;
}) =>
  request<User>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
export const login = (payload: { email: string; password: string }) =>
  request<User>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
export const logout = () =>
  request<{ status: string }>("/api/auth/logout", { method: "POST" });
export const currentUser = () => request<User>("/api/auth/me");

export async function uploadResume(file: File) {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`${API_URL}/api/resumes/upload`, {
    method: "POST",
    body: form,
    credentials: "include",
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail ?? "Could not upload resume.");
  return body as Resume;
}
export const createJob = (payload: Omit<Job, "id">) =>
  request<Job>("/api/jobs", { method: "POST", body: JSON.stringify(payload) });
export const createAnalysis = (resume_id: string, job_id: string) =>
  request<Analysis>("/api/analysis", {
    method: "POST",
    body: JSON.stringify({ resume_id, job_id }),
  });
export const getAnalysis = (analysis_id: string) =>
  request<Analysis>(`/api/analysis/${analysis_id}`);
export const queueAnalysis = (resume_id: string, job_id: string) =>
  request<{ id: string; status: string; analysis_id?: string }>(
    "/api/analysis/jobs",
    {
      method: "POST",
      body: JSON.stringify({ resume_id, job_id }),
    },
  );
export const getAnalysisJob = (job_id: string) =>
  request<{ id: string; status: string; analysis_id?: string; error?: string }>(
    `/api/analysis/jobs/${job_id}`,
  );
export const getHistory = () => request<AnalysisHistoryItem[]>("/api/analysis");
export const generateInterview = (analysis_id: string) =>
  request<InterviewQuestion[]>(
    `/api/interviews/generate?analysis_id=${encodeURIComponent(analysis_id)}`,
    { method: "POST" },
  );
export const getInterview = (analysis_id: string) =>
  request<InterviewQuestion[]>(`/api/interviews/${analysis_id}`);
export const evaluateInterviewAnswer = (question_id: string, answer: string) =>
  request<InterviewEvaluation>(`/api/interviews/${question_id}/answer`, {
    method: "POST",
    body: JSON.stringify({ answer }),
  });
export const getInterviewEvaluations = (question_id: string) =>
  request<InterviewEvaluation[]>(`/api/interviews/${question_id}/evaluations`);
export const getRoadmap = (analysis_id: string) =>
  request<RoadmapItem[]>(`/api/roadmaps/${analysis_id}`);
export const updateRoadmap = (item_id: string, status: RoadmapItem["status"]) =>
  request<RoadmapItem>(`/api/roadmaps/${item_id}`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
