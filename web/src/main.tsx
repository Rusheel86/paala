import React from 'react'
import { createRoot } from 'react-dom/client'
import 'leaflet/dist/leaflet.css'
import './styles.css'
import Dashboard from './dash/Dashboard'
import PhonePage from './phone/PhonePage'

const isPhone = window.location.pathname.replace(/\/+$/, '').endsWith('/phone')
createRoot(document.getElementById('root')!).render(<React.StrictMode>{isPhone ? <PhonePage /> : <Dashboard />}</React.StrictMode>)
