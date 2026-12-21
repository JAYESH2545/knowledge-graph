const SUPPORTED_EXTENSIONS = new Set([".txt", ".pdf", ".docx"]);
export const MAX_DOCUMENT_SIZE_BYTES = 10 * 1024 * 1024;

export function getDocumentFileError(file: File): string | null {
  const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
  if (!SUPPORTED_EXTENSIONS.has(extension)) {
    return "Unsupported file type. Choose a TXT, PDF, or DOCX file.";
  }
  if (file.size === 0) {
    return "The selected file is empty.";
  }
  if (file.size > MAX_DOCUMENT_SIZE_BYTES) {
    return "The selected file exceeds the 10 MiB upload limit.";
  }
  return null;
}

export function getChunkConfigError(size: string, overlap: string): string | null {
  const chunkSize = Number(size);
  const chunkOverlap = Number(overlap);
  if (!Number.isInteger(chunkSize) || chunkSize <= 0) {
    return "Chunk size must be a whole number greater than zero.";
  }
  if (!Number.isInteger(chunkOverlap) || chunkOverlap < 0) {
    return "Chunk overlap must be a whole number of zero or greater.";
  }
  if (chunkOverlap >= chunkSize) {
    return "Chunk overlap must be smaller than chunk size.";
  }
  return null;
}
