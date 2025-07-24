import type { Express, Request } from "express";
import { createServer, type Server } from "http";
import multer from "multer";
import { z } from "zod";
import { storage } from "./storage";
import { spawn } from "child_process";
import path from "path";
import fs from "fs";
import { nanoid } from "nanoid";

const upload = multer({
  storage: multer.diskStorage({
    destination: (req: any, file: any, cb: any) => {
      const uploadDir = path.join(process.cwd(), 'uploads');
      if (!fs.existsSync(uploadDir)) {
        fs.mkdirSync(uploadDir, { recursive: true });
      }
      cb(null, uploadDir);
    },
    filename: (req: any, file: any, cb: any) => {
      const uniqueName = `${nanoid()}-${file.originalname}`;
      cb(null, uniqueName);
    }
  }),
  limits: {
    fileSize: 50 * 1024 * 1024, // 50MB limit
  },
});

export async function registerRoutes(app: Express): Promise<Server> {
  
  // Upload files and start validation
  app.post('/api/validate', upload.fields([
    { name: 'sourceFile', maxCount: 1 },
    { name: 'extractFile', maxCount: 1 }
  ]), async (req: any, res) => {
    try {
      const files = req.files;
      const url = req.body.url;
      
      // If URL is provided, treat as URL validation
      if (url && req.body.sourceType === 'url') {
        if (!files || !files.extractFile) {
          return res.status(400).json({ error: 'Extract file is required for URL validation' });
        }
        const extractFile = files.extractFile[0];
        const validationId = nanoid();
        // Store initial validation record
        const validationResult = await storage.createValidation({
          id: validationId,
          sourceFile: {
            name: url,
            size: 0,
            type: 'url',
            path: url,
          },
          extractFile: {
            name: extractFile.originalname,
            size: extractFile.size,
            path: extractFile.path,
          },
          status: 'pending',
        });
        // Start background processing (pass URL as sourceFilePath)
        processValidation(validationId, url, extractFile.path);
        return res.json({
          id: validationId,
          message: 'Validation started',
          status: 'pending'
        });
      }
      
      console.log('Files received:', files);
      
      if (!files || !files.sourceFile || !files.extractFile) {
        console.log('Missing files:', { 
          hasFiles: !!files, 
          hasSourceFile: !!(files?.sourceFile), 
          hasExtractFile: !!(files?.extractFile) 
        });
        return res.status(400).json({ error: 'Both source file and extract file are required' });
      }

      const sourceFile = files.sourceFile[0];
      const extractFile = files.extractFile[0];

      // Validate file types
      const allowedSourceTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
      const allowedExtractTypes = ['application/json', 'text/plain'];

      console.log('Source file MIME type:', sourceFile.mimetype);
      console.log('Extract file MIME type:', extractFile.mimetype);
      
      // Check by file extension as fallback
      const sourceFileExt = sourceFile.originalname.toLowerCase().split('.').pop();
      const extractFileExt = extractFile.originalname.toLowerCase().split('.').pop();
      
      const validSourceFile = allowedSourceTypes.includes(sourceFile.mimetype) || 
                            ['pdf', 'docx'].includes(sourceFileExt || '');
      const validExtractFile = allowedExtractTypes.includes(extractFile.mimetype) || 
                             extractFileExt === 'json';

      if (!validSourceFile) {
        return res.status(400).json({ error: 'Source file must be PDF or DOCX' });
      }

      if (!validExtractFile) {
        return res.status(400).json({ error: 'Extract file must be JSON' });
      }

      const validationId = nanoid();
      
      // Store initial validation record
      const validationResult = await storage.createValidation({
        id: validationId,
        sourceFile: {
          name: sourceFile.originalname,
          size: sourceFile.size,
          type: sourceFile.mimetype,
          path: sourceFile.path,
        },
        extractFile: {
          name: extractFile.originalname,
          size: extractFile.size,
          path: extractFile.path,
        },
        status: 'pending',
      });

      // Start background processing
      processValidation(validationId, sourceFile.path, extractFile.path);

      res.json({ 
        id: validationId,
        message: 'Validation started',
        status: 'pending' 
      });

    } catch (error) {
      console.error('Validation error:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  });

  // OCR Extract from PDF file with full validation metrics
  app.post('/api/ocr-extract', upload.single('pdf'), async (req: any, res) => {
    try {
      if (!req.file) {
        return res.status(400).json({ error: 'No PDF file provided' });
      }

      const pdfPath = req.file.path;
      const extractFileName = `${nanoid()}-${req.file.originalname}-ocr-extract.json`;
      const extractPath = path.join(process.cwd(), 'uploads', extractFileName);

      // Ensure uploads directory exists
      const uploadsDir = path.join(process.cwd(), 'uploads');
      if (!fs.existsSync(uploadsDir)) {
        fs.mkdirSync(uploadsDir, { recursive: true });
      }

      // Step 1: Extract OCR content first
      const pythonScript = path.join(process.cwd(), 'server', 'services', 'simple_ocr_validator.py');
      
      let ocrOutput = '';
      let ocrError = '';

      await new Promise<void>((resolve, reject) => {
        const ocrProcess = spawn(process.platform === 'win32' ? 'python' : 'python3', [
          pythonScript,
          pdfPath,
          pdfPath, // dummy extract file for OCR-only mode
          'dummy-id',
          '--ocr-extract-only'
        ]);

        ocrProcess.stdout.on('data', (data: Buffer) => {
          ocrOutput += data.toString();
        });

        ocrProcess.stderr.on('data', (data: Buffer) => {
          ocrError += data.toString();
        });

        ocrProcess.on('close', (code: number) => {
          if (code === 0) {
            resolve();
          } else {
            reject(new Error('OCR extraction failed: ' + ocrError));
          }
        });
      });

      // Parse OCR results
      const ocrMatch = ocrOutput.match(/{[\s\S]*}/);
      if (!ocrMatch) {
        throw new Error('No JSON object found in OCR output');
      }

      const ocrResult = JSON.parse(ocrMatch[0]);
      const extractedText = ocrResult.text || '';

      // Step 2: Create a temporary extracted content file for validation
      const tempExtractPath = path.join(process.cwd(), 'uploads', `temp-${nanoid()}.json`);
      fs.writeFileSync(tempExtractPath, JSON.stringify({ content: extractedText }, null, 2));

      // Step 3: Run full validation to get comprehensive metrics
      let validationOutput = '';
      let validationError = '';

      await new Promise<void>((resolve, reject) => {
        const validationProcess = spawn(process.platform === 'win32' ? 'python' : 'python3', [
          pythonScript,
          pdfPath,
          tempExtractPath,
          nanoid()
        ]);

        validationProcess.stdout.on('data', (data: Buffer) => {
          validationOutput += data.toString();
        });

        validationProcess.stderr.on('data', (data: Buffer) => {
          validationError += data.toString();
        });

        validationProcess.on('close', (code: number) => {
          // Clean up temp file
          if (fs.existsSync(tempExtractPath)) {
            fs.unlinkSync(tempExtractPath);
          }
          
          if (code === 0) {
            resolve();
          } else {
            reject(new Error('Validation failed: ' + validationError));
          }
        });
      });

      // Parse validation results
      const validationMatch = validationOutput.match(/{[\s\S]*}/);
      if (!validationMatch) {
        throw new Error('No JSON object found in validation output');
      }

      const validationResult = JSON.parse(validationMatch[0]);

      // Save only the extracted content to the download file (no metrics)
      const downloadContent = {
        content: extractedText,
        text: extractedText,
        source_file: req.file.originalname,
        extraction_date: new Date().toISOString()
      };
      fs.writeFileSync(extractPath, JSON.stringify(downloadContent, null, 2));

      // Return comprehensive response with all metrics for UI display
      res.json({
        text: extractedText,
        metrics: validationResult.metrics || {},
        extractFile: extractFileName,
        missingContent: validationResult.missingContent || [],
        extraContent: validationResult.extraContent || [],
        recommendations: validationResult.recommendations || []
      });

    } catch (err: any) {
      console.error('OCR extraction error:', err);
      res.status(500).json({ error: 'OCR extraction failed', details: err.toString() });
    }
  });

  // Get validation status
  app.get('/api/validate/:id/status', async (req, res) => {
    try {
      const { id } = req.params;
      const status = await storage.getValidationStatus(id);
      
      if (!status) {
        return res.status(404).json({ error: 'Validation not found' });
      }

      res.json(status);
    } catch (error) {
      console.error('Status error:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  });

  // Get validation result
  app.get('/api/validate/:id', async (req, res) => {
    try {
      const { id } = req.params;
      const result = await storage.getValidationResult(id);
      
      if (!result) {
        return res.status(404).json({ error: 'Validation not found' });
      }

      res.json(result);
    } catch (error) {
      console.error('Result error:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  });

  // Download validation report
  app.get('/api/validate/:id/report', async (req, res) => {
    try {
      const { id } = req.params;
      const result = await storage.getValidationResult(id);
      
      if (!result) {
        return res.status(404).json({ error: 'Validation not found' });
      }

      res.setHeader('Content-Type', 'application/json');
      res.setHeader('Content-Disposition', `attachment; filename="validation-report-${id}.json"`);
      res.json(result);
    } catch (error) {
      console.error('Report error:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  });

  const httpServer = createServer(app);
  return httpServer;
}

async function processValidation(validationId: string, sourceFilePath: string, extractFilePath: string) {
  try {
    // Update status to processing
    await storage.updateValidationStatus(validationId, {
      status: 'processing',
      progress: 10,
      currentStep: 'Starting OCR extraction',
    });

    // Run Python OCR validation script
    const pythonScript = path.join(process.cwd(), 'server', 'services', 'simple_ocr_validator.py');
    
    const pythonProcess = spawn(process.platform === 'win32' ? 'python' : 'python3', [
      pythonScript,
      sourceFilePath,
      extractFilePath,
      validationId
    ]);

    let output = '';
    let error = '';

    pythonProcess.stdout.on('data', (data) => {
      output += data.toString();
      console.log(`Python output: ${data}`);
      
      // Update progress based on log messages
      const dataStr = data.toString();
      if (dataStr.includes('Extracting text from PDF')) {
        storage.updateValidationStatus(validationId, {
          status: 'processing',
          progress: 30,
          currentStep: 'Extracting text from PDF',
        });
      } else if (dataStr.includes('Extracting text from DOCX')) {
        storage.updateValidationStatus(validationId, {
          status: 'processing',
          progress: 30,
          currentStep: 'Extracting text from DOCX',
        });
      } else if (dataStr.includes('PDF extraction complete')) {
        storage.updateValidationStatus(validationId, {
          status: 'processing',
          progress: 60,
          currentStep: 'Analyzing content differences',
        });
      } else if (dataStr.includes('validation_score')) {
        storage.updateValidationStatus(validationId, {
          status: 'processing',
          progress: 90,
          currentStep: 'Generating validation report',
        });
      }
    });

    pythonProcess.stderr.on('data', (data) => {
      error += data.toString();
      console.error(`Python error: ${data}`);
      
      // Update progress for log messages in stderr
      const dataStr = data.toString();
      if (dataStr.includes('Extracting text from PDF')) {
        storage.updateValidationStatus(validationId, {
          status: 'processing',
          progress: 30,
          currentStep: 'Extracting text from PDF',
        });
      } else if (dataStr.includes('words from page')) {
        storage.updateValidationStatus(validationId, {
          status: 'processing',
          progress: 50,
          currentStep: 'Processing PDF pages',
        });
      }
    });

    pythonProcess.on('close', async (code) => {
      if (code === 0) {
        try {
          // Parse the output as JSON result
          const result = JSON.parse(output);
          
          // Update validation with results
          await storage.updateValidationResult(validationId, {
            ...result,
            status: 'completed',
          });

          await storage.updateValidationStatus(validationId, {
            status: 'completed',
            progress: 100,
            currentStep: 'Validation complete',
          });

        } catch (parseError) {
          console.error('Failed to parse Python output:', parseError);
          await storage.updateValidationStatus(validationId, {
            status: 'failed',
            progress: 0,
            currentStep: 'Failed to parse results',
            error: 'Failed to parse validation results',
          });
        }
      } else {
        console.error(`Python process exited with code ${code}`);
        await storage.updateValidationStatus(validationId, {
          status: 'failed',
          progress: 0,
          currentStep: 'Processing failed',
          error: error || 'Unknown error occurred',
        });
      }
    });

  } catch (error) {
    console.error('Processing error:', error);
    await storage.updateValidationStatus(validationId, {
      status: 'failed',
      progress: 0,
      currentStep: 'Processing failed',
      error: error instanceof Error ? error.message : 'Unknown error',
    });
  }
}
