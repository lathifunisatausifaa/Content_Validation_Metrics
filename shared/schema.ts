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
    ocrWords: z.number(),
    extractedWords: z.number(),
    wordDifference: z.number(),
    totalPages: z.number(),
    pagesWithText: z.number(),
    avgWordsPerPage: z.number(),
    missingSections: z.number(),
    extraSections: z.number(),
    matchedSections: z.number(),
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
