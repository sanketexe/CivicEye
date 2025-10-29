import React from 'react'

const LoadingSpinner = ({ 
  size = 'medium', 
  color = '#007bff', 
  message = '', 
  overlay = false,
  fullScreen = false 
}) => {
  const getSizeStyles = (size) => {
    const sizes = {
      small: { width: '20px', height: '20px', borderWidth: '2px' },
      medium: { width: '40px', height: '40px', borderWidth: '3px' },
      large: { width: '60px', height: '60px', borderWidth: '4px' }
    }
    return sizes[size] || sizes.medium
  }

  const sizeStyles = getSizeStyles(size)

  const spinnerStyles = {
    ...sizeStyles,
    border: `${sizeStyles.borderWidth} solid #f3f3f3`,
    borderTop: `${sizeStyles.borderWidth} solid ${color}`,
    borderRadius: '50%',
    animation: 'spin 1s linear infinite'
  }

  const containerStyles = {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '12px'
  }

  if (fullScreen) {
    containerStyles.position = 'fixed'
    containerStyles.top = 0
    containerStyles.left = 0
    containerStyles.right = 0
    containerStyles.bottom = 0
    containerStyles.background = 'rgba(255, 255, 255, 0.9)'
    containerStyles.zIndex = 9998
  } else if (overlay) {
    containerStyles.position = 'absolute'
    containerStyles.top = 0
    containerStyles.left = 0
    containerStyles.right = 0
    containerStyles.bottom = 0
    containerStyles.background = 'rgba(255, 255, 255, 0.8)'
    containerStyles.zIndex = 100
  }

  return (
    <>
      <div style={containerStyles}>
        <div style={spinnerStyles}></div>
        {message && (
          <div style={{
            fontSize: '14px',
            color: '#666',
            textAlign: 'center',
            fontWeight: '500'
          }}>
            {message}
          </div>
        )}
      </div>
      <style jsx>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
    </>
  )
}

export default LoadingSpinner