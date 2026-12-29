import React, { useEffect } from 'react';
import { BrowserRouter as Router, Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import AssistantWidget from './components/AssistantWidget';
import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import HostelsPage from './pages/HostelsPage';
import MarketplacePage from './pages/MarketplacePage';
import MapPage from './pages/MapPage';
import EventsPage from './pages/EventsPage';
import CommunityPage from './pages/CommunityPage';
import ProfilePage from './pages/ProfilePage';
import ManagePage from './pages/ManagePage';
import CampusGuidePage from './pages/CampusGuidePage';
import NotFoundPage from './pages/NotFoundPage';

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

function AppShell() {
  const { toast } = useAuth();
  return (
    <div className="app-shell">
      <ScrollToTop />
      <Navbar />
      <main className="main-content">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/hostels" element={<HostelsPage />} />
          <Route path="/deals" element={<MarketplacePage />} />
          <Route path="/map" element={<MapPage />} />
          <Route path="/events" element={<EventsPage />} />
          <Route path="/community" element={<CommunityPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/manage" element={<ManagePage />} />
          <Route path="/campus-guide" element={<CampusGuidePage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
      <Footer />
      <AssistantWidget />
      {toast && <div className="toast-banner" role="status">{toast}</div>}
    </div>
  );
}

export default function App() {
  return (
    <Router>
      <AuthProvider>
        <AppShell />
      </AuthProvider>
    </Router>
  );
}
