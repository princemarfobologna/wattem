import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import {
  Zap, MapPin, User, QrCode, CreditCard, Calendar,
  ChevronRight, Battery, Clock, Star, Navigation,
  Bell, Settings, History, Bookmark, Search
} from 'lucide-react';

const MobileHome = () => {
  const navigate = useNavigate();
  const { user, isAuthenticated } = useAuth();
  const [nearbyStations, setNearbyStations] = useState([]);
  const [recentSessions, setRecentSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [userLocation, setUserLocation] = useState(null);

  // Get user location
  useEffect(() => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setUserLocation({
            lat: position.coords.latitude,
            lng: position.coords.longitude
          });
        },
        (error) => {
          console.log('Location access denied');
        }
      );
    }
  }, []);

  const fetchData = useCallback(async () => {
    try {
      const stationsRes = await apiClient.get('/stations');
      setNearbyStations(stationsRes.data.slice(0, 5));
      
      if (isAuthenticated) {
        try {
          const sessionsRes = await apiClient.get('/sessions/my');
          setRecentSessions(sessionsRes.data?.slice(0, 3) || []);
        } catch (e) {
          // User might not have sessions
        }
      }
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const getConnectorIcon = (type) => {
    if (type?.includes('CCS') || type?.includes('DC')) return '⚡';
    if (type?.includes('CHAdeMO')) return '🔌';
    return '🔋';
  };

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'available': return 'bg-green-500';
      case 'charging': case 'occupied': return 'bg-blue-500';
      case 'reserved': return 'bg-yellow-500';
      case 'offline': case 'unavailable': return 'bg-red-500';
      default: return 'bg-gray-500';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-b-2 border-violet-500"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-900 pb-20" data-testid="mobile-home">
      {/* Header */}
      <header className="bg-gradient-to-r from-violet-600 to-indigo-600 px-4 pt-12 pb-6 rounded-b-3xl">
        <div className="flex items-center justify-between mb-6">
          <div>
            <p className="text-violet-200 text-sm">Welcome back,</p>
            <h1 className="text-white text-xl font-bold">
              {isAuthenticated ? (user?.full_name || 'Driver') : 'Guest'}
            </h1>
          </div>
          <div className="flex gap-2">
            <button 
              onClick={() => navigate('/app/notifications')}
              className="p-2 bg-white/10 rounded-full"
            >
              <Bell className="w-5 h-5 text-white" />
            </button>
            <button 
              onClick={() => isAuthenticated ? navigate('/app/profile') : navigate('/login')}
              className="p-2 bg-white/10 rounded-full"
            >
              <User className="w-5 h-5 text-white" />
            </button>
          </div>
        </div>
        
        {/* Search Bar */}
        <div 
          onClick={() => navigate('/app/map')}
          className="bg-white/10 backdrop-blur-sm rounded-xl p-3 flex items-center gap-3 cursor-pointer"
        >
          <Search className="w-5 h-5 text-white/60" />
          <span className="text-white/60">Search charging stations...</span>
        </div>
      </header>

      <main className="px-4 -mt-4 space-y-6">
        {/* Quick Actions */}
        <div className="grid grid-cols-4 gap-3">
          <button 
            onClick={() => navigate('/app/map')}
            className="flex flex-col items-center gap-2 p-3 bg-slate-800 rounded-xl"
            data-testid="action-map"
          >
            <div className="w-10 h-10 bg-green-500/20 rounded-full flex items-center justify-center">
              <MapPin className="w-5 h-5 text-green-400" />
            </div>
            <span className="text-xs text-slate-300">Find</span>
          </button>
          
          <button 
            onClick={() => navigate('/guest/qr')}
            className="flex flex-col items-center gap-2 p-3 bg-slate-800 rounded-xl"
            data-testid="action-qr"
          >
            <div className="w-10 h-10 bg-blue-500/20 rounded-full flex items-center justify-center">
              <QrCode className="w-5 h-5 text-blue-400" />
            </div>
            <span className="text-xs text-slate-300">Scan</span>
          </button>
          
          <button 
            onClick={() => isAuthenticated ? navigate('/app/reservations') : navigate('/login')}
            className="flex flex-col items-center gap-2 p-3 bg-slate-800 rounded-xl"
            data-testid="action-reserve"
          >
            <div className="w-10 h-10 bg-violet-500/20 rounded-full flex items-center justify-center">
              <Calendar className="w-5 h-5 text-violet-400" />
            </div>
            <span className="text-xs text-slate-300">Reserve</span>
          </button>
          
          <button 
            onClick={() => isAuthenticated ? navigate('/app/wallet') : navigate('/login')}
            className="flex flex-col items-center gap-2 p-3 bg-slate-800 rounded-xl"
            data-testid="action-wallet"
          >
            <div className="w-10 h-10 bg-yellow-500/20 rounded-full flex items-center justify-center">
              <CreditCard className="w-5 h-5 text-yellow-400" />
            </div>
            <span className="text-xs text-slate-300">Wallet</span>
          </button>
        </div>

        {/* Nearby Stations */}
        <section>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-bold text-white">Nearby Stations</h2>
            <button 
              onClick={() => navigate('/app/map')}
              className="text-violet-400 text-sm flex items-center gap-1"
            >
              View All <ChevronRight className="w-4 h-4" />
            </button>
          </div>
          
          <div className="space-y-3">
            {nearbyStations.map((station) => (
              <Card 
                key={station.id}
                className="bg-slate-800 border-slate-700 cursor-pointer hover:bg-slate-750 transition-colors"
                onClick={() => navigate(`/app/station/${station.id}`)}
                data-testid={`station-card-${station.id}`}
              >
                <CardContent className="p-4">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h3 className="text-white font-medium mb-1">{station.name}</h3>
                      <p className="text-slate-400 text-sm mb-2">{station.address}</p>
                      <div className="flex flex-wrap gap-2">
                        {station.connectors?.slice(0, 3).map((conn, idx) => (
                          <Badge 
                            key={idx}
                            className={`${getStatusColor(conn.status)} text-xs`}
                          >
                            {getConnectorIcon(conn.connector_type)} {conn.connector_type} {conn.power_kw}kW
                          </Badge>
                        ))}
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-violet-400 font-bold">
                        {station.pricing?.price_per_kwh || 2.5} MAD
                      </p>
                      <p className="text-slate-500 text-xs">per kWh</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* Recent Sessions (if logged in) */}
        {isAuthenticated && recentSessions.length > 0 && (
          <section>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-lg font-bold text-white">Recent Sessions</h2>
              <button 
                onClick={() => navigate('/app/history')}
                className="text-violet-400 text-sm flex items-center gap-1"
              >
                View All <ChevronRight className="w-4 h-4" />
              </button>
            </div>
            
            <div className="space-y-3">
              {recentSessions.map((session) => (
                <Card key={session.id} className="bg-slate-800 border-slate-700">
                  <CardContent className="p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-green-500/20 rounded-full flex items-center justify-center">
                          <Zap className="w-5 h-5 text-green-400" />
                        </div>
                        <div>
                          <p className="text-white font-medium">{session.energy_delivered_kwh?.toFixed(2) || 0} kWh</p>
                          <p className="text-slate-400 text-sm">
                            {new Date(session.end_time || session.start_time).toLocaleDateString()}
                          </p>
                        </div>
                      </div>
                      <p className="text-violet-400 font-bold">{session.total_amount?.toFixed(2) || 0} MAD</p>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </section>
        )}
      </main>

      {/* Bottom Navigation */}
      <nav className="fixed bottom-0 left-0 right-0 bg-slate-800 border-t border-slate-700 px-4 py-2 safe-area-inset-bottom">
        <div className="flex justify-around items-center">
          <button 
            className="flex flex-col items-center gap-1 p-2 text-violet-400"
            onClick={() => navigate('/app')}
          >
            <Zap className="w-6 h-6" />
            <span className="text-xs">Home</span>
          </button>
          <button 
            className="flex flex-col items-center gap-1 p-2 text-slate-400"
            onClick={() => navigate('/app/map')}
          >
            <MapPin className="w-6 h-6" />
            <span className="text-xs">Map</span>
          </button>
          <button 
            className="flex flex-col items-center gap-1 p-2 text-slate-400"
            onClick={() => navigate('/guest/qr')}
          >
            <div className="w-12 h-12 -mt-4 bg-gradient-to-r from-violet-600 to-indigo-600 rounded-full flex items-center justify-center">
              <QrCode className="w-6 h-6 text-white" />
            </div>
            <span className="text-xs">Scan</span>
          </button>
          <button 
            className="flex flex-col items-center gap-1 p-2 text-slate-400"
            onClick={() => navigate('/app/history')}
          >
            <History className="w-6 h-6" />
            <span className="text-xs">History</span>
          </button>
          <button 
            className="flex flex-col items-center gap-1 p-2 text-slate-400"
            onClick={() => isAuthenticated ? navigate('/app/profile') : navigate('/login')}
          >
            <User className="w-6 h-6" />
            <span className="text-xs">Profile</span>
          </button>
        </div>
      </nav>
    </div>
  );
};

export default MobileHome;
