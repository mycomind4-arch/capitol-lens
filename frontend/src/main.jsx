import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import App from './App.jsx'
import LandingPage from './components/LandingPage.jsx'
import Dashboard from './components/Dashboard.jsx'
import MemberProfile from './components/MemberProfile.jsx'
import TradeFeed from './components/TradeFeed.jsx'
import IntelligenceView from './components/IntelligenceView.jsx'
import ReviewQueue from './components/ReviewQueue.jsx'
import './styles/index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/app" element={<App />}>
          <Route index element={<Dashboard />} />
          <Route path="trades" element={<TradeFeed />} />
          <Route path="member/:memberId" element={<MemberProfile />} />
          <Route path="intelligence" element={<IntelligenceView />} />
          <Route path="review" element={<ReviewQueue />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
)
