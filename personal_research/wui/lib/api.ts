import { emit } from "./events";
import { uuid } from "./id";

export class ApiError extends Error {}

export type Source = { id: string; path: string };

export type ModelChoice = { provider: string; model: string };

export type Model = { id: string; label: string };

export type List<T> = { items: T[] };

export type Ok = { ok: boolean };

export type TreeNode =
  | { type: "dir"; name: string; path: string; children: TreeNode[] }
  | { type: "file"; id: string; name: string; path: string; ext: string; languages: string[]; published: string | null };

export type SpaceItem = {
  id: string;
  title: string;
  purpose: string;
  created_at: string;
  updated_at: string;
  conversation_count: number;
  collected_count: number;
};

export type ConversationItem = {
  id: string;
  title: string;
  collected_id: string;
  created_at: string;
  updated_at: string;
  message_count: number;
};

export type MaterialItem = { id: string; kind: string; title: string; created_at: string; updated_at: string };

export type CollectedItem = {
  id: string;
  path: string;
  url: string;
  conversation_count: number;
  updated_at: string;
  document_count: number;
  documents: { id: string; path: string; url: string }[];
};

export type Space = {
  id: string;
  title: string;
  purpose: string;
  created_at: string;
  updated_at: string;
  materials: MaterialItem[];
  conversations: ConversationItem[];
  collected: CollectedItem[];
};

export type Block = {
  kind: "paragraph" | "heading" | "formula" | "math" | "bullet" | "code" | "playground" | "visual";
  text: string;
  playground: PlaygroundConfig | null;
  visual?: Visual | null;
};

export type Visual =
  | { type: "heatmap"; rows: string[]; columns: string[]; values: number[][] }
  | { type: "scatter"; x_label: string; y_label: string; points: { x: number; y: number; label: string; group: string }[] }
  | { type: "tokens"; items: { text: string; id: number | null; highlight: boolean }[] }
  | {
      type: "plot";
      x_label: string;
      y_label: string;
      x_range: { min: number; max: number };
      y_range: { min: number; max: number } | null;
      functions: { expression: string; label: string }[];
      series: { label: string; points: { x: number; y: number }[] }[];
      points: { x: number; y: number; label: string }[];
      marks: { x: number; label: string }[];
    }
  | { type: "bar"; x_label: string; y_label: string; bars: { label: string; value: number; highlight: boolean }[] }
  | { type: "vectors"; vectors: { x: number; y: number; from_x: number; from_y: number; label: string }[] }
  | { type: "table"; columns: string[]; rows: string[][] }
  | { type: "graph"; direction: "right" | "down"; nodes: { id: string; label: string; group: string }[]; edges: { from: string; to: string; label: string }[] };

export type PlaygroundConfig = { mode: "loss" | "rate" | "derivative" | "descent"; x: number; y: number; w: number; h: number; learning_rate: number };

export type Rich = { title: string; blocks: Block[]; follow_up: string; learning_note?: string; via?: string };

export type Material = { id: string; space_id: string; kind: string; title: string; content: string | Rich; created_at: string; updated_at: string };

export type Annotation = { id: string; source_id: string; start: number; end: number; text: string; comment: string };

export type MessageContext = {
  model?: ModelChoice;
  selected_text?: string;
  source_path?: string;
  source_answer_id?: string;
  annotations?: Annotation[];
  citations?: { text: string }[];
  w?: number;
  h?: number;
  x?: number;
  y?: number;
  mode?: string;
  learning_rate?: number;
  view?: string;
  key?: string;
  steps?: CollectEvent[];
};

export type Message = {
  id: string;
  role: "user" | "assistant";
  kind: string | null;
  content: string;
  context: MessageContext | null;
  rich: Rich | null;
  sources: Source[] | null;
  question_id: string | null;
  status: "queued" | "running" | "completed" | "failed" | "cancelled" | null;
  error: string | null;
  created_at: string;
};

export type Domain = "space" | "agent";

export type Conversation = {
  id: string;
  space_id?: string;
  collected_id?: string;
  title: string;
  domain: Domain;
  messages: Message[];
  codex_available: boolean;
};

export type ModelCatalog = {
  default: ModelChoice;
  providers: { id: string; label: string; model: string; models: Model[] }[];
};

export type Method = {
  id: string;
  enabled: boolean;
  type: "plan_key" | "api_key";
  label: string;
  secret: string;
  saved: string;
  usage: { month: number; last: string };
};

export type Provider = { id: string; label: string; cli: string; methods: Method[]; models: Model[] };

export type Login = {
  logged_in: boolean;
  detail: string;
  pending: { url: string; code: string; needs_code: boolean; error: string } | null;
};

export type Meta = { url?: string; path?: string };

export type Skill = { name: string; description: string };

export type Account = { id: string; name: string; email: string; role: "admin" | "user" };

export type Member = Account & { created_at: string };

export type DeletedMember = Account & { deleted_at: string };

export type DeletedSpace = { id: string; title: string; deleted_at: string; conversation_count: number; material_count: number };

export type DeletedConversation = { id: string; title: string; deleted_at: string; domain: Domain; space_id: string; space_title: string };

export type Trash = { spaces: DeletedSpace[]; conversations: DeletedConversation[] };

