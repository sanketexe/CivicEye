// Session management utilities
export const SESSION_KEYS = {
  TOKEN: 'token',
  USER: 'user',
  LAST_ACTIVITY: 'lastActivity'
}

// Token expiration check (JWT tokens typically expire after 1 hour)
export const isTokenExpired = (token) => {
  if (!token) return true
  
  try {
    // Decode JWT token to check expiration
    const payload = JSON.parse(atob(token.split('.')[1]))
    const currentTime = Date.now() / 1000
    
    return payload.exp < currentTime
  } catch (error) {
    console.error('Error decoding token:', error)
    return true
  }
}

// Update last activity timestamp
export const updateLastActivity = () => {
  localStorage.setItem(SESSION_KEYS.LAST_ACTIVITY, Date.now().toString())
}

// Check if session is still active (within 24 hours)
export const isSessionActive = () => {
  const lastActivity = localStorage.getItem(SESSION_KEYS.LAST_ACTIVITY)
  if (!lastActivity) return false
  
  const timeDiff = Date.now() - parseInt(lastActivity)
  const maxInactivity = 24 * 60 * 60 * 1000 // 24 hours
  
  return timeDiff < maxInactivity
}

// Clear all session data
export const clearSession = () => {
  Object.values(SESSION_KEYS).forEach(key => {
    localStorage.removeItem(key)
  })
}

// Initialize session tracking
export const initSessionTracking = () => {
  // Update activity on user interactions
  const events = ['mousedown', 'mousemove', 'keypress', 'scroll', 'touchstart']
  
  const updateActivity = () => {
    updateLastActivity()
  }
  
  events.forEach(event => {
    document.addEventListener(event, updateActivity, { passive: true })
  })
  
  // Initial activity update
  updateLastActivity()
}