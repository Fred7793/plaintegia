import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import App from './App'
import Dashboard from './pages/Dashboard'
import ComplaintDetail from './pages/ComplaintDetail'
import SubmitComplaint from './pages/SubmitComplaint'
import Login from './pages/Login'
import { getToken } from './hooks/useAuth'
import './index.css'

function RequireAuth({ children }: { children: React.ReactNode }) {
  return getToken() ? <>{children}</> : <Navigate to="/login" replace />
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />}>
          <Route index element={<RequireAuth><Dashboard /></RequireAuth>} />
          <Route path="complaints/:id" element={<RequireAuth><ComplaintDetail /></RequireAuth>} />
          <Route path="submit" element={<SubmitComplaint />} />
          <Route path="login" element={<Login />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
)
