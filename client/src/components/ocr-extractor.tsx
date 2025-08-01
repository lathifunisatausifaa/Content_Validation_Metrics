import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

export default function OcrExtractor() {
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [extract, setExtract] = useState<string>("");
  const [metrics, setMetrics] = useState<any>(null);
  const [extractFile, setExtractFile] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showExtractedChunks, setShowExtractedChunks] = useState(false);
  const [extractedChunks, setExtractedChunks] = useState<string[]>([]);
  const [viewLoading, setViewLoading] = useState(false);
  const [viewError, setViewError] = useState<string | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setPdfFile(e.target.files[0]);
      setExtract("");
      setMetrics(null);
      setExtractFile("");
      setError(null);
      setShowExtractedChunks(false);
      setExtractedChunks([]);
      setViewError(null);
    }
  };

  const handleExtract = async () => {
    if (!pdfFile) return;
    setLoading(true);
    setError(null);
    setExtract("");
    setMetrics(null);
    setExtractFile("");
    setShowExtractedChunks(false);
    setExtractedChunks([]);
    setViewError(null);
    try {
      const formData = new FormData();
      formData.append("pdf", pdfFile);
      const res = await fetch("/api/ocr-extract", {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Extraction failed");
      setExtract(data.text);
      setMetrics(data.metrics);
      setExtractFile(data.extractFile);
    } catch (err: any) {
      setError(err.message || "Extraction failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!extractFile) return;
    try {
      const response = await fetch(`/uploads/${extractFile}`);
      if (!response.ok) throw new Error('Failed to download file');
      
      const jsonData = await response.json();
      
      // Create a clean filename
      const cleanFileName = extractFile.replace(/^.*-/, '').replace('.json', '') + '-extracted-content.json';
      
      const blob = new Blob([JSON.stringify(jsonData, null, 2)], { 
        type: 'application/json' 
      });
      
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = cleanFileName;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Download failed:', error);
      setError('Failed to download file');
    }
  };

  const handleViewExtractedFile = async () => {
    if (!extractFile) return;
    setViewLoading(true);
    setViewError(null);
    setShowExtractedChunks(false);
    setExtractedChunks([]);
    try {
      const res = await fetch(`/uploads/${extractFile}`);
      if (!res.ok) throw new Error("Failed to fetch extracted file");
      const data = await res.json();
      // Try to split content into chunks (by double newlines or paragraphs)
      let content = data.content || data.text || "";
      let chunks = content.split(/\n\n|\r\n\r\n/).map((c: string) => c.trim()).filter((c: string) => c.length > 0);
      if (chunks.length === 0 && content) chunks = [content];
      setExtractedChunks(chunks);
      setShowExtractedChunks(true);
    } catch (err: any) {
      setViewError(err.message || "Failed to fetch extracted file");
    } finally {
      setViewLoading(false);
    }
  };

  return (
    <div className="bg-slate-50 min-h-screen pb-16">
      <div className="max-w-3xl mx-auto px-4 py-10">
        <Card>
          <CardContent className="pt-6 pb-8">
            <h2 className="text-xl font-bold mb-2">OCR PDF Extractor</h2>
            <p className="text-sm mb-4 text-muted-foreground italic">Upload the PDF and get the extracted text from tesseract in JSON.</p>
            <div className="mb-4">
              <input
                type="file"
                accept=".pdf"
                onChange={handleFileChange}
                className="block w-full text-sm text-slate-700 file:mr-4 file:py-2 file:px-4 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
              />
            </div>
            <Button
              onClick={handleExtract}
              disabled={!pdfFile || loading}
              className="mb-4"
            >
              {loading ? "Extracting..." : "Extract OCR"}
            </Button>
            {error && (
              <div className="text-red-600 mb-4">{error}</div>
            )}
            {metrics && (
              <div className="mt-6 space-y-4">
                <div className="bg-gray-50 rounded-lg p-6">
                  <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                    <Badge variant="secondary">Validation Metrics</Badge>
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    {/* Primary Metrics */}
                    <div className="bg-white rounded-lg p-4 shadow-sm border-l-4 border-blue-500">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Coverage</div>
                      <div className="text-2xl font-bold text-blue-600">{metrics.coverage || 0}%</div>
                    </div>
                    <div className="bg-white rounded-lg p-4 shadow-sm border-l-4 border-green-500">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Validation Score</div>
                      <div className="text-2xl font-bold text-green-600">{metrics.validationScore || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-4 shadow-sm border-l-4 border-purple-500">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Similarity</div>
                      <div className="text-2xl font-bold text-purple-600">{metrics.similarity || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-4 shadow-sm border-l-4 border-orange-500">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">OCR Confidence</div>
                      <div className="text-2xl font-bold text-orange-600">{metrics.ocrConfidence || 0}</div>
                    </div>
                  </div>
                  
                  {/* Secondary Metrics */}
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">OCR Words</div>
                      <div className="text-lg font-semibold text-gray-900">{metrics.ocrWords || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Extracted Words</div>
                      <div className="text-lg font-semibold text-gray-900">{metrics.extractedWords || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Total Pages</div>
                      <div className="text-lg font-semibold text-gray-900">{metrics.totalPages || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Pages with Text</div>
                      <div className="text-lg font-semibold text-gray-900">{metrics.pagesWithText || 0}</div>
                    </div>
                  </div>
                  
                  {/* Additional Metrics */}
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Avg Words/Page</div>
                      <div className="text-lg font-semibold text-gray-900">{metrics.avgWordsPerPage || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Missing Sections</div>
                      <div className="text-lg font-semibold text-red-600">{metrics.missingSections || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Extra Sections</div>
                      <div className="text-lg font-semibold text-yellow-600">{metrics.extraSections || 0}</div>
                    </div>
                    <div className="bg-white rounded-lg p-3 shadow-sm">
                      <div className="text-xs text-gray-500 uppercase tracking-wide">Word Difference</div>
                      <div className="text-lg font-semibold text-gray-900">{metrics.wordDifference || 0}</div>
                    </div>
                  </div>
                </div>
                <div className="flex gap-4 mt-4">
                  <Button variant="outline" onClick={handleDownload} disabled={!extractFile}>
                    Download Extract File
                  </Button>
                  <Button variant="secondary" onClick={handleViewExtractedFile} disabled={!extractFile || viewLoading}>
                    {viewLoading ? "Loading..." : "View Extracted File"}
                  </Button>
                </div>
                {viewError && <div className="text-red-600 mt-2">{viewError}</div>}
              </div>
            )}
            {showExtractedChunks && extractedChunks.length > 0 && (
              <div className="mb-4 mt-4">
                <h3 className="font-semibold mb-2">Extracted File Content (Chunks)</h3>
                <div className="bg-slate-100 rounded p-3 max-h-64 overflow-auto whitespace-pre-wrap text-sm border border-slate-200">
                  {extractedChunks.map((chunk, idx) => (
                    <div key={idx} className="mb-3 pb-2 border-b border-slate-200 last:border-b-0 last:mb-0 last:pb-0">
                      <span className="font-bold text-slate-500">Chunk {idx + 1}:</span>
                      <div>{chunk}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
} 