import axios from "axios";

export const api = axios.create({ baseURL: "http://127.0.0.1:8000/api/v1" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("interview_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.detail ?? "Could not reach the local API. Check that the backend is running.";
  }
  return error instanceof Error ? error.message : "Something went wrong.";
}
