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

  // OCR Extractor endpoint
  app.post('/api/ocr-extract', upload.single('pdf'), async (req: any, res) => {
    try {
      const file = req.file;
      if (!file) {
        return res.status(400).json({ error: 'No PDF file uploaded' });
      }
      const sourceFilePath = file.path;
      const pythonScript = path.join(process.cwd(), 'server', 'services', 'simple_ocr_validator.py');
      const dummyExtractFile = sourceFilePath;
      const validationId = nanoid();
      let output = '';
      let error = '';
      const pythonProcess = spawn(process.platform === 'win32' ? 'python' : 'python3', [
        pythonScript,
        sourceFilePath,
        dummyExtractFile,
        validationId,
        '--ocr-extract-only'
      ]);
      pythonProcess.stdout.on('data', (data: Buffer) => {
        output += data.toString();
      });
      pythonProcess.stderr.on('data', (data: Buffer) => {
        error += data.toString();
      });
      pythonProcess.on('close', async (code: number) => {
        console.log('Python script exited with code:', code);
        console.log('Python stdout:', output);
        console.error('Python stderr:', error);
        if (code === 0) {
          try {
            // Try to extract the first valid JSON object from output using regex
            const match = output.match(/{[\s\S]*}/);
            if (!match) {
              throw new Error('No JSON object found in Python output');
            }
            const result = JSON.parse(match[0]);
            const extractFileName = `${file.filename}-ocr-extract.json`;
            const extractFilePath = path.join(path.dirname(sourceFilePath), extractFileName);
            fs.writeFileSync(extractFilePath, JSON.stringify({ content: result.text }, null, 2), 'utf-8');
            res.json({
              text: result.text,
              metrics: result.metrics,
              extractFile: extractFileName
            });
          } catch (parseError: any) {
            console.error('Failed to parse OCR output:', output, parseError);
            res.status(500).json({ error: 'Failed to parse OCR output', details: parseError.toString(), raw: output });
          }
        } else {
          console.error('Python error output:', error);
          res.status(500).json({ error: 'OCR extraction failed', details: error });
        }
      });
    } catch (err: any) {
      console.error('Internal server error:', err);
      res.status(500).json({ error: 'Internal server error', details: err.toString() });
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
