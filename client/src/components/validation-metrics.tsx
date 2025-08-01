import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { 
  ChartLine, 
  Download, 
  Percent, 
  Star, 
  Equal, 
  Eye, 
  FileText
} from "lucide-react";

interface Metrics {
  coverage?: number;
  validationScore?: number;
  similarity?: number;
  ocrConfidence?: number;
  ocrWords?: number;
  extractedWords?: number;
  wordDifference?: number;
  totalPages?: number;
  pagesWithText?: number;
  avgWordsPerPage?: number;
  missingSections?: number;
  extraSections?: number;
  matchedSections?: number;
  structuralSimilarity?: number;
  contentSimilarity?: number;
  jsonMatchScore?: number;
  matchedFields?: number;
  totalFields?: number;
}

interface MetricsProps {
  metrics?: {
    coverage: number;
    validationScore: number;
    similarity: number;
    ocrConfidence: number;
    ocrWords?: number;
    extractedWords?: number;
    wordDifference?: number;
    totalPages?: number;
    pagesWithText?: number;
    avgWordsPerPage?: number;
    missingSections?: number;
    extraSections?: number;
    matchedSections?: number;
    totalSections?: number;
    jsonMatchScore?: number;
    structuralSimilarity?: number;
    contentSimilarity?: number;
    matchedFields?: number;
    totalFields?: number;
  };
  mode?: 'json' | 'document';
  validationId?: string;
}

