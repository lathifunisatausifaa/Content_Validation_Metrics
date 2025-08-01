import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FileUpload } from "@/components/file-upload";
import { ValidationMetrics } from "@/components/validation-metrics";
import { DetailedResults } from "@/components/detailed-results";
import { ProcessingStatus } from "@/components/processing-status";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useToast } from "@/hooks/use-toast";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Play, RotateCcw, FileText, Upload } from "lucide-react";
import type { ValidationResult } from '@/types/validation';

export default function JsonValidation() {
  const [tesseractJsonFile, setTesseractJsonFile] = useState<File | null>(null);
  const [unstructuredJsonFile, setUnstructuredJsonFile] = useState<File | null>(null);
  const [validationId, setValidationId] = useState<string | null>(null);
  const { toast } = useToast();

  const { data: status } = useQuery({
    queryKey: ['/api/validate-json', validationId, 'status'],
    enabled: !!validationId,
    refetchInterval: (query) => {
      const data = query.state.data as any;
      // Keep polling while processing
      if (data?.status === 'processing') return 2000;
      // Stop polling when completed or failed
      return false;
    },
  });

  const { data: result } = useQuery<ValidationResult>({
    queryKey: ['/api/validate-json', validationId],
    enabled: !!validationId && status?.status === 'completed',
    staleTime: Infinity, // Cache the results
    onSuccess: (data) => {
      console.log('Result data received:', data);
    },
    onError: (error) => {
      console.error('Result query error:', error);
    }
  });

  // Add debugging for result
  console.log('Current result:', result);
  console.log('Current status:', status);

  const handleValidation = () => {
    if (!tesseractJsonFile || !unstructuredJsonFile) {
      toast({
        title: "Missing Files",
        description: "Please upload both Tesseract JSON and Unstructured JSON files before starting validation.",
        variant: "destructive",
      });
      return;
    }

    const formData = new FormData();
    formData.append('sourceFile', tesseractJsonFile);
    formData.append('extractFile', unstructuredJsonFile);
    formData.append('sourceType', 'file');
    
    console.log('Starting JSON validation request...');
    console.log('Source file:', tesseractJsonFile.name);
    console.log('Extract file:', unstructuredJsonFile.name);
    
    fetch('/api/validate-json', {
      method: 'POST',
      body: formData,
    })
    .then(async response => {
      console.log('Response status:', response.status);
      console.log('Response headers:', response.headers);
      
      if (!response.ok) {
        const errorText = await response.text();
        console.error('HTTP Error Response:', errorText);
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      // Check if response is JSON
      const contentType = response.headers.get('content-type');
      if (!contentType || !contentType.includes('application/json')) {
        const responseText = await response.text();
        console.error('Non-JSON Response:', responseText);
        throw new Error('Server returned non-JSON response. The endpoint may not exist or server needs restart.');
      }

      return response.json();
    })
    .then(data => {
      console.log('Validation response:', data);
      setValidationId(data.id);
      // Don't invalidate queries here - let the polling handle it naturally
      toast({
        title: "Validation Started",
        description: "Your JSON files are being compared. This may take a few minutes.",
      });
    })
    .catch(error => {
      console.error('Validation error:', error);
      toast({
        title: "Validation Failed", 
        description: error.message || "An error occurred while starting validation.",
        variant: "destructive",
      });
    });
  };

  const handleReset = () => {
    setTesseractJsonFile(null);
    setUnstructuredJsonFile(null);
    setValidationId(null);
    queryClient.removeQueries({ queryKey: ['/api/validate-json'] });
  };

  return (
    <div className="bg-slate-50 min-h-screen">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <FileText className="text-primary text-2xl" />
                <h1 className="text-2xl font-bold text-slate-900">JSON Validation Metrics</h1>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleReset}
                disabled={status?.status === 'processing'}
              >
                <RotateCcw className="h-4 w-4 mr-2" />
                Reset
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left Column - File Upload */}
          <div className="space-y-6">
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center space-x-2 mb-4">
                  <Upload className="h-5 w-5 text-blue-600" />
                  <h2 className="text-lg font-semibold">Upload JSON Files</h2>
                </div>
                <p className="text-sm text-slate-600 mb-6">
                  Upload your Tesseract-formatted JSON and Unstructured.io JSON files to compare and get validation metrics.
                </p>

                <div className="space-y-4">
                  <div>
                    <FileUpload
                      title="Tesseract-Formatted JSON"
                      description="Upload your Tesseract JSON output file"
                      acceptedTypes={["JSON"]}
                      file={tesseractJsonFile}
                      onFileChange={setTesseractJsonFile}
                      accept=".json,application/json"
                    />
                    {tesseractJsonFile && (
                      <p className="text-xs text-slate-500 mt-1">
                        Selected: {tesseractJsonFile.name} ({(tesseractJsonFile.size / 1024).toFixed(1)} KB)
                      </p>
                    )}
                  </div>

                  <div>
                    <FileUpload
                      title="Unstructured.io JSON"
                      description="Upload your Unstructured.io JSON output file"
                      acceptedTypes={["JSON"]}
                      file={unstructuredJsonFile}
                      onFileChange={setUnstructuredJsonFile}
                      accept=".json,application/json"
                    />
                    {unstructuredJsonFile && (
                      <p className="text-xs text-slate-500 mt-1">
                        Selected: {unstructuredJsonFile.name} ({(unstructuredJsonFile.size / 1024).toFixed(1)} KB)
                      </p>
                    )}
                  </div>
                </div>

                <Button
                  onClick={handleValidation}
                  disabled={!tesseractJsonFile || !unstructuredJsonFile || status?.status === 'processing'}
                  className="w-full mt-6"
                  size="lg"
                >
                  <Play className="h-4 w-4 mr-2" />
                  Start JSON Validation
                </Button>
              </CardContent>
            </Card>

            {/* Instructions */}
            <Card>
              <CardContent className="p-6">
                <h3 className="text-lg font-semibold mb-3">How to Use</h3>
                <ol className="list-decimal list-inside space-y-2 text-sm text-slate-600">
                  <li>Upload your Tesseract-formatted JSON file (output from tesseract converter)</li>
                  <li>Upload your Unstructured.io JSON file for comparison</li>
                  <li>Click "Start JSON Validation" to begin the comparison</li>
                  <li>Review the validation metrics and detailed results</li>
                </ol>
              </CardContent>
            </Card>
          </div>

          {/* Right Column - Results */}
          <div className="space-y-6">
            {status?.status === 'processing' && (
              <ProcessingStatus 
                status="Processing your JSON files..."
                details="Comparing content and calculating validation metrics"
              />
            )}

            {status?.status === 'completed' && (
              <div>
                {result ? (
                  <>
                    <ValidationMetrics metrics={result.metrics} mode="json" />
                    <DetailedResults 
                      results={result.detailed_results}
                      extractFilePath={result.extract_file_path}
                    />
                  </>
                ) : (
                  <Card>
                    <CardContent className="p-6">
                      <div className="text-center text-yellow-600">
                        <p>Validation completed but no results available.</p>
                        <p className="text-sm mt-2">Check server logs for processing details.</p>
                      </div>
                    </CardContent>
                  </Card>
                )}
              </div>
            )}

            {status?.status === 'error' && (
              <Card>
                <CardContent className="p-6">
                  <div className="text-center">
                    <div className="text-red-500 text-lg font-semibold mb-2">
                      Validation Failed
                    </div>
                    <p className="text-slate-600">
                      {status.error || 'An error occurred during validation. Please try again.'}
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}

            {!validationId && (
              <Card>
                <CardContent className="p-6">
                  <div className="text-center text-slate-500">
                    <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                    <p>Upload your JSON files and start validation to see results here.</p>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
