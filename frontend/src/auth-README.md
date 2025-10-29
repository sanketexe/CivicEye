# Frontend Authentication System

This document describes the authentication system implemented for the CivicEye frontend application.

## Overview

The authentication system provides:
- User registration and login
- JWT token-based authentication
- Automatic token refresh
- Protected routes
- User profile management
- Session management with activity tracking

## Components

### 1. AuthContext (`contexts/AuthContext.jsx`)
Central authentication state management using React Context API.

**Features:**
- User state management
- Token validation and refresh
- Login/logout functionality
- Profile updates
- Automatic session cleanup

**Usage:**
```jsx
import { useAuth } from '../contexts/AuthContext'

const { user, isAuthenticated, login, logout } = useAuth()
```

### 2. Authentication Forms

#### LoginForm (`components/LoginForm.jsx`)
- Email/password login
- Form validation
- Error handling
- Loading states

#### RegisterForm (`components/RegisterForm.jsx`)
- User registration with name, email, phone, password
- Password confirmation
- Form validation
- Error handling

#### AuthModal (`components/AuthModal.jsx`)
- Modal wrapper for login/register forms
- Switch between login and registration
- Overlay with close functionality

### 3. User Profile Management

#### UserProfile (`components/UserProfile.jsx`)
- View and edit user profile
- Update name, email, phone
- Profile validation
- Success/error feedback

### 4. Protected Routes

#### ProtectedRoute (`components/ProtectedRoute.jsx`)
- Conditional rendering based on authentication status
- Customizable fallback content
- Loading state handling

**Usage:**
```jsx
<ProtectedRoute fallback={<SignInPrompt />}>
  <ProtectedContent />
</ProtectedRoute>
```

### 5. Navigation and UI

#### Header (`components/Header.jsx`)
- Authentication controls in header
- User welcome message
- Sign in/sign up buttons
- Profile access

#### AuthDemo (`components/AuthDemo.jsx`)
- Demo component for testing authentication
- Shows user info when authenticated
- Provides login/logout controls

## API Integration

### API Client (`utils/api.js`)
- Axios-based HTTP client
- Automatic JWT token inclusion
- Token expiration handling
- Request/response interceptors

**Features:**
- Automatic Authorization header injection
- 401 response handling (token expiration)
- Centralized API endpoint management

### Session Management (`utils/session.js`)
- Token expiration checking
- Activity tracking
- Session cleanup utilities
- JWT token decoding

## Authentication Flow

### 1. Registration Flow
1. User fills registration form
2. Form validation occurs
3. API call to `/api/v1/users/register`
4. On success: token stored, user logged in
5. On error: display error message

### 2. Login Flow
1. User enters email/password
2. Form validation occurs
3. API call to `/api/v1/users/login`
4. On success: token stored, user logged in
5. On error: display error message

### 3. Token Management
1. Token stored in localStorage
2. Automatic inclusion in API requests
3. Token validation on app startup
4. Automatic refresh every 30 minutes
5. Session cleanup on expiration

### 4. Protected Access
1. Check authentication status
2. Redirect or show fallback for unauthenticated users
3. Allow access for authenticated users

## Security Features

### Token Security
- JWT tokens with expiration
- Automatic token refresh
- Secure storage in localStorage
- Token validation on each request

### Session Management
- Activity tracking
- Automatic session cleanup
- 24-hour session timeout
- Token expiration checking

### Input Validation
- Client-side form validation
- Email format validation
- Password strength requirements
- Phone number format validation

## Usage Examples

### Basic Authentication Check
```jsx
import { useAuth } from '../contexts/AuthContext'

function MyComponent() {
  const { isAuthenticated, user } = useAuth()
  
  if (!isAuthenticated) {
    return <div>Please sign in</div>
  }
  
  return <div>Welcome, {user.name}!</div>
}
```

### Protected Form Submission
```jsx
import ProtectedRoute from '../components/ProtectedRoute'

function ComplaintForm() {
  return (
    <ProtectedRoute fallback={<SignInPrompt />}>
      <form>
        {/* Form content */}
      </form>
    </ProtectedRoute>
  )
}
```

### API Calls with Authentication
```jsx
import { apiClient } from '../utils/api'

// API calls automatically include authentication token
const response = await apiClient.createComplaint(complaintData)
```

## Configuration

### Environment Variables
- `VITE_API_BASE_URL`: Backend API base URL (default: http://localhost:8000/api/v1)

### Token Configuration
- Token expiration: Handled by backend JWT settings
- Refresh interval: 30 minutes
- Session timeout: 24 hours of inactivity

## Error Handling

### Network Errors
- Automatic retry suggestions
- User-friendly error messages
- Fallback to offline mode (future enhancement)

### Authentication Errors
- Invalid credentials handling
- Token expiration handling
- Session timeout notifications

### Validation Errors
- Real-time form validation
- Clear error messages
- Field-specific error display

## Testing

### Manual Testing
1. Use the Auth Demo tab in the application
2. Test registration with valid/invalid data
3. Test login with correct/incorrect credentials
4. Test profile updates
5. Test protected route access

### Automated Testing (Future)
- Unit tests for authentication context
- Integration tests for login/registration flows
- E2E tests for complete user journeys

## Future Enhancements

### Planned Features
- Remember me functionality
- Password reset flow
- Email verification
- Two-factor authentication
- Social login integration
- Offline authentication caching

### Security Improvements
- CSRF protection
- Rate limiting on client side
- Secure token storage alternatives
- Biometric authentication support

## Troubleshooting

### Common Issues

1. **Token not persisting**
   - Check localStorage in browser dev tools
   - Verify token format and expiration

2. **API calls failing**
   - Check network tab for 401 responses
   - Verify backend authentication endpoints

3. **Form validation errors**
   - Check console for validation messages
   - Verify form field requirements

4. **Session timeout**
   - Check activity tracking
   - Verify session timeout settings

### Debug Mode
Enable debug logging by setting `localStorage.setItem('auth_debug', 'true')` in browser console.