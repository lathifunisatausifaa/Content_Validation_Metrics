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
    totalSections?: number;
    matchedSections?: number;
    jsonMatchScore?: number;
    structuralSimilarity?: number;
    contentSimilarity?: number;
    matchedFields?: number;
    totalFields?: number;
  };
  mode?: 'json' | 'document';
}

export function ValidationMetrics({ metrics, mode = 'document' }: MetricsProps) {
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

  const handleDownloadReport = async () => {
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

  return (
    <Card className="bg-white shadow-lg border border-slate-200 p-6 mb-8">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-slate-900 flex items-center">
          <ChartLine className="text-primary mr-2" />
          {mode === 'json' ? 'JSON Comparison Metrics' : 'Validation Metrics'}
        </h3>
        <Button
          onClick={handleDownloadReport}
          className="bg-emerald-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-emerald-700 transition-colors flex items-center space-x-2"
        >
          <Download className="h-4 w-4" />
          <span>Download Report</span>
        </Button>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {/* Coverage Metric */}
        <div className="metric-card bg-gradient-to-r from-emerald-50 to-emerald-100 border border-emerald-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-sm font-medium text-emerald-700">
                {mode === 'json' ? 'Field Coverage' : 'Coverage'}
              </p>
              <p className="text-2xl font-bold text-emerald-900">{formatPercent(metrics.coverage)}</p>
            </div>
            <Percent className="text-emerald-500 text-xl" />
          </div>
          <div className="w-full bg-emerald-200 rounded-full h-2.5">
            <div 
              className={`${getScoreColor(metrics.coverage, 'coverage')} rounded-full h-2.5 transition-all duration-500 ease-out`}
              style={{ width: `${getScorePercentage(metrics.coverage)}%` }}
            />
          </div>
        </div>
        
        {/* Validation Score */}
        <div className="metric-card bg-gradient-to-r from-blue-50 to-blue-100 border border-blue-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-sm font-medium text-blue-700">
                {mode === 'json' ? 'Overall Score' : 'Validation Score'}
              </p>
              <p className="text-2xl font-bold text-blue-900">{formatPercent(metrics.validationScore)}</p>
            </div>
            <Star className="text-blue-500 text-xl" />
          </div>
          <div className="w-full bg-blue-200 rounded-full h-2.5">
            <div 
              className={`${getScoreColor(metrics.validationScore, 'validation')} rounded-full h-2.5 transition-all duration-500 ease-out`}
              style={{ width: `${getScorePercentage(metrics.validationScore)}` }}
            />
          </div>
        </div>
        
        {/* Similarity */}
        <div className="metric-card bg-gradient-to-r from-purple-50 to-purple-100 border border-purple-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-sm font-medium text-purple-700">
                {mode === 'json' ? 'Content Match' : 'Similarity'}
              </p>
              <p className="text-2xl font-bold text-purple-900">{formatPercent(metrics.similarity)}</p>
            </div>
            <Equal className="text-purple-500 text-xl" />
          </div>
          <div className="w-full bg-purple-200 rounded-full h-2.5">
            <div 
              className={`${getScoreColor(metrics.similarity, 'similarity')} rounded-full h-2.5 transition-all duration-500 ease-out`}
              style={{ width: `${getScorePercentage(metrics.similarity)}` }}
            />
          </div>
        </div>
        
        {/* Fourth metric - conditional based on mode */}
        {mode === 'json' ? (
          <div className="metric-card bg-gradient-to-r from-indigo-50 to-indigo-100 border border-indigo-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
            <div className="flex items-center justify-between mb-3">
              <div>
                <p className="text-sm font-medium text-indigo-700">Structure Match</p>
                <p className="text-2xl font-bold text-indigo-900">{formatPercent(metrics.structuralSimilarity)}</p>
              </div>
              <FileText className="text-indigo-500 text-xl" />
            </div>
            <div className="w-full bg-indigo-200 rounded-full h-2.5">
              <div 
                className={`${getScoreColor(metrics.structuralSimilarity, 'confidence')} rounded-full h-2.5 transition-all duration-500 ease-out`}
                style={{ width: `${getScorePercentage(metrics.structuralSimilarity)}%` }}
              />
            </div>
          </div>
        ) : (
          <div className="metric-card bg-gradient-to-r from-amber-50 to-amber-100 border border-amber-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
            <div className="flex items-center justify-between mb-3">
              <div>
                <p className="text-sm font-medium text-amber-700">OCR Confidence</p>
                <p className="text-2xl font-bold text-amber-900">{formatPercent(metrics.ocrConfidence)}</p>
              </div>
              <Eye className="text-amber-500 text-xl" />
            </div>
            <div className="w-full bg-amber-200 rounded-full h-2.5">
              <div 
                className={`${getScoreColor(metrics.ocrConfidence, 'confidence')} rounded-full h-2.5 transition-all duration-500 ease-out`}
                style={{ width: `${getScorePercentage(metrics.ocrConfidence)}%` }}
              />
            </div>
          </div>
        )}
      </div>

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
                <span className="text-sm font-medium text-slate-900">{formatPercent(metrics.structuralSimilarity)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-600">Content Similarity</span>
                <span className="text-sm font-medium text-slate-900">{formatPercent(metrics.contentSimilarity)}</span>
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

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {mode === 'json' ? (
          <>
            <MetricCard
              title="Structure Match"
              value={formatPercent(metrics.structuralSimilarity)}
              icon="structure"
              color="blue"
            />
            <MetricCard
              title="Content Match"
              value={formatPercent(metrics.contentSimilarity)}
              icon="content"
              color="green"
            />
            <MetricCard
              title="Fields"
              value={`${formatNumber(metrics.matchedFields)} / ${formatNumber(metrics.totalFields)}`}
              subtitle={`Matched: ${formatPercent((metrics.matchedFields || 0) / (metrics.totalFields || 1) * 100)}`}
              icon="fields"
              color="purple"
            />
            <MetricCard
              title="Overall Score"
              value={formatPercent(metrics.jsonMatchScore)}
              icon="score"
              color="orange"
            />
          </>
        ) : (
          <>
            <MetricCard
              title="Coverage"
              value={formatPercent(metrics.coverage)}
              icon="coverage"
              color="blue"
            />
            <MetricCard
              title="Validation Score"
              value={formatPercent(metrics.validationScore)}
              icon="score"
              color="green"
            />
            <MetricCard
              title="Similarity"
              value={formatPercent(metrics.similarity)}
              icon="similarity"
              color="purple"
            />
            <MetricCard
              title="OCR Confidence"
              value={formatPercent(metrics.ocrConfidence)}
              icon="confidence"
              color="orange"
            />
          </>
        )}
      </div>

      {/* Detailed Metrics */}
      {mode === 'document' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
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

interface MetricCardProps {
  title: string;
  value: string;
  subtitle?: string;
  icon?: string;
  color?: 'blue' | 'green' | 'purple' | 'orange';
}

function MetricCard({ title, value, subtitle, icon, color = 'blue' }: MetricCardProps) {
  const colorClasses = {
    blue: 'bg-blue-50 text-blue-700',
    green: 'bg-green-50 text-green-700',
    purple: 'bg-purple-50 text-purple-700',
    orange: 'bg-orange-50 text-orange-700'
  };

  return (
    <div className={`p-4 rounded-lg ${colorClasses[color]}`}>
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-medium">{title}</h3>
        {icon && <span className="opacity-50">{icon}</span>}
      </div>
      <div className="text-2xl font-bold">{value}</div>
      {subtitle && (
        <div className="text-sm mt-1 opacity-75">{subtitle}</div>
      )}
    </div>
  );
}
