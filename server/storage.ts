import { ValidationResult, ProcessStatus } from "@shared/schema";

export interface IStorage {
  createValidation(data: any): Promise<ValidationResult>;
  getValidationResult(id: string): Promise<ValidationResult | undefined>;
  getValidationStatus(id: string): Promise<ProcessStatus | undefined>;
  updateValidationStatus(id: string, status: Partial<ProcessStatus>): Promise<void>;
  updateValidationResult(id: string, data: Partial<ValidationResult>): Promise<void>;
}

export class MemStorage implements IStorage {
  private validations: Map<string, ValidationResult>;
  private statuses: Map<string, ProcessStatus>;

  constructor() {
    this.validations = new Map();
    this.statuses = new Map();
  }

  async createValidation(data: any): Promise<ValidationResult> {
    const validation: ValidationResult = {
      id: data.id,
      sourceFile: data.sourceFile,
      extractFile: data.extractFile,
      metrics: {
        coverage: 0,
        validationScore: 0,
        similarity: 0,
        ocrConfidence: 0,
        ocrWords: 0,
        extractedWords: 0,
        wordDifference: 0,
        totalPages: 0,
        pagesWithText: 0,
        avgWordsPerPage: 0,
        missingSections: 0,
        extraSections: 0,
        matchedSections: 0,
      },
      missingContent: [],
      extraContent: [],
      recommendations: [],
      status: data.status || 'pending',
      createdAt: new Date(),
    };

    this.validations.set(data.id, validation);
    
    // Initialize status
    this.statuses.set(data.id, {
      id: data.id,
      status: 'pending',
      progress: 0,
      currentStep: 'Initializing',
    });

    return validation;
  }

  async getValidationResult(id: string): Promise<ValidationResult | undefined> {
    return this.validations.get(id);
  }

  async getValidationStatus(id: string): Promise<ProcessStatus | undefined> {
    return this.statuses.get(id);
  }

  async updateValidationStatus(id: string, status: Partial<ProcessStatus>): Promise<void> {
    const existing = this.statuses.get(id);
    if (existing) {
      this.statuses.set(id, { ...existing, ...status });
    }
  }

  async updateValidationResult(id: string, data: Partial<ValidationResult>): Promise<void> {
    const existing = this.validations.get(id);
    if (existing) {
      this.validations.set(id, { ...existing, ...data });
    }
  }
}

export const storage = new MemStorage();
