import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { 
  ChartLine, 
  Download, 
  Percent, 
  Star, 
  Equal, 
  Eye 
} from "lucide-react";

interface ValidationMetricsProps {
  result: any;
  validationId: string;
}

export function ValidationMetrics({ result, validationId }: ValidationMetricsProps) {
  const { metrics } = result;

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
    if (type === 'coverage') {
      if (score >= 90) return 'text-emerald-900 bg-emerald-500';
      if (score >= 70) return 'text-blue-900 bg-blue-500';
      return 'text-red-900 bg-red-500';
    } else {
      if (score >= 0.9) return 'text-emerald-900 bg-emerald-500';
      if (score >= 0.7) return 'text-blue-900 bg-blue-500';
      return 'text-red-900 bg-red-500';
    }
  };

  const getScorePercentage = (score: number, type: 'coverage' | 'validation' | 'similarity' | 'confidence') => {
    if (type === 'coverage') return score;
    return score * 100;
  };

  return (
    <Card className="bg-white shadow-lg border border-slate-200 p-6 mb-8">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-slate-900 flex items-center">
          <ChartLine className="text-primary mr-2" />
          Validation Metrics
        </h3>
        <Button
          onClick={handleDownloadReport}
          className="bg-emerald-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-emerald-700 transition-colors flex items-center space-x-2"
        >
          <Download className="h-4 w-4" />
          <span>Download Report</span>
        </Button>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
        <div className="metric-card bg-gradient-to-r from-emerald-50 to-emerald-100 border border-emerald-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-emerald-700">Coverage</p>
              <p className="text-2xl font-bold text-emerald-900">{metrics.coverage}%</p>
            </div>
            <Percent className="text-emerald-500 text-xl" />
          </div>
          <div className="mt-2">
            <div className="w-full bg-emerald-200 rounded-full h-2">
              <div 
                className={`${getScoreColor(metrics.coverage, 'coverage')} rounded-full h-2 transition-all duration-300`}
                style={{ width: `${metrics.coverage}%` }}
              />
            </div>
          </div>
        </div>
        
        <div className="metric-card bg-gradient-to-r from-blue-50 to-blue-100 border border-blue-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-blue-700">Validation Score</p>
              <p className="text-2xl font-bold text-blue-900">{metrics.validationScore}</p>
            </div>
            <Star className="text-blue-500 text-xl" />
          </div>
          <div className="mt-2">
            <div className="w-full bg-blue-200 rounded-full h-2">
              <div 
                className={`${getScoreColor(metrics.validationScore, 'validation')} rounded-full h-2 transition-all duration-300`}
                style={{ width: `${getScorePercentage(metrics.validationScore, 'validation')}%` }}
              />
            </div>
          </div>
        </div>
        
        <div className="metric-card bg-gradient-to-r from-purple-50 to-purple-100 border border-purple-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-purple-700">Similarity</p>
              <p className="text-2xl font-bold text-purple-900">{metrics.similarity}</p>
            </div>
            <Equal className="text-purple-500 text-xl" />
          </div>
          <div className="mt-2">
            <div className="w-full bg-purple-200 rounded-full h-2">
              <div 
                className={`${getScoreColor(metrics.similarity, 'similarity')} rounded-full h-2 transition-all duration-300`}
                style={{ width: `${getScorePercentage(metrics.similarity, 'similarity')}%` }}
              />
            </div>
          </div>
        </div>
        
        <div className="metric-card bg-gradient-to-r from-amber-50 to-amber-100 border border-amber-200 rounded-lg p-4 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-amber-700">OCR Confidence</p>
              <p className="text-2xl font-bold text-amber-900">{metrics.ocrConfidence}</p>
            </div>
            <Eye className="text-amber-500 text-xl" />
          </div>
          <div className="mt-2">
            <div className="w-full bg-amber-200 rounded-full h-2">
              <div 
                className={`${getScoreColor(metrics.ocrConfidence, 'confidence')} rounded-full h-2 transition-all duration-300`}
                style={{ width: `${getScorePercentage(metrics.ocrConfidence, 'confidence')}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-slate-50 rounded-lg p-4">
          <h4 className="text-sm font-medium text-slate-700 mb-2">Word Count Analysis</h4>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">OCR Words</span>
              <span className="text-sm font-medium text-slate-900">{metrics.ocrWords.toLocaleString()}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">Extracted Words</span>
              <span className="text-sm font-medium text-slate-900">{metrics.extractedWords.toLocaleString()}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-600">Difference</span>
              <span className={`text-sm font-medium ${metrics.wordDifference < 0 ? 'text-red-600' : 'text-green-600'}`}>
                {metrics.wordDifference > 0 ? '+' : ''}{metrics.wordDifference}
              </span>
            </div>
          </div>
        </div>
        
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
      </div>
    </Card>
  );
}
