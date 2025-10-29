import React, { useState, useRef, useEffect } from 'react'

const OptimizedImage = ({
  src,
  alt,
  width,
  height,
  className = '',
  style = {},
  lazy = true,
  placeholder = null,
  onLoad = () => {},
  onError = () => {},
  ...props
}) => {
  const [isLoaded, setIsLoaded] = useState(false)
  const [isError, setIsError] = useState(false)
  const [isInView, setIsInView] = useState(!lazy)
  const imgRef = useRef(null)
  const observerRef = useRef(null)

  // Intersection Observer for lazy loading
  useEffect(() => {
    if (!lazy || isInView) return

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setIsInView(true)
            observer.unobserve(entry.target)
          }
        })
      },
      {
        rootMargin: '50px', // Start loading 50px before image comes into view
        threshold: 0.1
      }
    )

    if (imgRef.current) {
      observer.observe(imgRef.current)
      observerRef.current = observer
    }

    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect()
      }
    }
  }, [lazy, isInView])

  const handleLoad = (e) => {
    setIsLoaded(true)
    onLoad(e)
  }

  const handleError = (e) => {
    setIsError(true)
    onError(e)
  }

  // Generate responsive image URLs (if using a CDN or image service)
  const generateSrcSet = (baseSrc) => {
    if (!baseSrc) return ''
    
    // For now, return the original src
    // In production, you might use a service like Cloudinary or similar
    return `${baseSrc} 1x`
  }

  const generateSizes = () => {
    if (width) {
      return `${width}px`
    }
    return '(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw'
  }

  const placeholderStyle = {
    backgroundColor: '#f0f0f0',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    color: '#999',
    fontSize: '14px',
    width: width || '100%',
    height: height || '200px',
    ...style
  }

  const imageStyle = {
    transition: 'opacity 0.3s ease-in-out',
    opacity: isLoaded ? 1 : 0,
    width: width || '100%',
    height: height || 'auto',
    ...style
  }

  return (
    <div
      ref={imgRef}
      className={`optimized-image-container ${className}`}
      style={{
        position: 'relative',
        overflow: 'hidden',
        ...style
      }}
    >
      {/* Placeholder */}
      {(!isInView || !isLoaded) && !isError && (
        <div
          className="image-placeholder"
          style={placeholderStyle}
        >
          {placeholder || (
            <div className="loading-placeholder">
              <div style={{
                width: '40px',
                height: '40px',
                border: '3px solid #f0f0f0',
                borderTop: '3px solid #007bff',
                borderRadius: '50%',
                animation: 'spin 1s linear infinite'
              }} />
            </div>
          )}
        </div>
      )}

      {/* Error state */}
      {isError && (
        <div
          className="image-error"
          style={placeholderStyle}
        >
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '24px', marginBottom: '8px' }}>📷</div>
            <div>Failed to load image</div>
          </div>
        </div>
      )}

      {/* Actual image */}
      {isInView && !isError && (
        <img
          src={src}
          alt={alt}
          width={width}
          height={height}
          srcSet={generateSrcSet(src)}
          sizes={generateSizes()}
          loading={lazy ? 'lazy' : 'eager'}
          decoding="async"
          style={imageStyle}
          onLoad={handleLoad}
          onError={handleError}
          {...props}
        />
      )}

      <style jsx>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  )
}

// Higher-order component for image optimization
export const withImageOptimization = (WrappedComponent) => {
  return React.forwardRef((props, ref) => {
    return <WrappedComponent {...props} ref={ref} />
  })
}

// Preload critical images
export const preloadImage = (src) => {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = reject
    img.src = src
  })
}

// Image cache utility
class ImageCache {
  constructor(maxSize = 50) {
    this.cache = new Map()
    this.maxSize = maxSize
  }

  set(key, value) {
    if (this.cache.size >= this.maxSize) {
      const firstKey = this.cache.keys().next().value
      this.cache.delete(firstKey)
    }
    this.cache.set(key, value)
  }

  get(key) {
    return this.cache.get(key)
  }

  has(key) {
    return this.cache.has(key)
  }

  clear() {
    this.cache.clear()
  }
}

export const imageCache = new ImageCache()

export default OptimizedImage