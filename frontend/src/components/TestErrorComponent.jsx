import React, { useState } from 'react'

// Test component to trigger errors for testing the error boundary
const TestErrorComponent = () => {
  const [shouldError, setShouldError] = useState(false)

  if (shouldError) {
    throw new Error('Test error for error boundary')
  }

  return (
    <div style={{ padding: '20px', border: '1px solid #ccc', margin: '10px' }}>
      <h3>Error Boundary Test Component</h3>
      <p>This component can be used to test the error boundary functionality.</p>
      <button
        onClick={() => setShouldError(true)}
        style={{
          background: '#dc3545',
          color: 'white',
          border: 'none',
          padding: '8px 16px',
          borderRadius: '4px',
          cursor: 'pointer'
        }}
      >
        Trigger Error
      </button>
    </div>
  )
}

export default TestErrorComponent