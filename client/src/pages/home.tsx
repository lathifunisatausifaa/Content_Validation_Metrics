import React, { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { FileUpload } from "@/components/file-upload";
import { ValidationMetrics } from "@/components/validation-metrics";
import { DetailedResults } from "@/components/detailed-results";
import { ProcessingStatus } from "@/components/processing-status";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useToast } from "@/hooks/use-toast";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Play, RotateCcw, FileText, HelpCircle, Settings } from "lucide-react";

interface ValidationResult {
  metrics: {
    coverage: number;
    validationScore: number;
    similarity: number;
    ocrConfidence: number;
    wordDifference?: number;
    totalSections?: number;
    matchedSections?: number;
    // Add JSON specific metrics
    jsonMatchScore?: number;
    structuralSimilarity?: number;
    contentSimilarity?: number;
    matchedFields?: number;
    totalFields?: number;
  };
}

interface ValidationStatus {
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress?: number;
  currentStep?: string;
  error?: string;
}

export default function Home() { 
  const [sourceFile, setSourceFile] = useState<File | null>(null);
  const [extractFile, setExtractFile] = useState<File | null>(null);
  const [validationId, setValidationId] = useState<string | null>(null);
  const [url, setUrl] = useState("");
  const [sourceType, setSourceType] = useState<"file"|"url"|"json">("file");
  const { toast } = useToast();

  const startValidation = useMutation({
    mutationFn: async ({ sourceFile, extractFile }: { sourceFile: File; extractFile: File }) => {
      const formData = new FormData();
      formData.append('sourceFile', sourceFile);
      formData.append('extractFile', extractFile);
      
      const response = await apiRequest('POST', '/api/validate', formData);
      return response.json();
    },
    onSuccess: (data) => {
      setValidationId(data.id);
      toast({
        title: "Validation Started",
        description: "Your files are being processed. This may take a few minutes.",
      });
    },
    onError: (error) => {
      toast({
        title: "Validation Failed",
        description: error.message || "An error occurred while starting validation.",
        variant: "destructive",
      });
    },
  });

  const { data: status } = useQuery<ValidationStatus>({
    queryKey: [sourceType === 'json' ? '/api/validate-json' : '/api/validate', validationId, 'status'],
    enabled: !!validationId,
    refetchInterval: (query) => {
      const data = query.state.data as ValidationStatus | undefined;
      // Only poll if processing
      if (data?.status === 'processing') return 2000;
      return false;
    }
  });

  // Handle status changes
  React.useEffect(() => {
    if (status?.status === 'completed') {
      queryClient.invalidateQueries({ 
        queryKey: [sourceType === 'json' ? '/api/validate-json' : '/api/validate', validationId],
        exact: true 
      });
    }
  }, [status?.status, validationId, queryClient]);

  const { data: result } = useQuery<ValidationResult>({
    queryKey: [sourceType === 'json' ? '/api/validate-json' : '/api/validate', validationId],
    enabled: !!validationId && status?.status === 'completed',
    staleTime: Infinity,
    gcTime: Infinity,
    refetchOnWindowFocus: false,
    retry: false
  });

  const handleValidation = () => {
    if (sourceType === 'json') {
      if (!sourceFile || !extractFile) {
        toast({
          title: "Missing Files",
          description: "Please upload both JSON files for comparison.",
          variant: "destructive",
        });
        return;
      }
      const formData = new FormData();
      formData.append('sourceFile', sourceFile);
      formData.append('extractFile', extractFile);
      formData.append('sourceType', 'json');
      formData.append('compareMode', 'json'); // Add this flag
    
      apiRequest('POST', '/api/validate-json', formData)
        .then(res => {
          if (!res.ok) throw new Error('Validation failed');
          return res.json();
        })
        .then(data => {
          setValidationId(data.id);
          // Use a different query key for JSON validation
          queryClient.invalidateQueries({ 
            queryKey: ['/api/validate-json', data.id, 'status'],
            exact: true 
          });
          toast({
            title: "JSON Validation Started",
            description: "Your JSON files are being compared. This may take a moment.",
          });
        })
        .catch(error => {
          toast({
            title: "Validation Failed", 
            description: error.message || "An error occurred while comparing JSON files.",
            variant: "destructive",
          });
        });
    } else {
      if (sourceType === 'file') {
        if (!sourceFile || !extractFile) {
          toast({
            title: "Missing Files",
            description: "Please upload both source file and extract file before starting validation.",
            variant: "destructive",
          });
          return;
        }
        const formData = new FormData();
        formData.append('sourceFile', sourceFile);
        formData.append('extractFile', extractFile);
        formData.append('sourceType', 'file');
        
        apiRequest('POST', '/api/validate', formData)
          .then(res => res.json())
          .then(data => {
            setValidationId(data.id);
            // Poll for status immediately
            queryClient.invalidateQueries({ queryKey: ['/api/validate', data.id, 'status'] });
            toast({
              title: "Validation Started",
              description: "Your files are being processed. This may take a few minutes.",
            });
          })
          .catch(error => {
            toast({
              title: "Validation Failed", 
              description: error.message || "An error occurred while starting validation.",
              variant: "destructive",
            });
          });
      } else {
        if (!url.trim() || !extractFile) {
          toast({
            title: "Missing Data",
            description: "Please enter a URL and upload the extract file before starting validation.",
            variant: "destructive",
          });
          return;
        }
        // Build FormData for URL + extractFile
        const formData = new FormData();
        formData.append('url', url);
        formData.append('sourceType', 'url');
        formData.append('extractFile', extractFile);
        apiRequest('POST', '/api/validate', formData)
          .then(res => res.json())
          .then(data => {
            setValidationId(data.id);
            toast({
              title: "Validation Started",
              description: "Your URL is being processed. This may take a few minutes.",
            });
          })
          .catch(error => {
            toast({
              title: "Validation Failed",
              description: error.message || "An error occurred while starting validation.",
              variant: "destructive",
            });
          });
      }
    }
  };

  const handleReset = () => {
    setSourceFile(null);
    setExtractFile(null);
    setValidationId(null);
    queryClient.removeQueries({ queryKey: ['/api/validate'] });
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
                <h1 className="text-2xl font-bold text-slate-900">Content Validation Tool</h1>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <button className="text-slate-600 hover:text-slate-900 transition-colors" title="Help">
                <HelpCircle className="text-xl" />
              </button>
              <button className="text-slate-600 hover:text-slate-900 transition-colors" title="Settings">
                <Settings className="text-xl" />
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Upload Section */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <div className="space-y-4">
            <div className="flex items-center space-x-4 mb-2">
              <label className="flex items-center space-x-2">
                <input 
                  type="radio" 
                  checked={sourceType === "file"} 
                  onChange={() => setSourceType("file")} 
                />
                <span>PDF/DOCX</span>
              </label>
              <label className="flex items-center space-x-2">
                <input 
                  type="radio" 
                  checked={sourceType === "json"} 
                  onChange={() => setSourceType("json")} 
                />
                <span>JSON Compare</span>
              </label>
              <label className="flex items-center space-x-2">
                <input 
                  type="radio" 
                  checked={sourceType === "url"} 
                  onChange={() => setSourceType("url")} 
                />
                <span>Web URL</span>
              </label>
            </div>
            {sourceType === "file" ? (
              <FileUpload
                title="PDF/DOCX File Upload"
                description="Drop your source PDF or DOCX file here"
                acceptedTypes={['PDF', 'DOCX']}
                file={sourceFile}
                onFileChange={setSourceFile}
                accept=".pdf,.docx"
              />
            ) : sourceType === "json" ? (
              <FileUpload
                title="Tesseract JSON File Upload"
                description="Drop your Tesseract JSON file here"
                acceptedTypes={['JSON']}
                file={sourceFile}
                onFileChange={setSourceFile}
                accept=".json"
              />
            ) : (
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Web URL</label>
                <input
                  type="text"
                  placeholder="Paste web URL here"
                  value={url}
                  onChange={e => setUrl(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
                />
              </div>
            )}
          </div>
          <div className="flex flex-col justify-end">
            <FileUpload
              title="Unstructured JSON File Upload"
              description="Drop your Unstructured JSON file here"
              acceptedTypes={['JSON']}
              file={extractFile}
              onFileChange={setExtractFile}
              accept=".json"
            />
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex justify-center space-x-4 mb-8">
          <Button
            onClick={handleValidation}
            disabled={
              (sourceType === 'file' && (!sourceFile || !extractFile)) ||
              (sourceType === 'json' && (!sourceFile || !extractFile)) ||
              (sourceType === 'url' && (!url.trim() || !extractFile)) ||
              startValidation.isPending
            }
            className="bg-primary text-white px-6 py-3 rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center space-x-2"
          >
            <Play className="h-4 w-4" />
            <span>
              {sourceType === 'json' ? 'Compare JSON' : 'Start Validation'}
            </span>
          </Button>
          <Button
            onClick={handleReset}
            variant="outline"
            className="bg-slate-200 text-slate-700 px-6 py-3 rounded-lg font-medium hover:bg-slate-300 transition-colors flex items-center space-x-2"
          >
            <RotateCcw className="h-4 w-4" />
            <span>Reset</span>
          </Button>
        </div>

        {/* Processing Status */}
        {status && status.status === 'processing' && (
          <div className="mb-8">
            <ProcessingStatus status={status} />
          </div>
        )}

        {/* Results Section */}
        {result && status?.status === 'completed' && (
          <div className="fade-in space-y-6">
            <ValidationMetrics 
              metrics={result?.metrics} // Make metrics optional
              mode={sourceType === 'json' ? 'json' : 'document'} 
              validationId={validationId || undefined}
            />
            <DetailedResults result={result} />
          </div>
        )}

        {/* Error State */}
        {status?.status === 'failed' && (
          <Card className="bg-red-50 border-red-200">
            <CardContent className="pt-6">
              <div className="text-center">
                <h3 className="text-lg font-semibold text-red-900 mb-2">Validation Failed</h3>
                <p className="text-red-700">{status.error || 'An unknown error occurred'}</p>
              </div>
            </CardContent>
          </Card>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-slate-200 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex flex-col md:flex-row justify-between items-center">
            <div className="flex items-center space-x-2 mb-4 md:mb-0">
              <FileText className="text-primary" />
              <span className="text-sm text-slate-600">© 2024 Content Validation Tool. All rights reserved.</span>
            </div>
            <div className="flex items-center space-x-6">
              <a href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors">Documentation</a>
              <a href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors">API Reference</a>
              <a href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors">Support</a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
