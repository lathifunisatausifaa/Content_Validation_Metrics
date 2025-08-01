import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Upload, FileText, Download, Loader2 } from "lucide-react";
import { useToast } from "@/hooks/use-toast";

export default function TesseractConverter() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [outputJson, setOutputJson] = useState<string>("");
  const { toast } = useToast();

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      if (file.type === "application/json" || file.name.endsWith('.json')) {
        setSelectedFile(file);
        setOutputJson(""); // Clear previous output
      } else {
        toast({
          title: "Invalid file type",
          description: "Please select a JSON file from Tesseract output.",
          variant: "destructive",
        });
      }
    }
  };

  const handleConvert = async () => {
    if (!selectedFile) {
      toast({
        title: "No file selected",
        description: "Please select a Tesseract JSON file to convert.",
        variant: "destructive",
      });
      return;
    }

    setIsProcessing(true);
    
    try {
      const formData = new FormData();
      formData.append('tesseractFile', selectedFile);

      const response = await fetch('/api/tesseract-convert', {
        method: 'POST',
        body: formData,
      });

      // Check if response is ok first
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
        throw new Error('Server returned non-JSON response. Check server logs.');
      }

      const result = await response.json();
      
      if (result.success) {
        setOutputJson(JSON.stringify(result.data, null, 2));
        toast({
          title: "Conversion successful",
          description: "Tesseract JSON has been converted to unstructured format.",
        });
      } else {
        throw new Error(result.error || 'Conversion failed');
      }
    } catch (error) {
      console.error('Conversion error:', error);
      toast({
        title: "Conversion failed",
        description: error instanceof Error ? error.message : "An unexpected error occurred.",
        variant: "destructive",
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const handleDownload = () => {
    if (!outputJson) return;

    const blob = new Blob([outputJson], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `converted-${selectedFile?.name || 'output'}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleClear = () => {
    setSelectedFile(null);
    setOutputJson("");
    // Reset file input
    const fileInput = document.getElementById('tesseract-file') as HTMLInputElement;
    if (fileInput) fileInput.value = '';
  };

  return (
    <div className="container mx-auto p-6 max-w-6xl">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Tesseract to Unstructured Converter
        </h1>
        <p className="text-gray-600">
          Convert Tesseract JSON output to structured unstructured.io format for better document processing.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Section */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="h-5 w-5" />
              Input
            </CardTitle>
            <CardDescription>
              Upload your Tesseract JSON output file to convert
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="tesseract-file">Tesseract JSON File</Label>
              <Input
                id="tesseract-file"
                type="file"
                accept=".json,application/json"
                onChange={handleFileSelect}
                className="mt-1"
              />
            </div>
            
            {selectedFile && (
              <div className="p-3 bg-blue-50 rounded-lg border border-blue-200">
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-blue-600" />
                  <span className="text-sm font-medium text-blue-800">
                    {selectedFile.name}
                  </span>
                </div>
                <p className="text-xs text-blue-600 mt-1">
                  Size: {(selectedFile.size / 1024).toFixed(1)} KB
                </p>
              </div>
            )}

            <div className="flex gap-2">
              <Button 
                onClick={handleConvert} 
                disabled={!selectedFile || isProcessing}
                className="flex-1"
              >
                {isProcessing ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Converting...
                  </>
                ) : (
                  <>
                    <FileText className="h-4 w-4 mr-2" />
                    Convert
                  </>
                )}
              </Button>
              <Button 
                variant="outline" 
                onClick={handleClear}
                disabled={isProcessing}
              >
                Clear
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Output Section */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5" />
              Output
            </CardTitle>
            <CardDescription>
              Converted unstructured format JSON
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="output-json">Converted JSON</Label>
              <Textarea
                id="output-json"
                value={outputJson}
                readOnly
                placeholder="Converted JSON will appear here..."
                className="mt-1 font-mono text-sm min-h-[300px]"
              />
            </div>
            
            {outputJson && (
              <Button 
                onClick={handleDownload}
                variant="outline"
                className="w-full"
              >
                <Download className="h-4 w-4 mr-2" />
                Download JSON
              </Button>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Instructions */}
      <Card className="mt-6">
        <CardHeader>
          <CardTitle>How to Use</CardTitle>
        </CardHeader>
        <CardContent>
          <ol className="list-decimal list-inside space-y-2 text-sm text-gray-600">
            <li>Upload a JSON file generated by Tesseract OCR output</li>
            <li>Click "Convert" to process the file using the hybrid converter</li>
            <li>Review the converted unstructured format in the output section</li>
            <li>Download the converted JSON file for further use</li>
          </ol>
        </CardContent>
      </Card>
    </div>
  );
}
