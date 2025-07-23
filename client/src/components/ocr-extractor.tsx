import { useState } from "react";
import { Button } from "@/components/ui/button";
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

  const handleDownload = () => {
    if (!extractFile) return;
    window.location.href = `/uploads/${extractFile}`;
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
            <h2 className="text-xl font-bold mb-4">OCR PDF Extractor</h2>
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
              <div className="mb-4">
                <h3 className="font-semibold mb-2">Metrics</h3>
                <ul className="text-sm grid grid-cols-2 gap-x-4 gap-y-1">
                  {Object.entries(metrics).map(([key, value]) => (
                    <li key={key} className="flex justify-between">
                      <span className="text-slate-600">{key}</span>
                      <span className="font-mono">{String(value)}</span>
                    </li>
                  ))}
                </ul>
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