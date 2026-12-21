export interface UserCreate {
  email?: string | null;
  display_name?: string | null;
}

export interface UserRead {
  id: string;
  email: string | null;
  display_name: string | null;
}

export interface ConversationCreate {
  title?: string | null;
}

export interface ConversationUpdate {
  title?: string | null;
}

export interface ConversationRead {
  id: string;
  user_id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationListResponse {
  items: ConversationRead[];
  total: number;
  limit: number;
  offset: number;
}

export type MessageRole = "system" | "user" | "assistant" | "tool";

export interface MessageCreate {
  role: MessageRole;
  content: string;
}

export interface MessageRead {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  sources?: SourceReference[] | null;
  created_at: string;
}

export interface SourceReference {
  document_id: string;
  title: string;
  filename: string | null;
  passage_id: string;
  chunk_index: number;
  page_number: number | null;
  score: number;
}

export interface ChatResponse {
  user_message: MessageRead;
  assistant_message: MessageRead;
}

export interface MessageListResponse {
  items: MessageRead[];
  total: number;
  limit: number;
  offset: number;
}

export interface TextDocumentIngestRequest {
  user_id: string;
  text: string;
  title?: string | null;
  filename?: string | null;
  source_metadata?: Record<string, unknown> | null;
  chunk_size?: number | null;
  chunk_overlap?: number | null;
}

export interface PassageRead {
  id: string;
  document_id: string;
  chunk_index: number;
  page_number: number | null;
  filename: string | null;
  text: string;
  char_count: number;
  chunk_hash: string;
  passage_metadata: Record<string, unknown> | null;
  created_at: string;
}

export type DocumentProcessingStatus =
  | "uploaded"
  | "extracting"
  | "chunking"
  | "embedding"
  | "indexing"
  | "completed"
  | "failed";

export interface DocumentRead {
  id: string;
  user_id: string;
  source_type: string;
  filename: string | null;
  mime_type: string | null;
  file_size_bytes: number;
  content_hash: string;
  embedding_model: string | null;
  embedding_dimension: number | null;
  duplicate_of_id?: string | null;
  title: string | null;
  source_metadata: Record<string, unknown> | null;
  processing_status?: DocumentProcessingStatus | null;
  extracted_characters?: number;
  chunk_count?: number;
  embedding_count?: number;
  processing_error?: string | null;
  processing_started_at?: string | null;
  processing_completed_at?: string | null;
  searchable: boolean;
  created_at: string;
  updated_at: string;
}

export interface LocalAIStatus {
  connected: boolean;
  ready: boolean;
  base_url: string;
  chat_model: string;
  chat_model_available: boolean;
  embedding_model: string;
  embedding_model_available: boolean;
  available_models: string[];
  error: string | null;
}

export interface DocumentIngestResponse {
  document: DocumentRead;
  passage_count: number;
  passages: PassageRead[];
  duplicate: boolean;
}

export interface DocumentListResponse {
  items: DocumentRead[];
  total: number;
  limit: number;
  offset: number;
}

export interface PassageListResponse {
  document_id: string;
  items: PassageRead[];
  total: number;
  limit: number;
  offset: number;
}

export interface HealthResponse {
  status: string;
  application: string;
}

export interface DatabaseHealthResponse {
  status: string;
  database: string;
}

export interface AssistantStreamCapability {
  supported: false;
  message: string;
}
