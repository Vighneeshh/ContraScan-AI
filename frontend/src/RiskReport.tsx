// frontend/src/RiskReport.tsx
import React from 'react';
import type { ContractAnalysis } from './api';
import { ShieldAlert, LifeBuoy } from 'lucide-react';

interface RiskReportProps {
  analysis: ContractAnalysis;
}

export const RiskReport: React.FC<RiskReportProps> = ({ analysis }) => {
  const getSeverityStyles = (severity: string) => {
    switch (severity) {
      case 'critical': return 'bg-red-50 border-red-200 text-red-800';
      case 'high': return 'bg-orange-50 border-orange-200 text-orange-800';
      case 'medium': return 'bg-yellow-50 border-yellow-200 text-yellow-800';
      default: return 'bg-blue-50 border-blue-200 text-blue-800';
    }
  };

  return (
    <div className="space-y-6">
      {/* Overview Block */}
      <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm flex items-start gap-4">
        <div className={`p-3 rounded-lg text-white ${analysis.overallRisk === 'critical' || analysis.overallRisk === 'high' ? 'bg-red-600' : 'bg-amber-500'}`}>
          <ShieldAlert className="h-6 w-6" />
        </div>
        <div>
          <h3 className="text-lg font-bold text-gray-900 capitalize">{analysis.overallRisk} Risk Profile Detected</h3>
          <p className="text-sm text-gray-600 mt-1">{analysis.summary}</p>
        </div>
      </div>

      {/* Missing Clauses Section */}
      {analysis.missingClauses && analysis.missingClauses.length > 0 && (
        <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
          <h4 className="text-sm font-semibold text-gray-900 mb-3 flex items-center gap-2">
            <LifeBuoy className="h-4 w-4 text-red-500" /> Absent Protective Clauses
          </h4>
          <div className="flex flex-wrap gap-2">
            {analysis.missingClauses.map((clause, idx) => (
              <span key={idx} className="inline-flex items-center rounded-md bg-red-50 px-2.5 py-1 text-xs font-medium text-red-700 border border-red-100">
                ⚠️ Missing {clause}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Flagged Vulnerability Lists */}
      <div className="space-y-3">
        <h4 className="text-sm font-semibold text-gray-900 px-1">Specific Clause Risks</h4>
        {analysis.clauseRisks && analysis.clauseRisks.map((risk, idx) => (
          <div key={idx} className={`border rounded-xl p-5 shadow-sm ${getSeverityStyles(risk.severity)}`}>
            <div className="flex items-center justify-between border-b pb-3 mb-3 border-inherit">
              <span className="font-semibold text-sm">{risk.clauseHeading} (Page {risk.pageNumber})</span>
              <span className="text-xs uppercase font-extrabold px-2.5 py-0.5 rounded-full border border-current">
                {risk.severity}
              </span>
            </div>
            <div className="space-y-2 text-sm">
              <p><strong>The Wording:</strong> <span className="italic">"{risk.originalText}"</span></p>
              <p><strong>The Core Issue:</strong> {risk.issue}</p>
              <p><strong>Actionable Advice:</strong> {risk.recommendation}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};