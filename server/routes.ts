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

  // JSON to JSON validation endpoint
  app.post('/api/validate-json', upload.fields([
    { name: 'sourceFile', maxCount: 1 },
    { name: 'extractFile', maxCount: 1 }
  ]), async (req: any, res) => {
    try {
      const files = req.files;
      
      console.log('JSON validation files received:', files);
      
      if (!files || !files.sourceFile || !files.extractFile) {
        console.log('Missing files for JSON validation:', { 
          hasFiles: !!files, 
          hasSourceFile: !!(files?.sourceFile), 
          hasExtractFile: !!(files?.extractFile) 
        });
        return res.status(400).json({ error: 'Both source JSON file and extract JSON file are required' });
      }

      const sourceFile = files.sourceFile[0];
      const extractFile = files.extractFile[0];

      // Validate that both files are JSON
      const sourceFileExt = sourceFile.originalname.toLowerCase().split('.').pop();
      const extractFileExt = extractFile.originalname.toLowerCase().split('.').pop();
      
      const validSourceFile = sourceFile.mimetype === 'application/json' || sourceFileExt === 'json';
      const validExtractFile = extractFile.mimetype === 'application/json' || extractFileExt === 'json';

      if (!validSourceFile) {
        return res.status(400).json({ error: 'Source file must be a JSON file' });
      }

      if (!validExtractFile) {
        return res.status(400).json({ error: 'Extract file must be a JSON file' });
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

      // Start background JSON validation processing
      processJsonValidation(validationId, sourceFile.path, extractFile.path);

      res.json({ 
        id: validationId,
        message: 'JSON validation started',
        status: 'pending' 
      });

    } catch (error) {
      console.error('JSON validation error:', error);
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

  // JSON to JSON Validation endpoint
  app.post('/api/validate-json', upload.fields([
    { name: 'sourceFile', maxCount: 1 },
    { name: 'extractFile', maxCount: 1 }
  ]), async (req: any, res) => {
    try {
      console.log('JSON validation endpoint hit!');
      console.log('Request body:', req.body);
      console.log('Request files:', req.files);
      
      const files = req.files;
      
      if (!files || !files.sourceFile || !files.extractFile) {
        console.log('Missing files in JSON validation');
        return res.status(400).json({ error: 'Both JSON files are required' });
      }

      const sourceFile = files.sourceFile[0];
      const extractFile = files.extractFile[0];

      console.log('Source file:', sourceFile.originalname);
      console.log('Extract file:', extractFile.originalname);

      // Validate that both files are JSON
      const sourceFileExt = sourceFile.originalname.toLowerCase().split('.').pop();
      const extractFileExt = extractFile.originalname.toLowerCase().split('.').pop();
      
      if (sourceFileExt !== 'json' || extractFileExt !== 'json') {
        console.log('Invalid file extensions:', { sourceFileExt, extractFileExt });
        return res.status(400).json({ error: 'Both files must be JSON files' });
      }

      const validationId = nanoid();
      console.log('Generated validation ID:', validationId);
      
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

      console.log('Validation record created, starting processing...');

      // Start background processing for JSON validation
      processJsonValidation(validationId, sourceFile.path, extractFile.path);
      
      return res.json({
        id: validationId,
        message: 'JSON validation started',
        status: 'pending'
      });
    } catch (error) {
      console.error('JSON validation error:', error);
      res.status(500).json({
        error: 'Internal server error during JSON validation'
      });
    }
  });

  // Tesseract to Unstructured Converter endpoint
  app.post('/api/tesseract-convert', upload.single('tesseractFile'), async (req: any, res) => {
    try {
      console.log('Tesseract convert endpoint hit');
      
      if (!req.file) {
        console.log('No file provided');
        return res.status(400).json({ 
          success: false, 
          error: 'No Tesseract JSON file provided' 
        });
      }

      console.log('File received:', req.file.filename);
      const inputFilePath = req.file.path;
      const outputFilePath = path.join(path.dirname(inputFilePath), `converted-${req.file.filename}`);
      
      // Path to the Python converter script
      const converterScript = path.join(process.cwd(), 'tesseract_to_unstructured_hybrid.py');
      
      console.log('Converter script path:', converterScript);
      console.log('Input file path:', inputFilePath);
      console.log('Output file path:', outputFilePath);
      
      // Check if the converter script exists
      if (!fs.existsSync(converterScript)) {
        console.log('Converter script not found');
        return res.status(500).json({
          success: false,
          error: 'Tesseract converter script not found'
        });
      }

      // Execute the Python converter with positional arguments
      const pythonProcess = spawn('python', [
        converterScript,
        inputFilePath,
        outputFilePath
      ]);

      let stdout = '';
      let stderr = '';

      pythonProcess.stdout.on('data', (data) => {
        stdout += data.toString();
        console.log('Python stdout:', data.toString());
      });

      pythonProcess.stderr.on('data', (data) => {
        stderr += data.toString();
        console.log('Python stderr:', data.toString());
      });

      pythonProcess.on('close', (code) => {
        console.log('Python process closed with code:', code);
        console.log('stdout:', stdout);
        console.log('stderr:', stderr);
        
        // Clean up input file
        if (fs.existsSync(inputFilePath)) {
          fs.unlinkSync(inputFilePath);
        }

        if (code !== 0) {
          console.error('Python script error:', stderr);
          return res.status(500).json({
            success: false,
            error: `Conversion failed: ${stderr || 'Unknown error'}`
          });
        }

        // Read the converted output
        if (fs.existsSync(outputFilePath)) {
          try {
            const convertedData = JSON.parse(fs.readFileSync(outputFilePath, 'utf8'));
            
            // Clean up output file
            fs.unlinkSync(outputFilePath);
            
            res.json({
              success: true,
              data: convertedData,
              message: 'Tesseract JSON successfully converted to unstructured format'
            });
          } catch (parseError) {
            console.error('JSON parse error:', parseError);
            res.status(500).json({
              success: false,
              error: 'Failed to parse converted JSON output'
            });
          }
        } else {
          console.log('Output file not found:', outputFilePath);
          res.status(500).json({
            success: false,
            error: 'Conversion completed but output file not found'
          });
        }
      });

      pythonProcess.on('error', (error) => {
        console.error('Failed to start Python process:', error);
        res.status(500).json({
          success: false,
          error: 'Failed to start conversion process'
        });
      });

    } catch (error) {
      console.error('Tesseract conversion error:', error);
      res.status(500).json({
        success: false,
        error: 'Internal server error during conversion'
      });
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

  // Get JSON validation status
  app.get('/api/validate-json/:id/status', async (req, res) => {
    try {
      const { id } = req.params;
      const status = await storage.getValidationStatus(id);
      
      if (!status) {
        return res.status(404).json({ error: 'JSON validation not found' });
      }

      res.json(status);
    } catch (error) {
      console.error('JSON validation status error:', error);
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

  // Get JSON validation result
  app.get('/api/validate-json/:id', async (req, res) => {
    try {
      const { id } = req.params;
      const result = await storage.getValidationResult(id);
      
      if (!result) {
        return res.status(404).json({ error: 'JSON validation not found' });
      }

      res.json(result);
    } catch (error) {
      console.error('JSON validation result error:', error);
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

async function processJsonValidation(validationId: string, sourceJsonPath: string, extractJsonPath: string) {
  try {
    console.log(`Starting JSON validation for ${validationId}`);
    
    await storage.updateValidationStatus(validationId, { status: 'processing' });
    
    // Read both JSON files
    const sourceJson = JSON.parse(fs.readFileSync(sourceJsonPath, 'utf8'));
    const extractJson = JSON.parse(fs.readFileSync(extractJsonPath, 'utf8'));
    
    // Extract top-level keys for later use in results
    const sourceTopKeys = Object.keys(sourceJson);
    const extractTopKeys = Object.keys(extractJson);
    
    // Enhanced intelligent comparison with multiple matching strategies
    let totalPossibleMatches = 0;
    let successfulMatches = 0;
    let contentQualityScore = 0;
    let totalComparisons = 0;
    
    // Advanced semantic key matching
    const findBestKeyMatch = (sourceKey: string, extractKeys: string[]): { key: string | null, score: number } => {
      const sourceKeyLower = sourceKey.toLowerCase().replace(/[_-]/g, '');
      let bestMatch = null;
      let bestScore = 0;
      
      for (const extractKey of extractKeys) {
        const extractKeyLower = extractKey.toLowerCase().replace(/[_-]/g, '');
        
        // Exact match (highest priority)
        if (sourceKeyLower === extractKeyLower) {
          return { key: extractKey, score: 1.0 };
        }
        
        // Substring matches
        if (sourceKeyLower.includes(extractKeyLower) || extractKeyLower.includes(sourceKeyLower)) {
          const score = Math.min(sourceKeyLower.length, extractKeyLower.length) / Math.max(sourceKeyLower.length, extractKeyLower.length);
          if (score > bestScore) {
            bestMatch = extractKey;
            bestScore = score * 0.9; // Slight penalty for substring
          }
        }
        
        // Word boundary matches (e.g., 'user_name' matches 'username')
        const sourceWords = sourceKeyLower.split(/[_-]/);
        const extractWords = extractKeyLower.split(/[_-]/);
        const commonWords = sourceWords.filter(word => extractWords.includes(word));
        if (commonWords.length > 0) {
          const score = commonWords.length / Math.max(sourceWords.length, extractWords.length);
          if (score > bestScore) {
            bestMatch = extractKey;
            bestScore = score * 0.8;
          }
        }
        
        // Partial character overlap
        let overlap = 0;
        const minLength = Math.min(sourceKeyLower.length, extractKeyLower.length);
        for (let i = 0; i < minLength; i++) {
          if (sourceKeyLower[i] === extractKeyLower[i]) overlap++;
          else break;
        }
        if (overlap >= 3) { // At least 3 character prefix match
          const score = overlap / Math.max(sourceKeyLower.length, extractKeyLower.length);
          if (score > bestScore && score > 0.4) {
            bestMatch = extractKey;
            bestScore = score * 0.7;
          }
        }
      }
      
      return { key: bestMatch, score: bestScore };
    };
    
    // Enhanced value comparison with type intelligence
    const compareValues = (val1: any, val2: any): number => {
      // Exact match
      if (val1 === val2) return 1.0;
      
      // Handle null/undefined gracefully
      if (val1 == null && val2 == null) return 1.0;
      if (val1 == null || val2 == null) return 0.1;
      
      const type1 = typeof val1;
      const type2 = typeof val2;
      
      // Same type comparisons
      if (type1 === type2) {
        if (type1 === 'string') {
          const str1 = String(val1).toLowerCase().trim();
          const str2 = String(val2).toLowerCase().trim();
          
          if (str1 === str2) return 0.98;
          if (str1.includes(str2) || str2.includes(str1)) {
            return 0.85 * (Math.min(str1.length, str2.length) / Math.max(str1.length, str2.length));
          }
          
          // Word-based comparison for text
          const words1 = str1.split(/\s+/).filter(w => w.length > 2);
          const words2 = str2.split(/\s+/).filter(w => w.length > 2);
          if (words1.length > 0 && words2.length > 0) {
            const commonWords = words1.filter(word => words2.includes(word));
            if (commonWords.length > 0) {
              return 0.7 * (commonWords.length / Math.max(words1.length, words2.length));
            }
          }
          
          // Character similarity for short strings
          if (str1.length <= 20 && str2.length <= 20) {
            let common = 0;
            const minLen = Math.min(str1.length, str2.length);
            for (let i = 0; i < minLen; i++) {
              if (str1[i] === str2[i]) common++;
            }
            return common / Math.max(str1.length, str2.length) * 0.6;
          }
          
          return 0.2; // Some credit for both being strings
        }
        
        if (type1 === 'number') {
          const diff = Math.abs(Number(val1) - Number(val2));
          const avg = (Math.abs(Number(val1)) + Math.abs(Number(val2))) / 2;
          if (avg === 0) return diff === 0 ? 1.0 : 0.3;
          const similarity = Math.max(0, 1 - (diff / avg));
          return similarity > 0.8 ? similarity : similarity * 0.8;
        }
        
        if (type1 === 'boolean') return 0.4; // Both booleans, different values
        
        if (type1 === 'object') {
          if (Array.isArray(val1) && Array.isArray(val2)) {
            if (val1.length === 0 && val2.length === 0) return 1.0;
            if (val1.length === 0 || val2.length === 0) return 0.2;
            
            // Compare array lengths and some elements
            const lengthSimilarity = Math.min(val1.length, val2.length) / Math.max(val1.length, val2.length);
            let elementSimilarity = 0;
            const samplesToCheck = Math.min(3, val1.length, val2.length);
            
            for (let i = 0; i < samplesToCheck; i++) {
              elementSimilarity += compareValues(val1[i], val2[i]);
            }
            elementSimilarity /= samplesToCheck;
            
            return (lengthSimilarity * 0.3 + elementSimilarity * 0.7) * 0.9;
          }
          
          // Object comparison (limited depth)
          if (val1 && val2 && !Array.isArray(val1) && !Array.isArray(val2)) {
            const keys1 = Object.keys(val1);
            const keys2 = Object.keys(val2);
            if (keys1.length === 0 && keys2.length === 0) return 1.0;
            if (keys1.length === 0 || keys2.length === 0) return 0.2;
            
            const commonKeys = keys1.filter(k => keys2.includes(k));
            const structuralSim = commonKeys.length / Math.max(keys1.length, keys2.length);
            
            let valueSim = 0;
            for (const key of commonKeys.slice(0, 5)) { // Limit to prevent deep recursion
              valueSim += compareValues(val1[key], val2[key]);
            }
            valueSim = commonKeys.length > 0 ? valueSim / Math.min(commonKeys.length, 5) : 0;
            
            return (structuralSim * 0.4 + valueSim * 0.6) * 0.8;
          }
        }
      }
      
      // Cross-type comparisons
      if ((type1 === 'string' && type2 === 'number') || (type1 === 'number' && type2 === 'string')) {
        const str = type1 === 'string' ? String(val1) : String(val2);
        const num = type1 === 'number' ? Number(val1) : Number(val2);
        if (!isNaN(Number(str)) && Number(str) === num) return 0.9;
        return 0.1;
      }
      
      // Convert to strings as last resort
      const str1 = String(val1).toLowerCase();
      const str2 = String(val2).toLowerCase();
      if (str1 === str2) return 0.7;
      if (str1.includes(str2) || str2.includes(str1)) return 0.5;
      
      return 0.05; // Minimal credit for having values
    };
    
    // Multi-level analysis function
    const analyzeLevel = (sourceObj: any, extractObj: any, level: number = 0, maxLevel: number = 3): { matches: number, total: number, contentScore: number, comparisons: number } => {
      if (level > maxLevel || !sourceObj || !extractObj) {
        return { matches: 0, total: 0, contentScore: 0, comparisons: 0 };
      }
      
      let levelMatches = 0;
      let levelTotal = 0;
      let levelContentScore = 0;
      let levelComparisons = 0;
      
      const sourceKeys = Object.keys(sourceObj);
      const extractKeys = Object.keys(extractObj);
      const usedExtractKeys = new Set<string>();
      
      for (const sourceKey of sourceKeys) {
        levelTotal++;
        
        // Find best matching key
        const availableExtractKeys = extractKeys.filter(k => !usedExtractKeys.has(k));
        const { key: bestMatchKey, score: keyScore } = findBestKeyMatch(sourceKey, availableExtractKeys);
        
        if (bestMatchKey && keyScore > 0.3) {
          usedExtractKeys.add(bestMatchKey);
          levelMatches += keyScore;
          
          // Compare values
          const valueScore = compareValues(sourceObj[sourceKey], extractObj[bestMatchKey]);
          levelContentScore += valueScore * keyScore; // Weight by key match quality
          levelComparisons++;
          
          // Recurse into nested objects
          if (level < maxLevel && 
              sourceObj[sourceKey] && 
              extractObj[bestMatchKey] && 
              typeof sourceObj[sourceKey] === 'object' && 
              typeof extractObj[bestMatchKey] === 'object' && 
              !Array.isArray(sourceObj[sourceKey]) && 
              !Array.isArray(extractObj[bestMatchKey])) {
            
            const nestedResult = analyzeLevel(
              sourceObj[sourceKey], 
              extractObj[bestMatchKey], 
              level + 1, 
              maxLevel
            );
            
            levelMatches += nestedResult.matches * 0.8; // Reduce weight for deeper levels
            levelTotal += nestedResult.total * 0.8;
            levelContentScore += nestedResult.contentScore * 0.8;
            levelComparisons += nestedResult.comparisons;
          }
        }
      }
      
      return {
        matches: levelMatches,
        total: levelTotal,
        contentScore: levelContentScore,
        comparisons: levelComparisons
      };
    };
    
    // Perform comprehensive analysis
    const analysisResult = analyzeLevel(sourceJson, extractJson, 0, 2);
    
    totalPossibleMatches = analysisResult.total;
    successfulMatches = analysisResult.matches;
    contentQualityScore = analysisResult.contentScore;
    totalComparisons = analysisResult.comparisons;
    
    // Calculate comprehensive metrics
    const structuralCoverage = totalPossibleMatches > 0 ? successfulMatches / totalPossibleMatches : 0;
    const contentQuality = totalComparisons > 0 ? contentQualityScore / totalComparisons : 0;
    
    // Calculate precision (how much of extract is useful)
    const extractAnalysis = analyzeLevel(extractJson, sourceJson, 0, 2);
    const precision = extractAnalysis.total > 0 ? extractAnalysis.matches / extractAnalysis.total : 0;
    
    // F1 Score for balanced evaluation
    const recall = structuralCoverage;
    const f1Score = (precision + recall) > 0 ? (2 * precision * recall) / (precision + recall) : 0;
    
    // Overall validation score combining multiple factors
    const overallScore = (
      structuralCoverage * 0.35 +  // How much structure is covered
      contentQuality * 0.35 +      // How well content matches
      f1Score * 0.30               // Balanced precision/recall
    );
    
    // Additional variables needed for results section
    const structuralSimilarity = structuralCoverage;
    const contentSimilarity = contentQuality;
    const coverage = structuralCoverage;
    const comparisons = totalComparisons;
    const topLevelSimilarity = sourceTopKeys.length > 0 ? 
      sourceTopKeys.filter(key => extractTopKeys.includes(key)).length / sourceTopKeys.length : 0;
    const topLevelMatches = sourceTopKeys.filter(key => extractTopKeys.includes(key)).length;
    
    // Create lightweight results
    const matchedKeys = sourceTopKeys.filter(key => 
      extractTopKeys.some(eKey => 
        key.toLowerCase() === eKey.toLowerCase() ||
        key.toLowerCase().includes(eKey.toLowerCase()) ||
        eKey.toLowerCase().includes(key.toLowerCase())
      )
    );
    
    const unmatchedSource = sourceTopKeys.filter(key => !matchedKeys.includes(key));
    const unmatchedExtract = extractTopKeys.filter(key => 
      !sourceTopKeys.some(sKey => 
        key.toLowerCase() === sKey.toLowerCase() ||
        key.toLowerCase().includes(sKey.toLowerCase()) ||
        sKey.toLowerCase().includes(key.toLowerCase())
      )
    );
    
    const result = {
      metrics: {
        coverage: structuralCoverage * 100, // Keep as percentage
        validationScore: overallScore, // 0-1 scale
        similarity: contentQuality, // 0-1 scale
        ocrConfidence: 1.0, // 0-1 scale
        // JSON-specific fields
        jsonMatchScore: overallScore, // 0-1 scale
        structuralSimilarity: structuralCoverage, // 0-1 scale
        contentSimilarity: contentQuality, // 0-1 scale
        matchedFields: Math.round(successfulMatches),
        totalFields: Math.round(totalPossibleMatches),
        missingSections: Math.max(0, Math.round(totalPossibleMatches - successfulMatches)),
        extraSections: Math.max(0, Math.round(extractAnalysis.total - extractAnalysis.matches)),
        matchedSections: Math.round(successfulMatches),
        precision: precision, // 0-1 scale
        recall: recall, // 0-1 scale
        f1Score: f1Score, // 0-1 scale
        semanticSimilarity: structuralCoverage, // 0-1 scale
        // Document-specific fields (set to 0 for JSON validation)
        ocrWords: 0,
        extractedWords: 0,
        wordDifference: 0,
        totalPages: 0,
        pagesWithText: 0,
        avgWordsPerPage: 0
      },
      detailed_results: {
        matchedKeys: matchedKeys.slice(0, 20),
        unmatchedSourceKeys: unmatchedSource.slice(0, 15),
        unmatchedExtractKeys: unmatchedExtract.slice(0, 15),
        structuralMatch: `${(structuralSimilarity * 100).toFixed(1)}%`,
        contentMatch: `${(contentSimilarity * 100).toFixed(1)}%`,
        overallScore: `${(overallScore * 100).toFixed(1)}%`,
        totalComparisons: comparisons,
        topLevelStructure: `${(topLevelSimilarity * 100).toFixed(1)}%`,
        memoryOptimized: true
      },
      missingContent: unmatchedSource.slice(0, 10).map(key => ({
        text: key,
        position: 'JSON field',
        severity: 'medium' as const
      })),
      extraContent: unmatchedExtract.slice(0, 10).map(key => ({
        text: key,
        position: 'JSON field',
        severity: 'low' as const
      })),
      recommendations: [
        `Top-level structure: ${(topLevelSimilarity * 100).toFixed(1)}% field alignment`,
        `Overall structural similarity: ${(structuralSimilarity * 100).toFixed(1)}%`,
        `Content matching: ${(contentSimilarity * 100).toFixed(1)}% with type-aware comparison`,
        `Field coverage: ${(coverage * 100).toFixed(1)}% of source fields found`,
        `Data precision: ${(precision * 100).toFixed(1)}% of extract fields relevant`,
        `Total field comparisons: ${comparisons} (memory optimized)`,
        `Matched top-level fields: ${Math.round(topLevelMatches)} of ${sourceTopKeys.length}`,
        overallScore > 0.7 ? 'Excellent JSON structure alignment!' : 
        overallScore > 0.5 ? 'Good structural compatibility detected' : 
        'Consider reviewing field mapping for better alignment'
      ]
    };
    
    await storage.updateValidationResult(validationId, result);
    await storage.updateValidationStatus(validationId, { status: 'completed' });
    
  } catch (error) {
    console.error(`JSON validation failed for ${validationId}:`, error);
    await storage.updateValidationStatus(validationId, {
      status: 'failed',
      error: error instanceof Error ? error.message : 'Unknown error occurred'
    });
  }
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