export function ValidationMetrics({ metrics, mode = 'document', validationId }: MetricsProps) {
  // Early return with placeholder if metrics is undefined
  if (!metrics) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center text-slate-500">
            <p>No metrics data available</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  // Safe formatting helpers
  const formatNumber = (value?: number) => {
    return value?.toLocaleString() ?? '0';
  };

  const formatPercent = (value?: number) => {
    if (typeof value !== 'number') return '0%';
    return `${value.toLocaleString(undefined, { maximumFractionDigits: 1 })}%`;
  };

  const formatDecimal = (value?: number) => {
    if (typeof value !== 'number') return '0.0';
    return value.toFixed(1);
  };

  const handleDownloadReport = async () => {
    if (!validationId) return;
    
    try {
      const response = await fetch(`/api/validate/${validationId}/report`);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `validation-report-${validationId}.json`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Failed to download report:', error);
    }
  };

  const getScoreColor = (score: number, type: 'coverage' | 'validation' | 'similarity' | 'confidence') => {
    const normalizedScore = typeof score === 'number' ? score : 0;
    if (normalizedScore >= 80) return 'bg-emerald-500';
    if (normalizedScore >= 60) return 'bg-blue-500';
    if (normalizedScore >= 40) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  const getScorePercentage = (score: number) => {
    const normalizedScore = typeof score === 'number' ? Math.max(0, Math.min(100, score)) : 0;
    return normalizedScore;
  };

  // Normalize metrics based on mode
  const getNormalizedMetrics = () => {
    if (mode === 'json') {
      // For JSON: coverage as percentage, others as 0-1 scale
      return {
        coverage: metrics.coverage || 0,
        validationScore: metrics.validationScore || 0,
        similarity: metrics.similarity || 0,
        structuralSimilarity: metrics.structuralSimilarity || 0,
        contentSimilarity: metrics.contentSimilarity || 0,
        jsonMatchScore: metrics.jsonMatchScore || 0,
        // Add missing properties for TypeScript
        ocrConfidence: 0,
        totalPages: 0,
        pagesWithText: 0,
        avgWordsPerPage: 0,
        missingSections: metrics.missingSections || 0,
        extraSections: metrics.extraSections || 0,
        matchedSections: metrics.matchedSections || 0
      };
    } else {
      // For document: coverage as percentage, others as 0-1 scale
      return {
        coverage: metrics.coverage || 0,
        validationScore: metrics.validationScore || 0,
        similarity: metrics.similarity || 0,
        ocrConfidence: metrics.ocrConfidence || 0,
        // Add missing properties for TypeScript
        structuralSimilarity: 0,
        contentSimilarity: 0,
        jsonMatchScore: 0,
        totalPages: metrics.totalPages || 0,
        pagesWithText: metrics.pagesWithText || 0,
        avgWordsPerPage: metrics.avgWordsPerPage || 0,
        missingSections: metrics.missingSections || 0,
        extraSections: metrics.extraSections || 0,
        matchedSections: metrics.matchedSections || 0
      };
    }
  };

  const normalizedMetrics = getNormalizedMetrics();

  return (
    <Card className="bg-white shadow-lg border border-slate-200 p-6 mb-8">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-slate-900 flex items-center">
          <ChartLine className="text-primary mr-2" />
          {mode === 'json' ? 'JSON Comparison Metrics' : 'Validation Metrics'}
        </h3>
        {validationId && (
          <Button
            onClick={handleDownloadReport}
            className="bg-emerald-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-emerald-700 transition-colors flex items-center space-x-2"
          >
            <Download className="h-4 w-4" />
            <span>Download Report</span>
          </Button>
        )}
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {/* Coverage Metric - Always as percentage */}
        <div className="metric-card bg-gradient-to-r from-emerald-50 to-emerald-100 border border-emerald-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-sm font-medium text-emerald-700">
                {mode === 'json' ? 'Field Coverage' : 'Coverage'}
              </p>
              <p className="text-2xl font-bold text-emerald-900">{formatPercent(normalizedMetrics.coverage)}</p>
            </div>
            <Percent className="text-emerald-500 text-xl" />
          </div>
          <div className="w-full bg-emerald-200 rounded-full h-2.5">
            <div 
              className={`${getScoreColor(normalizedMetrics.coverage, 'coverage')} rounded-full h-2.5 transition-all duration-500 ease-out`}
              style={{ width: `${getScorePercentage(normalizedMetrics.coverage)}%` }}
            />
          </div>
        </div>
        
        {/* Validation Score - As 0-1 scale */}
        <div className="metric-card bg-gradient-to-r from-blue-50 to-blue-100 border border-blue-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-sm font-medium text-blue-700">
                {mode === 'json' ? 'Overall Score' : 'Validation Score'}
              </p>
              <p className="text-2xl font-bold text-blue-900">{formatDecimal(normalizedMetrics.validationScore)}</p>
            </div>
            <Star className="text-blue-500 text-xl" />
          </div>
          <div className="w-full bg-blue-200 rounded-full h-2.5">
            <div 
              className={`${getScoreColor(normalizedMetrics.validationScore * 100, 'validation')} rounded-full h-2.5 transition-all duration-500 ease-out`}
              style={{ width: `${getScorePercentage(normalizedMetrics.validationScore * 100)}%` }}
            />
          </div>
        </div>
        
        {/* Similarity - As 0-1 scale */}
        <div className="metric-card bg-gradient-to-r from-purple-50 to-purple-100 border border-purple-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-sm font-medium text-purple-700">
                {mode === 'json' ? 'Content Match' : 'Similarity'}
              </p>
              <p className="text-2xl font-bold text-purple-900">{formatDecimal(normalizedMetrics.similarity)}</p>
            </div>
            <Equal className="text-purple-500 text-xl" />
          </div>
          <div className="w-full bg-purple-200 rounded-full h-2.5">
            <div 
              className={`${getScoreColor(normalizedMetrics.similarity * 100, 'similarity')} rounded-full h-2.5 transition-all duration-500 ease-out`}
              style={{ width: `${getScorePercentage(normalizedMetrics.similarity * 100)}%` }}
            />
          </div>
        </div>
        
        {/* Fourth metric - conditional based on mode */}
        {mode === 'json' ? (
          <div className="metric-card bg-gradient-to-r from-indigo-50 to-indigo-100 border border-indigo-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
            <div className="flex items-center justify-between mb-3">
              <div>
                <p className="text-sm font-medium text-indigo-700">Structure Match</p>
                <p className="text-2xl font-bold text-indigo-900">{formatDecimal(normalizedMetrics.structuralSimilarity)}</p>
              </div>
              <FileText className="text-indigo-500 text-xl" />
            </div>
            <div className="w-full bg-indigo-200 rounded-full h-2.5">
              <div 
                className={`${getScoreColor(normalizedMetrics.structuralSimilarity * 100, 'confidence')} rounded-full h-2.5 transition-all duration-500 ease-out`}
                style={{ width: `${getScorePercentage(normalizedMetrics.structuralSimilarity * 100)}%` }}
              />
            </div>
          </div>
        ) : (
          <div className="metric-card bg-gradient-to-r from-amber-50 to-amber-100 border border-amber-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
            <div className="flex items-center justify-between mb-3">
              <div>
                <p className="text-sm font-medium text-amber-700">OCR Confidence</p>
                <p className="text-2xl font-bold text-amber-900">{formatDecimal(normalizedMetrics.ocrConfidence)}</p>
              </div>
              <Eye className="text-amber-500 text-xl" />
            </div>
            <div className="w-full bg-amber-200 rounded-full h-2.5">
              <div 
                className={`${getScoreColor(normalizedMetrics.ocrConfidence * 100, 'confidence')} rounded-full h-2.5 transition-all duration-500 ease-out`}
                style={{ width: `${getScorePercentage(normalizedMetrics.ocrConfidence * 100)}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Additional Analysis Sections */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {mode === 'document' && (metrics.ocrWords !== undefined || metrics.extractedWords !== undefined) && (
          <div className="bg-slate-50 rounded-lg p-4">
            <h4 className="text-sm font-medium text-slate-700 mb-2">Word Count Analysis</h4>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">OCR Words</span>
                <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.ocrWords)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Extracted Words</span>
                <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.extractedWords)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Difference</span>
                <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.wordDifference)}</span>
              </div>
            </div>
          </div>
        )}

        {mode === 'json' && (
          <div className="bg-slate-50 rounded-lg p-4">
            <h4 className="text-sm font-medium text-slate-700 mb-2">JSON Structure Analysis</h4>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Structural Similarity</span>
                <span className="text-sm font-medium text-slate-900">{formatDecimal(normalizedMetrics.structuralSimilarity)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Content Similarity</span>
                <span className="text-sm font-medium text-slate-900">{formatDecimal(normalizedMetrics.contentSimilarity)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Matched Fields</span>
                <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.matchedFields)} / {formatNumber(metrics.totalFields)}</span>
              </div>
            </div>
          </div>
        )}
        
        {mode === 'document' && metrics.ocrConfidence !== undefined && (
          <div className="bg-slate-50 rounded-lg p-4">
            <h4 className="text-sm font-medium text-slate-700 mb-2">OCR Quality</h4>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Total Pages</span>
                <span className="text-sm font-medium text-slate-900">{metrics.totalPages}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Pages with Text</span>
                <span className="text-sm font-medium text-slate-900">{metrics.pagesWithText}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Avg Words/Page</span>
                <span className="text-sm font-medium text-slate-900">{metrics.avgWordsPerPage}</span>
              </div>
            </div>
          </div>
        )}
        
        {mode === 'document' && (
          <div className="bg-slate-50 rounded-lg p-4">
            <h4 className="text-sm font-medium text-slate-700 mb-2">Content Status</h4>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Missing Sections</span>
                <span className="text-sm font-medium text-red-600">{metrics.missingSections}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Extra Sections</span>
                <span className="text-sm font-medium text-amber-600">{metrics.extraSections}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Matched Sections</span>
                <span className="text-sm font-medium text-emerald-600">{metrics.matchedSections}</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Detailed Metrics - Only for document mode */}
      {mode === 'document' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-6">
          <div className="space-y-2">
            <h3 className="font-medium text-slate-900 mb-3">Word Statistics</h3>
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">OCR Words</span>
              <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.ocrWords)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">Extracted Words</span>
              <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.extractedWords)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">Difference</span>
              <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.wordDifference)}</span>
            </div>
          </div>
          <div className="space-y-2">
            <h3 className="font-medium text-slate-900 mb-3">Section Analysis</h3>
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">Total Sections</span>
              <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.totalSections)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">Matched Sections</span>
              <span className="text-sm font-medium text-slate-900">{formatNumber(metrics.matchedSections)}</span>
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}
