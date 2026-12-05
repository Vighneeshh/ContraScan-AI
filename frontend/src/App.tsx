// frontend/src/App.tsx
import { useEffect, useState } from 'react';
import { contractApi } from './api';
import type { Contract, ContractAnalysis } from './api';
import { UploadZone } from './UploadZone';
import { ChatPanel } from './ChatPanel';
import { RiskReport } from './RiskReport'; // Import our brand new component
import { FileText, ShieldAlert, Clock, CheckCircle, Loader2 } from 'lucide-react';

function App() {
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [activeContractId, setActiveContractId] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<ContractAnalysis | null>(null);
  const [loadingAnalysis, setLoadingAnalysis] = useState<boolean>(false);

  const fetchContracts = async () => {
    try {
      const data = await contractApi.getContracts();
      setContracts(data);
    } catch (error) {
      console.error('Error fetching contracts:', error);
    }
  };

  // Whenever a user switches contracts, fetch the corresponding risk audit profile
  useEffect(() => {
    if (!activeContractId) {
      setAnalysis(null);
      return;
    }

    let cancelled = false;

    const fetchAnalysisData = async () => {
      try {
        setLoadingAnalysis(true);
        setAnalysis(null);
        const data = await contractApi.getAnalysis(activeContractId);
        if (!cancelled) {
          setAnalysis(data);
        }
      } catch (error) {
        console.error("Error fetching risk breakdown matrix:", error);
        if (!cancelled) {
          setAnalysis(null);
        }
      } finally {
        if (!cancelled) {
          setLoadingAnalysis(false);
        }
      }
    };

    fetchAnalysisData();
    return () => {
      cancelled = true;
    };
  }, [activeContractId]);

  useEffect(() => {
    fetchContracts();
    const interval = setInterval(fetchContracts, 4000);
    return () => clearInterval(interval);
  }, []);

  const getStatusBadge = (status: Contract['status']) => {
    switch (status) {
      case 'INDEXING':
        return <span className="inline-flex items-center gap-1 text-xs font-medium bg-amber-50 text-amber-700 px-2.5 py-1 rounded-full border border-amber-200"><Clock className="h-3 w-3 animate-pulse" /> Processing</span>;
      case 'READY':
        return <span className="inline-flex items-center gap-1 text-xs font-medium bg-emerald-50 text-emerald-700 px-2.5 py-1 rounded-full border border-emerald-200"><CheckCircle className="h-3 w-3" /> Ready</span>;
      default:
        return <span className="inline-flex items-center gap-1 text-xs font-medium bg-red-50 text-red-700 px-2.5 py-1 rounded-full border border-red-200"><ShieldAlert className="h-3 w-3" /> Failed</span>;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 py-10">
      <div className="max-w-6xl mx-auto px-4">
        
        {/* Header section */}
        <div className="flex items-center gap-3 mb-8">
          <div className="bg-blue-600 p-2.5 rounded-lg text-white">
            <FileText className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">ContraScan AI</h1>
            <p className="text-sm text-gray-500">Automated legal clause extraction and RAG reviewer workspace</p>
          </div>
        </div>

        {/* Top Split Area */}
        <div className="mb-10">
          <UploadZone onUploadSuccess={fetchContracts} />
        </div>

        {/* Inventory list block */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden mb-8">
          <div className="px-6 py-4 border-b border-gray-100 bg-gray-50/50">
            <h2 className="font-semibold text-gray-800">Your Documents</h2>
          </div>
          
          {contracts.length === 0 ? (
            <div className="p-8 text-center text-gray-500 text-sm">
              No contracts uploaded yet. Drop your first document above to kick off the RAG analysis.
            </div>
          ) : (
            <div className="divide-y divide-gray-100">
              {contracts.map((doc) => (
                <div 
                  key={doc.id} 
                  onClick={() => doc.status === 'READY' && setActiveContractId(doc.id)}
                  title={doc.status === 'READY' ? undefined : doc.status === 'INDEXING' ? 'Still processing…' : 'Processing failed'}
                  className={`p-4 px-6 flex items-center justify-between transition-colors ${
                    doc.status === 'READY' ? 'hover:bg-gray-50 cursor-pointer' : 'cursor-not-allowed opacity-75'
                  } ${
                    activeContractId === doc.id ? 'bg-blue-50/70 border-l-4 border-blue-600' : ''
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div className="p-2 bg-gray-100 rounded-lg text-gray-600">
                      <FileText className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="font-medium text-sm text-gray-900">{doc.filename}</p>
                      <p className="text-xs text-gray-400">ID: {doc.id.slice(0, 8)}...</p>
                    </div>
                  </div>
                  <div>
                    {getStatusBadge(doc.status)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Dynamic Interactive Split Workspace Section */}
        {activeContractId && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-start animate-fade-in">
            {/* Left Side: Audit Matrix Report */}
            <div>
              {loadingAnalysis ? (
                <div className="bg-white border border-gray-200 rounded-xl p-12 flex flex-col items-center justify-center text-gray-500 text-sm">
                  <Loader2 className="h-8 w-8 text-blue-600 animate-spin mb-3" />
                  Compiling AI risk audit report...
                </div>
              ) : (
                analysis && <RiskReport analysis={analysis} />
              )}
            </div>

            {/* Right Side: RAG Streaming Assistant */}
            <div>
              <ChatPanel key={activeContractId} contractId={activeContractId} />
            </div>
          </div>
        )}

      </div>
    </div>
  );
}

export default App;