import axios from "axios";

const BASE_URL = process.env.REACT_APP_API_URL || "/api";

const api = axios.create({ baseURL: BASE_URL });

export const uploadFile = (file) => {
  const form = new FormData();
  form.append("file", file);
  return api.post("/documents/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
};

export const uploadText = (content, filename = "paste.txt", content_type = "text") =>
  api.post("/documents/text", { content, filename, content_type });

export const listDocuments = () => api.get("/documents/");

export const deleteDocument = (doc_id) => api.delete(`/documents/${doc_id}`);

export const askQuestion = (question, top_k = 5) =>
  api.post("/qa/ask", { question, top_k });

export const getHealth = () => api.get("/qa/health");
