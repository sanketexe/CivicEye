import React, { useState, useEffect } from 'react'
import { offlineManager } from '../utils/offline'
import { useToast } from './Toast'

const OfflineIndicator = () => {
  const [isOnline, setIsOnline] = useState(navigator.onLine)
  const [pendingCount, setPendingCount] = useState(0)
  const [syncing, setSyncing] = useState(false)
  const { success, error, info } = useToast()

  useEffect(() => {
    const unsubscribe = offlineManager.onStatusChange((status, online) => {
      setIsOnline(online)
      
      if (online) {
        success('Connection restored')
        checkPendingSubmissions()
      } else {
        info('You are offline. Your submissions will be saved and synced when connection is restored.')
      }
    })

    // Initial check for pending submissions
    checkPendingSubmissions()

    return unsubscribe
  }, [success, error, info])

  const checkPendingSubmissions = async () => {
    try {
      const pending = await offlineManager.getPendingSubmissions()
      setPendingCount(pending.length)
    } catch (err) {
      console.error('Failed to check pending submissions:', err)
    }
  }

  const handleSync = async () => {
    if (!isOnline) {
      error('Cannot sync while offline')
      return
    }

    setSyncing(true)
    try {
      const result = await offlineManager.syncPendingSubmissions()
      if (result.success) {
        const successCount = result.results.filter(r => r.success).length
        if (successCount > 0) {
          success(`Successfully synced ${successCount} submissions`)
        }
        checkPendingSubmissions()
      } else {
        error(`Sync failed: ${result.message}`)
      }
    } catch (err) {
      error('Sync failed: ' + err.message)
    } finally {
      setSyncing(false)
    }
  }

  if (isOnline && pendingCount === 0) {
    return null
  }

  return (
    <div style={{
      position: 'fixed',
      bottom: '20px',
      left: '20px',
      background: isOnline ? '#fff3cd' : '#f8d7da',
      color: isOnline ? '#856404' : '#721c24',
      padding: '12px 16px',
      borderRadius: '8px',
      boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
      display: 'flex',
      alignItems: 'center',
      gap: '12px',
      zIndex: 1000,
      maxWidth: '300px',
      fontSize: '14px',
      border: `1px solid ${isOnline ? '#ffeaa7' : '#f5c6cb'}`
    }}>
      <div style={{ fontSize: '16px' }}>
        {isOnline ? '⚠️' : '📡'}
      </div>
      
      <div style={{ flex: 1 }}>
        {!isOnline ? (
          <div>
            <div style={{ fontWeight: 'bold', marginBottom: '4px' }}>
              You're offline
            </div>
            <div style={{ fontSize: '12px' }}>
              Your submissions will be saved locally
            </div>
          </div>
        ) : pendingCount > 0 ? (
          <div>
            <div style={{ fontWeight: 'bold', marginBottom: '4px' }}>
              {pendingCount} pending submission{pendingCount !== 1 ? 's' : ''}
            </div>
            <div style={{ fontSize: '12px' }}>
              Click sync to upload to server
            </div>
          </div>
        ) : null}
      </div>

      {isOnline && pendingCount > 0 && (
        <button
          onClick={handleSync}
          disabled={syncing}
          style={{
            background: '#856404',
            color: 'white',
            border: 'none',
            padding: '6px 12px',
            borderRadius: '4px',
            cursor: syncing ? 'not-allowed' : 'pointer',
            fontSize: '12px',
            fontWeight: '500',
            opacity: syncing ? 0.6 : 1
          }}
        >
          {syncing ? 'Syncing...' : 'Sync'}
        </button>
      )}
    </div>
  )
}

export default OfflineIndicator