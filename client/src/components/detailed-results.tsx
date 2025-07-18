import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { 
  AlertTriangle, 
  PlusCircle, 
  Lightbulb, 
  ExpandIcon,
  Info,
  CheckCircle
} from "lucide-react";

interface DetailedResultsProps {
  result: any;
}

export function DetailedResults({ result }: DetailedResultsProps) {
  const { missingContent, extraContent, recommendations } = result;

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'high':
        return 'bg-red-50 border-red-200 text-red-800';
      case 'medium':
        return 'bg-amber-50 border-amber-200 text-amber-800';
      case 'low':
        return 'bg-yellow-50 border-yellow-200 text-yellow-800';
      default:
        return 'bg-gray-50 border-gray-200 text-gray-800';
    }
  };

  const getSeverityBadgeColor = (severity: string) => {
    switch (severity) {
      case 'high':
        return 'px-2 py-1 bg-red-200 text-red-800 rounded text-xs font-medium';
      case 'medium':
        return 'px-2 py-1 bg-amber-200 text-amber-800 rounded text-xs font-medium';
      case 'low':
        return 'px-2 py-1 bg-yellow-200 text-yellow-800 rounded text-xs font-medium';
      default:
        return 'px-2 py-1 bg-gray-200 text-gray-800 rounded text-xs font-medium';
    }
  };

  const getRecommendationIcon = (index: number) => {
    if (index === 0) return <Info className="text-blue-500 mt-1" />;
    if (index === 1) return <CheckCircle className="text-green-500 mt-1" />;
    return <AlertTriangle className="text-amber-500 mt-1" />;
  };

  const getRecommendationStyle = (index: number) => {
    if (index === 0) return 'bg-blue-50 border-blue-200';
    if (index === 1) return 'bg-green-50 border-green-200';
    return 'bg-amber-50 border-amber-200';
  };

  return (
    <div className="space-y-6">
      {/* Missing Content Section */}
      {missingContent && missingContent.length > 0 && (
        <Card className="bg-white shadow-lg border border-slate-200">
          <CardContent className="p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center">
              <AlertTriangle className="text-red-500 mr-2" />
              Missing Content
              <span className="ml-2 px-2 py-1 bg-red-100 text-red-800 rounded-full text-xs font-medium">
                {missingContent.length} sections
              </span>
            </h3>
            
            <div className="space-y-4">
              {missingContent.map((item: any, index: number) => (
                <div key={index} className={`border rounded-lg p-4 ${getSeverityColor(item.severity)}`}>
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex items-center space-x-2">
                      <span className={getSeverityBadgeColor(item.severity)}>
                        {item.severity.charAt(0).toUpperCase() + item.severity.slice(1)} Severity
                      </span>
                      <span className="text-sm text-slate-600">{item.position}</span>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-slate-400 hover:text-slate-600 transition-colors"
                    >
                      <ExpandIcon className="h-4 w-4" />
                    </Button>
                  </div>
                  <p className="text-sm text-slate-700 line-clamp-3">
                    {item.text}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Extra Content Section */}
      {extraContent && extraContent.length > 0 && (
        <Card className="bg-white shadow-lg border border-slate-200">
          <CardContent className="p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center">
              <PlusCircle className="text-amber-500 mr-2" />
              Extra Content
              <span className="ml-2 px-2 py-1 bg-amber-100 text-amber-800 rounded-full text-xs font-medium">
                {extraContent.length} sections
              </span>
            </h3>
            
            <div className="space-y-4">
              {extraContent.map((item: any, index: number) => (
                <div key={index} className={`border rounded-lg p-4 ${getSeverityColor(item.severity)}`}>
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex items-center space-x-2">
                      <span className={getSeverityBadgeColor(item.severity)}>
                        {item.severity.charAt(0).toUpperCase() + item.severity.slice(1)} Severity
                      </span>
                      <span className="text-sm text-slate-600">{item.position}</span>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-slate-400 hover:text-slate-600 transition-colors"
                    >
                      <ExpandIcon className="h-4 w-4" />
                    </Button>
                  </div>
                  <p className="text-sm text-slate-700 line-clamp-3">
                    {item.text}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Recommendations Section */}
      {recommendations && recommendations.length > 0 && (
        <Card className="bg-white shadow-lg border border-slate-200">
          <CardContent className="p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center">
              <Lightbulb className="text-yellow-500 mr-2" />
              Recommendations
            </h3>
            
            <div className="space-y-3">
              {recommendations.map((recommendation: string, index: number) => (
                <div key={index} className={`flex items-start space-x-3 p-3 border rounded-lg ${getRecommendationStyle(index)}`}>
                  {getRecommendationIcon(index)}
                  <p className="text-sm text-slate-700">
                    {recommendation}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
