export interface ValidationMetrics {
  coverage: number;
  validationScore: number;
  similarity: number;
  ocrConfidence: number;
  ocrWords: number;
  extractedWords: number;
  wordDifference: number;
  totalPages: number;
  pagesWithText: number;
  avgWordsPerPage: number;
  missingSections: number;
  extraSections: number;
  matchedSections: number;
}

export interface ValidationResult {
  metrics: ValidationMetrics;
  detailed_results: any; // Replace 'any' with proper type if available
  extract_file_path: string;
}