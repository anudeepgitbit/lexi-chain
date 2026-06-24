import api from './api';

export const docService = {
  async uploadDocuments(files) {
    const formData = new FormData();
    files.forEach((file) => formData.append('files', file));
    const res = await api.post('/api/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },

  async listDocuments() {
    const res = await api.get('/api/documents/');
    return res.data;
  },

  async getDocument(docId) {
    const res = await api.get(`/api/documents/${docId}`);
    return res.data;
  },

  async deleteDocument(docId) {
    await api.delete(`/api/documents/${docId}`);
  },
};