export type CollectEvent = { at: number } & (
  | { type: "step"; key: string; text: string; state?: string }
  | { type: "collected"; id: string; path: string }
  | { type: "done"; text?: string; id?: string }
  | { type: "error"; error: string }
);

export type CollectJob = {
  id: string;
  input: string;
  state: "queued" | "running" | "done" | "failed";
  events: CollectEvent[];
  path: string;
  collected_id: string;
  conversation_id: string;
  created_at: string;
  finished_at: string;
};

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, { cache: "no-store", ...init });
  } catch {
    throw new ApiError("서버에 연결하지 못했습니다.");
  }
  const body = await response.json().catch(() => ({}));
  if (response.status === 401) emit("auth");
  if (!response.ok) throw new ApiError(body.message || "요청을 처리하지 못했습니다.");
  return body.data as T;
}

function send<T>(url: string, payload: unknown, method = "POST"): Promise<T> {
  return request<T>(url, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
}

const query = (values: Record<string, string>) => new URLSearchParams(values).toString();

export const api = {
  tree: () => request<{ tree: TreeNode[] }>("/api/tree"),
  meta: (id: string) => request<Meta>(`/api/meta?${query({ id })}`),
  file: (id: string, language: string) => request<{ content: string }>(`/api/file?${query({ id, language })}`),
  rawUrl: (id: string, language: string) => `/api/raw?${query({ id, language })}`,
  markOpened: (id: string) => send<{ id: string }>("/api/opened", { id }),

  spaces: () => request<List<SpaceItem>>("/api/spaces"),
  space: (id: string) => request<Space>(`/api/spaces/${encodeURIComponent(id)}`),
  createSpace: (title: string, purpose: string) => send<{ id: string }>("/api/spaces", { title, purpose }),
  removeSpace: (id: string) => request<Ok>(`/api/spaces/${encodeURIComponent(id)}`, { method: "DELETE" }),

  material: (id: string) => request<Material>(`/api/materials/${encodeURIComponent(id)}`),

  conversation: (domain: Domain, id: string) => request<Conversation>(`/api/${domain}/conversations/${encodeURIComponent(id)}`),
  agentConversations: () => request<List<ConversationItem>>("/api/agent/conversations"),
  removeConversation: (domain: Domain, id: string) => request<Ok>(`/api/${domain}/conversations/${encodeURIComponent(id)}`, { method: "DELETE" }),
  startAgent: (question: string) => send<{ id: string }>("/api/agent/conversations", { question, client_id: uuid() }),
  startSpace: (space: string, collected: string) => send<{ id: string }>("/api/space/conversations", { space_id: space, collected_id: collected }),
  ask: (domain: Domain, id: string, payload: unknown) => send<Message>(`/api/${domain}/conversations/${encodeURIComponent(id)}/messages`, payload),
  act: (domain: Domain, id: string, action: "retry" | "cancel", message: string) =>
    send<unknown>(`/api/${domain}/conversations/${encodeURIComponent(id)}/${action}`, { message_id: message }),

  me: () => request<Account>("/api/auth/me"),
  signIn: (email: string, password: string) => send<Account>("/api/auth/login", { email, password }),
  signOut: () => send<Ok>("/api/auth/logout", {}),
  changePassword: (password: string) => send<Ok>("/api/auth/password", { password }),
  users: () => request<List<Member>>("/api/users"),
  addUser: (name: string, email: string) => send<Account & { password: string }>("/api/users", { name, email }),
  removeUser: (id: string) => request<Ok>(`/api/users/${encodeURIComponent(id)}`, { method: "DELETE" }),
  deletedUsers: () => request<List<DeletedMember>>("/api/users/deleted"),
  restoreUser: (id: string) => send<Ok>(`/api/users/${encodeURIComponent(id)}/restore`, {}),
  trash: () => request<Trash>("/api/trash"),
  restoreSpace: (id: string) => send<{ id: string }>("/api/trash/restore", { kind: "space", id }),
  restoreConversation: (domain: Domain, id: string) => send<{ id: string }>("/api/trash/restore", { kind: "conversation", domain, id }),
  models: () => request<ModelCatalog>("/api/models"),
  skills: () => request<List<Skill>>("/api/skills"),
  startCollect: (input: string) => send<CollectJob>("/api/collect", { input }),
  collectJobs: () => request<List<CollectJob>>("/api/collect"),
  collectJob: (id: string) => request<CollectJob>(`/api/collect/${encodeURIComponent(id)}`),
  settings: () => request<{ providers: Provider[] }>("/api/settings"),
  editProvider: (id: string, values: Record<string, unknown>) => send<{ providers: Provider[] }>("/api/settings", { providers: { [id]: values } }, "PUT"),
  loginStatus: (provider: string, method: string) => request<Login>(`/api/login?${query({ provider, method })}`),
  startLogin: (provider: string, method: string) => send<Login>("/api/login", { provider, method }),
  submitLogin: (provider: string, method: string, code: string) => send<Login>("/api/login", { provider, method, code }),
  cancelLogin: (provider: string, method: string) => request<Ok>(`/api/login?${query({ provider, method })}`, { method: "DELETE" }),
  logoutProvider: (provider: string, method: string) => request<Login>(`/api/login?${query({ provider, method, signout: "1" })}`, { method: "DELETE" }),
};
