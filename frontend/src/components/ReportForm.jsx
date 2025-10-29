import React, { useState, useEffect } from 'react'
import axios from 'axios'

export default function ReportForm() {
  const [image, setImage] = useState(null)
  const [category, setCategory] = useState('Roads')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [latitude, setLatitude] = useState(null)
  const [longitude, setLongitude] = useState(null)
  const [locStatus, setLocStatus] = useState('Unknown')

  useEffect(()=>{
    // Try to auto-capture location on mount
    if (!navigator.geolocation) {
      setLocStatus('Geolocation not supported')
      return
    }

    setLocStatus('Requesting permission...')
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLatitude(pos.coords.latitude)
        setLongitude(pos.coords.longitude)
        setLocStatus('Location captured')
      },
      (err) => {
        setLocStatus('Permission denied or unavailable')
      },
      { enableHighAccuracy: true, timeout: 10000 }
    )
  }, [])

  const requestLocation = () => {
    if (!navigator.geolocation) {
      setLocStatus('Geolocation not supported')
      return
    }
    setLocStatus('Requesting location...')
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLatitude(pos.coords.latitude)
        setLongitude(pos.coords.longitude)
        setLocStatus('Location captured')
      },
      (err) => {
        console.error('Geolocation error', err)
        setLocStatus('Permission denied or unavailable')
      },
      { enableHighAccuracy: true, timeout: 15000 }
    )
  }

  const submit = async (e) => {
    e.preventDefault()
    if (!title.trim()) return alert('Please enter a title')
    if (!description.trim()) return alert('Please enter a description')

    const form = new FormData()
    if (image) {
      form.append('files', image)
    }
    form.append('category', category)
    form.append('title', title)
    form.append('description', description)
    if (latitude) form.append('latitude', latitude)
    if (longitude) form.append('longitude', longitude)

    try {
      const res = await axios.post('http://localhost:8000/api/v1/complaints/', form, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      alert('Report submitted successfully!')
      // Refresh the page to show new complaint
      window.location.reload()
    } catch (err) {
      console.error('Upload error:', err)
      const errorMsg = err.response?.data?.message || err.response?.data?.detail || 'Upload failed. Please try again.'
      alert(errorMsg)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3 max-w-md">
      <div>
        <label className="block font-medium">Category *</label>
        <select value={category} onChange={e=>setCategory(e.target.value)} className="w-full p-2 border rounded">
          <option>Roads</option>
          <option>Garbage</option>
          <option>Traffic Signals</option>
          <option>Street Lights</option>
          <option>Water Issues</option>
          <option>Other</option>
        </select>
      </div>
      <div>
        <label className="block font-medium">Title *</label>
        <input 
          type="text" 
          value={title} 
          onChange={e=>setTitle(e.target.value)}
          placeholder="Brief description of the issue"
          className="w-full p-2 border rounded"
          required
        />
      </div>
      <div>
        <label className="block font-medium">Image (Optional)</label>
        <input type="file" accept="image/*" onChange={(e)=>setImage(e.target.files[0])} className="w-full" />
      </div>
      <div>
        <label className="block font-medium">Location</label>
        <div style={{fontSize: '0.9rem'}}>
          <div>Status: {locStatus}</div>
          <div>Latitude: {latitude ?? '-'} Longitude: {longitude ?? '-'}</div>
          <div style={{marginTop: '6px'}}>
            <button type="button" onClick={requestLocation} className="px-3 py-1 bg-gray-200">Use my location</button>
          </div>
        </div>
      </div>
      <div>
        <label className="block font-medium">Description *</label>
        <textarea 
          value={description} 
          onChange={e=>setDescription(e.target.value)} 
          placeholder="Detailed description of the issue..."
          className="w-full h-24 p-2 border rounded"
          required
        />
      </div>
      <div>
        <button type="submit" className="px-4 py-2 bg-blue-600 text-white">Submit</button>
      </div>
    </form>
  )
}
