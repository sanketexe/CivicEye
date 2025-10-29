import React from 'react'

const ProgressBar = ({ 
  progress = 0, 
  color = '#007bff', 
  backgroundColor = '#e9ecef',
  height = '8px',
  showPercentage = false,
  animated = false,
  striped = false,
  className = ''
}) => {
  const progressBarStyles = {
    width: '100%',
    height: height,
    backgroundColor: backgroundColor,
    borderRadius: '4px',
    overflow: 'hidden',
    position: 'relative'
  }

  const progressFillStyles = {
    width: `${Math.min(Math.max(progress, 0), 100)}%`,
    height: '100%',
    backgroundColor: color,
    transition: animated ? 'width 0.3s ease-in-out' : 'none',
    borderRadius: '4px',
    position: 'relative'
  }

  if (striped) {
    progressFillStyles.backgroundImage = `linear-gradient(
      45deg,
      rgba(255,255,255,.15) 25%,
      transparent 25%,
      transparent 50%,
      rgba(255,255,255,.15) 50%,
      rgba(255,255,255,.15) 75%,
      transparent 75%,
      transparent
    )`
    progressFillStyles.backgroundSize = '1rem 1rem'
  }

  if (animated && striped) {
    progressFillStyles.animation = 'progress-bar-stripes 1s linear infinite'
  }

  return (
    <div className={className}>
      <div style={progressBarStyles}>
        <div style={progressFillStyles}></div>
      </div>
      {showPercentage && (
        <div style={{
          textAlign: 'center',
          fontSize: '12px',
          color: '#666',
          marginTop: '4px'
        }}>
          {Math.round(progress)}%
        </div>
      )}
      <style jsx>{`
        @keyframes progress-bar-stripes {
          0% {
            background-position: 1rem 0;
          }
          100% {
            background-position: 0 0;
          }
        }
      `}</style>
    </div>
  )
}

export default ProgressBar