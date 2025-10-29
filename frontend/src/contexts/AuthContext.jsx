import React, { createContext, useContext, useState, useEffect } from 'react'
import { isTokenExpired, isSessionActive, clearSession, initSessionTracking } from '../utils/session'

const AuthContext = createContext()

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [token, setToken] = useState(localStorage.getItem('token'))

  useEffect(() => {
    // Initialize session tracking
    initSessionTracking()
    
    // Check if user is logged in on app start
    if (token && isSessionActive() && !isTokenExpired(token)) {
      validateToken()
    } else {
      // Clear invalid session
      if (token) {
        clearSession()
        setToken(null)
      }
      setLoading(false)
    }
  }, [token])

  // Auto-refresh token every 30 minutes
  useEffect(() => {
    if (!token || !user) return

    const refreshInterval = setInterval(() => {
      validateToken()
    }, 30 * 60 * 1000) // 30 minutes

    return () => clearInterval(refreshInterval)
  }, [token, user])

  const validateToken = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/auth/profile', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })

      if (response.ok) {
        const userData = await response.json()
        setUser(userData)
      } else {
        // Token is invalid, remove it
        logout()
      }
    } catch (error) {
      console.error('Token validation failed:', error)
      logout()
    } finally {
      setLoading(false)
    }
  }

  const login = async (email, password) => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ email, password })
      })

      const data = await response.json()

      if (response.ok) {
        const { access_token, user: userData } = data
        setToken(access_token)
        setUser(userData)
        localStorage.setItem('token', access_token)
        return { success: true }
      } else {
        return { 
          success: false, 
          error: data.detail || data.message || 'Login failed' 
        }
      }
    } catch (error) {
      console.error('Login error:', error)
      return { 
        success: false, 
        error: 'Network error. Please try again.' 
      }
    }
  }

  const register = async (userData) => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/auth/register', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(userData)
      })

      const data = await response.json()

      if (response.ok) {
        // Registration successful - now login to get token
        return await login(userData.email, userData.password)
      } else {
        return { 
          success: false, 
          error: data.detail || data.message || 'Registration failed' 
        }
      }
    } catch (error) {
      console.error('Registration error:', error)
      return { 
        success: false, 
        error: 'Network error. Please try again.' 
      }
    }
  }

  const logout = () => {
    setUser(null)
    setToken(null)
    clearSession()
  }

  const updateProfile = async (profileData) => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/auth/profile', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(profileData)
      })

      const data = await response.json()

      if (response.ok) {
        setUser(data)
        return { success: true }
      } else {
        return { 
          success: false, 
          error: data.error?.message || 'Profile update failed' 
        }
      }
    } catch (error) {
      console.error('Profile update error:', error)
      return { 
        success: false, 
        error: 'Network error. Please try again.' 
      }
    }
  }

  const value = {
    user,
    token,
    loading,
    login,
    register,
    logout,
    updateProfile,
    isAuthenticated: !!user
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}