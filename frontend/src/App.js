import React, { createContext, useContext, useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import { Toaster } from './components/ui/sonner';
import { NotificationProvider } from './components/NotificationProvider';

// Pages
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DriverHome from './pages/driver/DriverHome';
import StationMap from './pages/driver/StationMap';
import StationDetail from './pages/driver/StationDetail';
import ChargingSession from './pages/driver/ChargingSession';
import DriverProfile from './pages/driver/DriverProfile';
import QRScan from './pages/guest/QRScan';
import PaymentSuccess from './pages/payment/PaymentSuccess';
import PaymentCancel from './pages/payment/PaymentCancel';
import CMIDemoCheckout from './pages/payment/CMIDemoCheckout';

// Backoffice Pages
import Dashboard from './pages/backoffice/Dashboard';
import StationsList from './pages/backoffice/StationsList';
import StationEdit from './pages/backoffice/StationEdit';
import SessionsList from './pages/backoffice/SessionsList';
import UsersList from './pages/backoffice/UsersList';
import Settings from './pages/backoffice/Settings';
import OCPPDashboard from './pages/backoffice/OCPPDashboard';
import ReservationsList from './pages/backoffice/ReservationsList';
import AnalyticsDashboard from './pages/backoffice/AnalyticsDashboard';

// Mobile Pages
import MobileHome from './pages/mobile/MobileHome';
import MobileStationDetail from './pages/mobile/MobileStationDetail';

import '@/App.css';

// API URL - ensure HTTPS for mixed content policy
export const API = 'https://ocpp-station-hub.preview.emergentagent.com/api';

// Auth Context
const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

// Axios instance with auth
export const apiClient = axios.create({
  baseURL: API,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('wattsc_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  // Remove any trailing slashes to prevent 307 redirects
  if (config.url && config.url.endsWith('/')) {
    config.url = config.url.slice(0, -1);
  }
  return config;
});

// Handle 401 errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('wattsc_token');
      localStorage.removeItem('wattsc_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth Provider Component
const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check for existing session
    const token = localStorage.getItem('wattsc_token');
    const savedUser = localStorage.getItem('wattsc_user');
    
    if (token && savedUser) {
      setUser(JSON.parse(savedUser));
      // Verify token is still valid
      apiClient.get('/auth/me')
        .then((res) => {
          setUser(res.data);
          localStorage.setItem('wattsc_user', JSON.stringify(res.data));
        })
        .catch(() => {
          localStorage.removeItem('wattsc_token');
          localStorage.removeItem('wattsc_user');
          setUser(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (email, password) => {
    const response = await apiClient.post('/auth/login', { email, password });
    const { access_token, user: userData } = response.data;
    
    localStorage.setItem('wattsc_token', access_token);
    localStorage.setItem('wattsc_user', JSON.stringify(userData));
    setUser(userData);
    
    return userData;
  };

  const register = async (userData) => {
    const response = await apiClient.post('/auth/register', userData);
    const { access_token, user: newUser } = response.data;
    
    localStorage.setItem('wattsc_token', access_token);
    localStorage.setItem('wattsc_user', JSON.stringify(newUser));
    setUser(newUser);
    
    return newUser;
  };

  const logout = () => {
    localStorage.removeItem('wattsc_token');
    localStorage.removeItem('wattsc_user');
    setUser(null);
  };

  const value = {
    user,
    login,
    register,
    logout,
    loading,
    isAuthenticated: !!user,
    isAdmin: user?.role === 'admin',
    isOperator: user?.role === 'operator' || user?.role === 'admin',
    isCPO: user?.role === 'cpo' || user?.role === 'admin',
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

// Protected Route Component
const ProtectedRoute = ({ children, roles = [] }) => {
  const { user, loading, isAuthenticated } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (roles.length > 0 && !roles.includes(user?.role)) {
    return <Navigate to="/" replace />;
  }

  return children;
};

// Public Route (redirects to dashboard if logged in)
const PublicRoute = ({ children }) => {
  const { isAuthenticated, loading, user } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (isAuthenticated) {
    // Redirect based on role
    if (['admin', 'operator', 'cpo'].includes(user?.role)) {
      return <Navigate to="/backoffice/dashboard" replace />;
    }
    return <Navigate to="/app" replace />;
  }

  return children;
};

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Routes */}
          <Route path="/login" element={<PublicRoute><LoginPage /></PublicRoute>} />
          <Route path="/register" element={<PublicRoute><RegisterPage /></PublicRoute>} />
          
          {/* QR Code / Guest Routes */}
          <Route path="/qr/scan/:token" element={<QRScan />} />
          
          {/* Payment Routes */}
          <Route path="/payment/success" element={<PaymentSuccess />} />
          <Route path="/payment/cancel" element={<PaymentCancel />} />
          <Route path="/payment/cmi-demo/:reference" element={<CMIDemoCheckout />} />
          
          {/* Mobile App Routes */}
          <Route path="/app" element={<MobileHome />} />
          <Route path="/app/map" element={<StationMap />} />
          <Route path="/app/station/:stationId" element={<MobileStationDetail />} />
          <Route path="/app/profile" element={<DriverProfile />} />
          <Route path="/app/history" element={<DriverProfile />} />
          <Route path="/app/reservations" element={<DriverProfile />} />
          <Route path="/app/charging/:stationId/:connectorId" element={<ChargingSession />} />
          
          {/* Driver App Routes */}
          <Route path="/app" element={<ProtectedRoute><DriverHome /></ProtectedRoute>} />
          <Route path="/app/map" element={<ProtectedRoute><StationMap /></ProtectedRoute>} />
          <Route path="/app/station/:stationId" element={<ProtectedRoute><StationDetail /></ProtectedRoute>} />
          <Route path="/app/charging/:sessionId" element={<ProtectedRoute><ChargingSession /></ProtectedRoute>} />
          <Route path="/app/profile" element={<ProtectedRoute><DriverProfile /></ProtectedRoute>} />
          
          {/* Backoffice Routes */}
          <Route 
            path="/backoffice/dashboard" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <Dashboard />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/stations" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <StationsList />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/stations/new" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <StationEdit />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/stations/:stationId" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <StationEdit />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/sessions" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <SessionsList />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/reservations" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <ReservationsList />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/analytics" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <AnalyticsDashboard />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/users" 
            element={
              <ProtectedRoute roles={['admin']}>
                <UsersList />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/settings" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <Settings />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/backoffice/ocpp" 
            element={
              <ProtectedRoute roles={['admin', 'operator', 'cpo']}>
                <OCPPDashboard />
              </ProtectedRoute>
            } 
          />
          
          {/* Default Redirect */}
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
        <Toaster position="top-right" richColors />
      </BrowserRouter>
    </AuthProvider>
  );
}

// Wrapper component that includes NotificationProvider for authenticated users
export const AuthenticatedApp = ({ children }) => {
  const { user, isAuthenticated } = useAuth();
  
  if (!isAuthenticated || !user) {
    return children;
  }
  
  return (
    <NotificationProvider userId={user.id} userRole={user.role}>
      {children}
    </NotificationProvider>
  );
};

export default App;
