import { useState } from "react";
import Home from "@/pages/home";
import { queryClient } from "./lib/queryClient";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import OcrExtractor from "@/components/ocr-extractor";

function App() {
  const [tab, setTab] = useState<'ocr' | 'compare'>('ocr');
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <Toaster />
        <nav className="bg-white shadow-sm border-b border-slate-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center space-x-8 h-16">
              <button
                className={`text-lg font-medium px-3 py-2 rounded transition-colors ${tab === 'ocr' ? 'bg-blue-100 text-blue-700' : 'text-slate-700 hover:bg-slate-100'}`}
                onClick={() => setTab('ocr')}
              >
                OCR Extractor
              </button>
              <button
                className={`text-lg font-medium px-3 py-2 rounded transition-colors ${tab === 'compare' ? 'bg-blue-100 text-blue-700' : 'text-slate-700 hover:bg-slate-100'}`}
                onClick={() => setTab('compare')}
              >
                Content Comparison
              </button>
            </div>
          </div>
        </nav>
        {tab === 'ocr' ? <OcrExtractor /> : <Home />}
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;
