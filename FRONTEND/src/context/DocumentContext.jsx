import { createContext, useContext, useReducer, useCallback } from 'react';
import { docService } from '../services/docService';

const DocumentContext = createContext(null);

const initialState = {
  documents: [],
  selectedDoc: null,
  isLoading: false,
  error: null,
};

function docReducer(state, action) {
  switch (action.type) {
    case 'SET_LOADING':
      return { ...state, isLoading: true, error: null };
    case 'SET_DOCUMENTS':
      return { ...state, documents: action.payload, isLoading: false };
    case 'ADD_DOCUMENTS':
      return { ...state, documents: [...state.documents, ...action.payload], isLoading: false };
    case 'REMOVE_DOCUMENT':
      return { ...state, documents: state.documents.filter((d) => d.id !== action.payload), isLoading: false };
    case 'UPDATE_DOCUMENT':
      return {
        ...state,
        documents: state.documents.map((d) => (d.id === action.payload.id ? action.payload : d)),
      };
    case 'SELECT_DOCUMENT':
      return { ...state, selectedDoc: action.payload };
    case 'SET_ERROR':
      return { ...state, error: action.payload, isLoading: false };
    default:
      return state;
  }
}

export function DocumentProvider({ children }) {
  const [state, dispatch] = useReducer(docReducer, initialState);

  const fetchDocuments = useCallback(async () => {
    dispatch({ type: 'SET_LOADING' });
    try {
      const data = await docService.listDocuments();
      dispatch({ type: 'SET_DOCUMENTS', payload: data.documents });
    } catch (err) {
      dispatch({ type: 'SET_ERROR', payload: err.message });
    }
  }, []);

  const uploadDocuments = useCallback(async (files) => {
    dispatch({ type: 'SET_LOADING' });
    try {
      const docs = await docService.uploadDocuments(files);
      dispatch({ type: 'ADD_DOCUMENTS', payload: docs });
      return docs;
    } catch (err) {
      dispatch({ type: 'SET_ERROR', payload: err.response?.data?.detail || err.message });
      throw err;
    }
  }, []);

  const deleteDocument = useCallback(async (docId) => {
    try {
      await docService.deleteDocument(docId);
      dispatch({ type: 'REMOVE_DOCUMENT', payload: docId });
    } catch (err) {
      dispatch({ type: 'SET_ERROR', payload: err.message });
    }
  }, []);

  const selectDocument = useCallback((doc) => {
    dispatch({ type: 'SELECT_DOCUMENT', payload: doc });
  }, []);

  const refreshDocument = useCallback(async (docId) => {
    try {
      const doc = await docService.getDocument(docId);
      dispatch({ type: 'UPDATE_DOCUMENT', payload: doc });
      return doc;
    } catch {
      return null;
    }
  }, []);

  return (
    <DocumentContext.Provider
      value={{ ...state, fetchDocuments, uploadDocuments, deleteDocument, selectDocument, refreshDocument }}
    >
      {children}
    </DocumentContext.Provider>
  );
}

export function useDocuments() {
  const context = useContext(DocumentContext);
  if (!context) throw new Error('useDocuments must be used within DocumentProvider');
  return context;
}
