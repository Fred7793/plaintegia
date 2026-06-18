import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import App from './App'
import Dashboard from './pages/Dashboard'
import ComplaintDetail from './pages/ComplaintDetail'
import SubmitComplaint from './pages/SubmitComplaint'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />}>
          <Route index element={<Dashboard />} />
          <Route path="complaints/:id" element={<ComplaintDetail />} />
          <Route path="submit" element={<SubmitComplaint />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
)
