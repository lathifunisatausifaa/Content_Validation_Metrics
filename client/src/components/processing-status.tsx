import { Card, CardContent } from "@/components/ui/card";
import { CheckCircle, Loader2, Clock, Settings } from "lucide-react";

interface ProcessingStatusProps {
  status: any;
}

export function ProcessingStatus({ status }: ProcessingStatusProps) {
  const steps = [
    { id: 'ocr', label: 'OCR Text Extraction', completed: true },
    { id: 'comparison', label: 'Content Comparison', completed: status.progress >= 50 },
    { id: 'analysis', label: 'Validation Analysis', completed: status.progress >= 100 },
  ];

  const getStepIcon = (step: any) => {
    if (step.completed) {
      return <CheckCircle className="text-emerald-500" />;
    } else if (step.id === 'comparison' && status.progress < 50) {
      return <Loader2 className="text-primary animate-spin" />;
    } else if (step.id === 'analysis' && status.progress >= 50 && status.progress < 100) {
      return <Loader2 className="text-primary animate-spin" />;
    } else {
      return <Clock className="text-slate-400" />;
    }
  };

  const getStepStatus = (step: any) => {
    if (step.completed) {
      return { text: 'Completed', className: 'text-emerald-600 font-medium' };
    } else if (step.id === 'comparison' && status.progress < 50) {
      return { text: 'In Progress', className: 'text-primary font-medium' };
    } else if (step.id === 'analysis' && status.progress >= 50 && status.progress < 100) {
      return { text: 'In Progress', className: 'text-primary font-medium' };
    } else {
      return { text: 'Pending', className: 'text-slate-400' };
    }
  };

  return (
    <Card className="bg-white shadow-lg border border-slate-200">
      <CardContent className="p-6">
        <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center">
          <Settings className="text-primary mr-2 animate-spin" />
          Processing Status
        </h3>
        
        <div className="space-y-4">
          {steps.map((step) => {
            const stepStatus = getStepStatus(step);
            return (
              <div key={step.id} className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  {getStepIcon(step)}
                  <span className={`text-sm font-medium ${step.completed ? 'text-slate-700' : 'text-slate-400'}`}>
                    {step.label}
                  </span>
                </div>
                <span className={`text-sm ${stepStatus.className}`}>
                  {stepStatus.text}
                </span>
              </div>
            );
          })}
        </div>
        
        {/* Progress Bar */}
        <div className="mt-6">
          <div className="flex items-center justify-between text-sm text-slate-600 mb-2">
            <span>Overall Progress</span>
            <span>{status.progress}%</span>
          </div>
          <div className="w-full bg-slate-200 rounded-full h-2">
            <div 
              className="bg-primary rounded-full h-2 transition-all duration-300"
              style={{ width: `${status.progress}%` }}
            />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
