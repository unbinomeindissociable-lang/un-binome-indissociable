import { storage } from "@/src/utils/storage";

export const TOKEN_KEY = "auth_token";
const BASE = `${process.env.EXPO_PUBLIC_BACKEND_URL}/api`;

export class ApiError extends Error {
  status: number;
  info?: Record<string, any>;
  constructor(message: string, status: number, info?: Record<string, any>) {
    super(message);
    this.status = status;
    this.info = info;
  }
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown } = {}): Promise<T> {
  const token = await storage.secureGet<string | null>(TOKEN_KEY, null);
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      method: opts.method ?? "GET",
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new ApiError("Connexion impossible. Vérifiez votre réseau.", 0);
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    let msg = data?.detail;
    let info: Record<string, any> | undefined;
    if (Array.isArray(msg)) msg = "Certains champs sont invalides.";
    else if (msg && typeof msg === "object") { info = msg; msg = msg.message; }
    throw new ApiError(msg || "Une erreur est survenue", res.status, info);
  }
  return data as T;
}

export type User = {
  id: string;
  email: string;
  pseudo: string;
  statut: string;
  avatar: string;
  role: "user" | "admin";
};

export type Kind = "specialties" | "themes" | "chapters" | "subchapters" | "courses" | "questions";

export type Option = { text: string; correct: boolean };

export type Schema = {
  titre: string;
  type?: string;
  etapes: { titre: string; detail?: string; icone?: string }[];
  materiel?: string[];
  roles?: string[];
  vigilance?: string[];
};

export type ContentItem = {
  id: string;
  title?: string | null;
  description?: string | null;
  code?: string | null;
  image_url?: string | null;
  content?: string | null;
  prompt?: string | null;
  options?: Option[] | null;
  explanation?: string | null;
  schema?: Schema | null;
  schemas?: Schema[] | null;
  pages?: number[] | null;
  pages_dir?: string | null;
  source_doc?: string | null;
  source?: string | null;
  status?: string | null;
  level?: string | null;
  questions_count?: number | null;
  linked_title?: string | null;
  link_of?: string | null;
  extra_pages?: { dir: string; page: number; title: string }[] | null;
  references?: { doc: string; title: string; type: string; url: string; status: string; pages?: number[] | null }[] | null;
  videos?: { id: string; title: string; channel: string; owner?: string }[] | null;
  order: number;
  published: boolean;
  specialty_id?: string | null;
  parent_id?: string | null;
  children_count?: number | null;
  multiple?: boolean;
  completed?: boolean;
  breadcrumb?: { kind: Kind; id: string; title: string }[];
};
