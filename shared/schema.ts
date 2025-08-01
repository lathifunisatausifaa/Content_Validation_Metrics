import { z } from "zod";

export const validationResultSchema = z.object({
  id: z.string(),
  sourceFile: z.object({
    name: z.string(),
    size: z.number(),
    type: z.string(),
  }),
  extractFile: z.object({
    name: z.string(),
    size: z.number(),
  }),
  metrics: z.object({
    coverage: z.number(),
    validationScore: z.number(),
    similarity: z.number(),
    ocrConfidence: z.number(),
    // Document-specific fields (optional for JSON validation)
    ocrWords: z.number().optional(),
    extractedWords: z.number().optional(),
    wordDifference: z.number().optional(),
    totalPages: z.number().optional(),
    pagesWithText: z.number().optional(),
    avgWordsPerPage: z.number().optional(),
    missingSections: z.number(),
    extraSections: z.number(),
    matchedSections: z.number(),
    // JSON-specific fields (optional for document validation)
    jsonMatchScore: z.number().optional(),
    structuralSimilarity: z.number().optional(),
    contentSimilarity: z.number().optional(),
    matchedFields: z.number().optional(),
    totalFields: z.number().optional(),
    precision: z.number().optional(),
    recall: z.number().optional(),
    f1Score: z.number().optional(),
    semanticSimilarity: z.number().optional(),
  }),
  missingContent: z.array(z.object({
    text: z.string(),
    position: z.string(),
    severity: z.enum(['high', 'medium', 'low']),
  })),
  extraContent: z.array(z.object({
    text: z.string(),
    position: z.string(),
    severity: z.enum(['high', 'medium', 'low']),
  })),
  recommendations: z.array(z.string()),
  status: z.enum(['pending', 'processing', 'completed', 'failed']),
  createdAt: z.date(),
});

export const uploadRequestSchema = z.object({
  sourceFile: z.instanceof(File),
  extractFile: z.instanceof(File),
});

export const processStatusSchema = z.object({
  id: z.string(),
  status: z.enum(['pending', 'processing', 'completed', 'failed']),
  progress: z.number().min(0).max(100),
  currentStep: z.string(),
  error: z.string().optional(),
});

export type ValidationResult = z.infer<typeof validationResultSchema>;
export type UploadRequest = z.infer<typeof uploadRequestSchema>;
export type ProcessStatus = z.infer<typeof processStatusSchema>;
