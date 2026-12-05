// frontend/src/api.ts
import axios from 'axios';

// Single source of truth for the backend URL (override with VITE_API_URL in frontend/.env)
export const API_BASE_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api';

export interface Contract {
  id: string;
  filename: string;
  status: 'INDEXING' | 'READY' | 'FAILED';
  created_at: string;
}

export interface ClauseRisk {
  clauseHeading: string;
  pageNumber: number;
  severity: 'critical' | 'high' | 'medium' | 'low';
  issue: string;
  recommendation: string;
  originalText: string;
}

export interface ContractAnalysis {
  overallRisk: 'critical' | 'high' | 'medium' | 'low';
  summary: string;
  missingClauses: string[];
  clauseRisks: ClauseRisk[];
}

export const contractApi = {
  // Upload a contract PDF to the FastAPI server
  uploadContract: async (file: File): Promise<{ contractId: string; status: string }> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await axios.post(`${API_BASE_URL}/upload`, formData);
    return response.data;
  },

  // Fetch the list of all uploaded documents
  getContracts: async (): Promise<Contract[]> => {
    const response = await axios.get(`${API_BASE_URL}/contracts`);
    return response.data;
  },

  // Retrieves the pre-computed automated risk breakdown matrix from MySQL
  getAnalysis: async (contractId: string): Promise<ContractAnalysis | null> => {
    const response = await axios.get(`${API_BASE_URL}/contracts/${contractId}/analysis`);
    return response.data.analysis;
  }
};