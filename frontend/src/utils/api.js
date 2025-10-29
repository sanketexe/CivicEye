import axios from 'axios'

const API_BASE_URL = 'http://localhost:8000/api/v1'

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor to handle token expiration
api.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('token')
      // Optionally redirect to login or refresh the page
      window.location.reload()
    }
    return Promise.reject(error)
  }
)

// API methods
export const apiClient = {
  // Auth endpoints
  login: (credentials) => api.post('/users/login', credentials),
  register: (userData) => api.post('/users/register', userData),
  getProfile: () => api.get('/users/profile'),
  updateProfile: (profileData) => api.put('/users/profile', profileData),

  // Complaint endpoints
  getComplaints: (params = {}) => api.get('/complaints/', { params }),
  createComplaint: (complaintData) => api.post('/complaints/', complaintData),
  getComplaint: (id) => api.get(`/complaints/${id}`),
  updateComplaint: (id, data) => api.put(`/complaints/${id}`, data),
  deleteComplaint: (id) => api.delete(`/complaints/${id}`),

  // File upload
  uploadFiles: (formData) => api.post('/files/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  }),

  // Categories
  getCategories: () => api.get('/categories/'),

  // Location services
  geocode: (address) => api.post('/locations/geocode', { address }),
  reverseGeocode: (lat, lng) => api.post('/locations/reverse', { 
    latitude: lat, 
    longitude: lng 
  })
}

export default api