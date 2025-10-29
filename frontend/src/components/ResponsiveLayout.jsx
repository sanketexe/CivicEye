import React, { useState, useEffect } from 'react'

const ResponsiveLayout = ({ children, sidebar, header }) => {
  const [isMobile, setIsMobile] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768)
      if (window.innerWidth >= 768) {
        setSidebarOpen(false)
      }
    }

    checkMobile()
    window.addEventListener('resize', checkMobile)
    return () => window.removeEventListener('resize', checkMobile)
  }, [])

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen)
  }

  return (
    <div className="responsive-layout">
      {/* Header */}
      {header && (
        <header className="responsive-header">
          {isMobile && sidebar && (
            <button
              onClick={toggleSidebar}
              className="mobile-menu-button"
              style={{
                background: 'none',
                border: 'none',
                fontSize: '24px',
                cursor: 'pointer',
                padding: '8px',
                marginRight: '12px'
              }}
              aria-label="Toggle menu"
            >
              ☰
            </button>
          )}
          {header}
        </header>
      )}

      <div className="responsive-content">
        {/* Sidebar */}
        {sidebar && (
          <>
            {/* Mobile overlay */}
            {isMobile && sidebarOpen && (
              <div
                className="mobile-overlay"
                onClick={() => setSidebarOpen(false)}
                style={{
                  position: 'fixed',
                  top: 0,
                  left: 0,
                  right: 0,
                  bottom: 0,
                  background: 'rgba(0, 0, 0, 0.5)',
                  zIndex: 999
                }}
              />
            )}
            
            <aside
              className={`responsive-sidebar ${isMobile ? 'mobile-sidebar' : 'desktop-sidebar'}`}
              style={{
                position: isMobile ? 'fixed' : 'relative',
                top: isMobile ? 0 : 'auto',
                left: isMobile ? (sidebarOpen ? 0 : '-100%') : 'auto',
                width: isMobile ? '280px' : '300px',
                height: isMobile ? '100vh' : 'auto',
                background: 'white',
                zIndex: isMobile ? 1000 : 'auto',
                transition: isMobile ? 'left 0.3s ease-in-out' : 'none',
                boxShadow: isMobile ? '2px 0 8px rgba(0, 0, 0, 0.1)' : 'none',
                overflowY: 'auto'
              }}
            >
              {isMobile && (
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '16px',
                  borderBottom: '1px solid #eee'
                }}>
                  <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold' }}>Menu</h3>
                  <button
                    onClick={() => setSidebarOpen(false)}
                    style={{
                      background: 'none',
                      border: 'none',
                      fontSize: '20px',
                      cursor: 'pointer',
                      padding: '4px'
                    }}
                    aria-label="Close menu"
                  >
                    ✕
                  </button>
                </div>
              )}
              <div style={{ padding: isMobile ? '16px' : '0' }}>
                {sidebar}
              </div>
            </aside>
          </>
        )}

        {/* Main content */}
        <main
          className="responsive-main"
          style={{
            flex: 1,
            minWidth: 0,
            padding: isMobile ? '12px' : '24px'
          }}
        >
          {children}
        </main>
      </div>

      <style jsx>{`
        .responsive-layout {
          display: flex;
          flex-direction: column;
          min-height: 100vh;
        }

        .responsive-header {
          display: flex;
          align-items: center;
          padding: 12px 16px;
          background: white;
          border-bottom: 1px solid #eee;
          position: sticky;
          top: 0;
          z-index: 100;
        }

        .responsive-content {
          display: flex;
          flex: 1;
          overflow: hidden;
        }

        .mobile-menu-button:hover {
          background: #f5f5f5;
          border-radius: 4px;
        }

        @media (max-width: 767px) {
          .responsive-main {
            padding: 12px !important;
          }
          
          .responsive-header {
            padding: 8px 12px !important;
          }
        }

        @media (min-width: 768px) {
          .responsive-content {
            gap: 24px;
          }
        }
      `}</style>
    </div>
  )
}

export default ResponsiveLayout